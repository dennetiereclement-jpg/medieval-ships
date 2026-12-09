#!/usr/bin/env python3
"""Vehicle sounds of Medieval Ships (1.42.0): every sound is SYNTHESISED here (numpy), nothing is recorded or downloaded.

Usage:
    python3 tools/audio/vehicle_sounds.py [--only PREFIX[,PREFIX]] [--jobs N] [--wav DIR] [--no-json]

Writes, deterministically (fixed seeds derived from the event name and the variant number; ffmpeg in bit-exact mode):

  src/main/resources/assets/medievalships/sounds/vehicle/<family>/<name>_<n>.ogg   Ogg Vorbis, MONO, -q:a 3
  src/main/resources/assets/medievalships/sounds.json      the "vehicle.*" events (other entries are kept as they are)
  src/main/resources/assets/medievalships/lang/{fr_fr,en_us}.json   subtitles.medievalships.vehicle.* (added only)

Each event has 3 to 6 variants (one-shots) or 3 seamless loops. The "driver.*" events (tongue clicks, kisses, reins,
whistle, a breathy "hooo") are played by the caravan code when the speed gear changes, not by a profile. A few events also mix in vanilla events ("type":
"event") where vanilla already has the right sound (horse breathing / neighing / galloping, paddle in water, piston).

Levels: one-shots are normalised on their loudest 100 ms (SHOT_DB), loops on their overall RMS (LOOP_DB), each with a
per-event offset (quiet things are quieter: whispers, fabric, harness), and a look-ahead limiter keeps every peak
under -1 dBFS. Loops are built periodic (circular noise, filters, convolutions and event placement), so the last
sample runs into the first without a click; the decoded Ogg files are checked for that too (analyze.py).
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from synth import (BP, HP, LP, LP4, HP4, PEAK, HS, LS, TWO_PI, add_reverb, ad_env, brown, bubble, bubbles, cconv,  # noqa: E402
                   colored_noise, envelope, fade_edges, fftconv, filt, harmonic, limiter, loop_len, modal_ir, peak_gain,
                   periodic_lfo, pink, place, poisson_times, reverb_ir, rms, seed_for, short_term_max_rms,
                   smooth_random, stick_slip, swell, trim_tail, tv_filter, white, write_wav)
from instruments import (body_modes, creak, excite, formant_gain, glass_modes, knock, logu, metal_modes,  # noqa: E402
                         noise_burst, rattle, splash, sweep_tone, wash)

ROOT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships")
SOUND_DIR = os.path.join(ASSETS, "sounds", "vehicle")
SOUNDS_JSON = os.path.join(ASSETS, "sounds.json")
LANG_DIR = os.path.join(ASSETS, "lang")

SHOT_DB = -15.0   # loudest 100 ms of a one-shot, dBFS RMS
LOOP_DB = -21.0   # overall RMS of a loop, dBFS
PEAK_MAX = 0.89   # -1 dBFS: the loops' limiter
SHOT_LIMIT = 0.80  # one-shots: transients overshoot a little in Vorbis, the decoded peak is checked and lowered below
DECODED_MAX = 0.94

EVENTS = {}
# Families whose subtitles stay French in every language file (1.44.0)
FRENCH_EVERYWHERE = ("caravan.", "driver.")


def event(name, variants, fr, en, sr=22050, loop=False, level=0.0, att=None, vanilla=None):
    """Register a generator: fn(rng, sr, v) -> float array (a loop returns exactly its periodic length)."""
    def deco(fn):
        EVENTS[name] = dict(name=name, variants=variants, fr=fr, en=en, sr=sr, loop=loop, level=level, att=att,
                            vanilla=vanilla or [], fn=fn)
        return fn
    return deco


def vanilla_event(name, fr, en, entries, att=None):
    EVENTS[name] = dict(name=name, variants=0, fr=fr, en=en, sr=0, loop=False, level=0.0, att=att, vanilla=entries,
                        fn=None)


def norm(x):
    m = np.max(np.abs(x))
    return x / m if m > 0 else x


def mixlen(*sigs):
    n = max(len(s) for s in sigs)
    out = np.zeros(n)
    for s in sigs:
        out[: len(s)] += s
    return out


def loudness_match(x, ref, ratio=1.0):
    """x scaled so that its RMS is `ratio` times ref's RMS."""
    return x * (ratio * rms(ref) / (rms(x) + 1e-12))


# ====================================================================================================== WATER

def lap(rng, sr, size=1.0):
    """One small wave slapping the hull: soft low slap + hollow knock + a few gurgling bubbles."""
    n = int(0.6 * sr)
    out = np.zeros(n)
    slap = noise_burst(rng, sr, 0.3, rng.uniform(0.004, 0.015), rng.uniform(0.05, 0.14),
                       [LP(rng.uniform(800, 1500)), HP(90)], curve=3.5)
    place(out, slap, 0)
    hull = excite(rng, sr, body_modes(rng, 110, 380, 4, 0.05, 0.12, -0.2), soft=6)
    place(out, hull, int(0.004 * sr), gain=0.35 * size)
    t = rng.uniform(0.01, 0.22, rng.integers(2, 8))
    b = np.zeros(n)
    bubbles(b, sr, rng, t, 280, 1400, amp=1.0)
    place(out, b, 0, gain=0.5 * np.std(slap) / (np.std(b) + 1e-9))
    return out


@event("water.lap_loop", 3, "Clapotis contre la coque", "Water laps against the hull", loop=True, level=-1.0)
def water_lap_loop(rng, sr, v):
    n = loop_len(11.0, sr)
    wash_bed = filt(pink(n, rng, sr), [LP(420), HP(60)], sr, circular=True)
    lfo = periodic_lfo(n, sr, rng, fmax=0.55, fmin=0.14)
    am = 0.55 + 0.45 * lfo
    out = wash_bed * am * 0.45
    laps = np.zeros(n)
    rate = rng.uniform(1.3, 2.0)
    for tt in poisson_times(rate, n / sr, rng, min_gap=0.12):
        g = (0.35 + 0.65 * (0.5 + 0.5 * lfo[int(tt * sr) % n])) * rng.uniform(0.5, 1.0)
        place(laps, lap(rng, sr, rng.uniform(0.6, 1.2)), int(tt * sr), circular=True, gain=g)
    out += loudness_match(laps, out, 1.6)
    trick = np.zeros(n)
    bubbles(trick, sr, rng, poisson_times(6.0, n / sr, rng), 700, 2400, amp=1.0, circular=True)
    out += loudness_match(trick, out, 0.25)
    return out


@event("water.wake_loop", 3, "Sillage", "Wake rushes", loop=True)
def water_wake_loop(rng, sr, v):
    n = loop_len(6.0, sr)
    base = filt(pink(n, rng, sr), [HP(140), LP(3600), PEAK(900, 0.8, 4.0)], sr, circular=True)
    slow = 0.82 + 0.18 * periodic_lfo(n, sr, rng, fmax=0.5)
    turb = 0.75 + 0.25 * periodic_lfo(n, sr, rng, fmax=5.0, fmin=0.8, slope=0.6)
    c1 = periodic_lfo(n, sr, rng, fmax=0.6)
    c2 = periodic_lfo(n, sr, rng, fmax=0.9)
    L = n / sr

    def gain(times, freqs):
        i = (times / L * n).astype(int) % n
        f1 = 650 * (1.6 ** c1[i])[:, None]
        f2 = 1700 * (1.5 ** c2[i])[:, None]
        return 0.6 + 0.9 * peak_gain(freqs[None, :], f1, 2.0) + 0.6 * peak_gain(freqs[None, :], f2, 3.0)

    out = tv_filter(base, gain, sr, circular=True) * slow * turb
    gur = np.zeros(n)
    bubbles(gur, sr, rng, poisson_times(28.0, L, rng), 380, 2500, amp=1.0, circular=True)
    out += loudness_match(gur * turb, out, 0.35)
    churn = filt(brown(n, rng, sr), [LP(220)], sr, circular=True)
    out += loudness_match(churn * slow, out, 0.45)
    return out


@event("water.splash", 6, "Éclaboussures", "Water splashes")
def water_splash(rng, sr, v):
    dur = rng.uniform(0.8, 1.3)
    y = splash(rng, sr, dur, size=rng.uniform(0.6, 1.3), bright=rng.uniform(0.8, 1.2))
    if rng.random() < 0.6:
        y2 = splash(rng, sr, dur * 0.7, size=0.5, bright=1.0)
        y = mixlen(y, np.concatenate([np.zeros(int(rng.uniform(0.1, 0.25) * sr)), 0.5 * y2]))
    return y


@event("water.hull_wave", 6, "Vague contre la coque", "Wave hits the hull", att=24)
def water_hull_wave(rng, sr, v):
    dur = rng.uniform(1.6, 2.4)
    n = int(dur * sr)
    w = wash(rng, sr, dur, rng.uniform(2200, 3000), rng.uniform(300, 450), peak=rng.uniform(0.08, 0.16), power=1.2)
    thump = excite(rng, sr, body_modes(rng, 50, 150, 4, 0.25, 0.5, -0.1), soft=20)
    out = np.zeros(n + int(0.3 * sr))
    place(out, w, 0)
    place(out, thump, int(rng.uniform(0.02, 0.06) * sr), gain=0.6 * np.max(np.abs(w)) / (np.max(np.abs(thump)) + 1e-9))
    foam = np.zeros(n)
    t = poisson_times(55.0, dur * 0.8, rng)
    t = t[rng.random(len(t)) < np.exp(-t / 0.6)] + 0.08
    bubbles(foam, sr, rng, t, 450, 2600, amp=1.0)
    place(out, foam, 0, gain=0.3 * np.std(w) / (np.std(foam) + 1e-9))
    return out


@event("water.bubbles", 4, "Bulles", "Bubbles rise")
def water_bubbles(rng, sr, v):
    dur = rng.uniform(0.7, 1.2)
    n = int(dur * sr)
    out = np.zeros(n + int(0.3 * sr))
    cnt = int(rng.integers(8, 24))
    t = np.sort(rng.exponential(dur * 0.3, cnt).clip(0, dur * 0.9))
    bubbles(out, sr, rng, t, 160, 900, amp=1.0, sigma=(0.2, 0.9))
    whoosh = noise_burst(rng, sr, dur, 0.05, dur * 0.4, [LP(500), HP(80)], kind="pink")
    place(out, whoosh, 0, gain=0.25 * np.max(np.abs(out)) / (np.max(np.abs(whoosh)) + 1e-9))
    return filt(out, [LP(2600)], sr)[: len(out)]


# ====================================================================================================== WOOD

@event("wood.creak_small", 6, "Le bois grince", "Wood creaks")
def wood_creak_small(rng, sr, v):
    dur = rng.uniform(0.3, 0.7)
    r0 = rng.uniform(140, 300)
    return creak(rng, sr, dur, r0, r0 * rng.uniform(0.7, 1.6), body_modes(rng, 420, 3000, 14, 0.02, 0.09),
                 shape=rng.choice(["exp", "bump", "dip"]), noise_amt=0.05, noise_band=(2200, 1.0))


@event("wood.creak_large", 6, "Le bois travaille", "Timbers creak")
def wood_creak_large(rng, sr, v):
    dur = rng.uniform(0.6, 1.3)
    r0 = rng.uniform(35, 110)
    y = creak(rng, sr, dur, r0, r0 * rng.uniform(0.6, 1.8), body_modes(rng, 150, 1600, 18, 0.03, 0.18),
              shape=rng.choice(["exp", "bump", "rise_fall"]), jitter=0.15, noise_amt=0.03, noise_band=(1200, 0.9))
    return add_reverb(y, reverb_ir(0.5, sr, rng, bright=0.6), 0.15)


@event("wood.creak_deep", 6, "Craquement profond", "Deep timber groan", att=24)
def wood_creak_deep(rng, sr, v):
    dur = rng.uniform(1.0, 2.2)
    r0 = rng.uniform(9, 28)
    modes = body_modes(rng, 60, 1000, 16, 0.08, 0.4, tilt=-0.15)
    y = creak(rng, sr, dur, r0, r0 * rng.uniform(0.6, 1.6), modes, shape=rng.choice(["bump", "exp", "rise_fall"]),
              jitter=0.25, width=3, noise_amt=0.02, noise_band=(600, 0.8), amp_jitter=0.5)
    if rng.random() < 0.6:
        th = excite(rng, sr, body_modes(rng, 45, 90, 3, 0.25, 0.45, 0.0), soft=24)
        y = mixlen(y, 0.5 * np.max(np.abs(y)) * norm(th))
    return add_reverb(y, reverb_ir(0.7, sr, rng, bright=0.4), 0.22)


@event("wood.hull_groan", 4, "La coque gémit", "Hull groans", att=24)
def wood_hull_groan(rng, sr, v):
    dur = rng.uniform(1.6, 3.0)
    r0 = rng.uniform(14, 30)
    hollow = body_modes(rng, 70, 520, 14, 0.2, 0.6, tilt=-0.1)
    a = creak(rng, sr, dur, r0, r0 * rng.uniform(1.2, 2.0), hollow, shape="bump", jitter=0.2, width=3,
              noise_amt=0.0, env_peak=rng.uniform(0.35, 0.6))
    d2 = dur * rng.uniform(0.4, 0.7)
    r1 = rng.uniform(55, 110)
    b = creak(rng, sr, d2, r1, r1 * rng.uniform(0.7, 1.3), body_modes(rng, 120, 900, 12, 0.05, 0.2),
              shape="bump", jitter=0.08, noise_amt=0.0)
    y = mixlen(a, np.concatenate([np.zeros(int((dur - d2) * rng.uniform(0.2, 0.8) * sr)),
                                  0.55 * np.max(np.abs(a)) * norm(b)]))
    return add_reverb(y, reverb_ir(0.85, sr, rng, bright=0.35), 0.3)


@event("wood.mast_creak", 4, "Le mât craque", "Mast creaks", att=24)
def wood_mast_creak(rng, sr, v):
    dur = rng.uniform(0.8, 1.6)
    f1 = rng.uniform(140, 230)
    beam = np.array([1.0, 2.76, 5.40, 8.93]) * f1
    bf, bt, ba = body_modes(rng, 300, 2000, 10, 0.03, 0.12)
    modes = (np.concatenate([beam, bf]), np.concatenate([[0.25, 0.15, 0.08, 0.05], bt]),
             np.concatenate([[1.0, 0.6, 0.35, 0.2], ba * 0.5]))
    r0 = rng.uniform(40, 140)
    y = creak(rng, sr, dur, r0, r0 * rng.uniform(0.6, 1.7), modes, shape=rng.choice(["exp", "bump"]), jitter=0.14)
    if rng.random() < 0.5:
        sq = creak(rng, sr, 0.2, rng.uniform(400, 700), rng.uniform(500, 900), body_modes(rng, 900, 3500, 6, 0.01, 0.04),
                   shape="bump", jitter=0.05, noise_amt=0.0)
        y = mixlen(y, np.concatenate([np.zeros(int(dur * 0.7 * sr)), 0.3 * np.max(np.abs(y)) * norm(sq)]))
    return add_reverb(y, reverb_ir(0.6, sr, rng, bright=0.6), 0.12)


@event("wood.rudder", 4, "Le gouvernail grince", "Rudder creaks")
def wood_rudder(rng, sr, v):
    dur = rng.uniform(0.6, 1.2)
    r0 = rng.uniform(70, 200)
    y = creak(rng, sr, dur, r0, r0 * rng.uniform(0.6, 1.5), body_modes(rng, 250, 2200, 14, 0.03, 0.12),
              shape=rng.choice(["exp", "bump", "dip"]), jitter=0.1)
    k = knock(rng, sr, 160, 900, 8, 0.03, 0.09, click=0.2)
    pos = 0 if rng.random() < 0.5 else int(dur * 0.85 * sr)
    out = mixlen(y, np.concatenate([np.zeros(pos), 0.7 * np.max(np.abs(y)) * norm(k)]))
    g = np.zeros(len(out))
    bubbles(g, sr, rng, rng.uniform(0.0, dur, rng.integers(2, 6)), 300, 900, amp=1.0)
    return out + 0.15 * np.max(np.abs(out)) * norm(g)


@event("wood.strain_loop", 3, "La structure vibre", "Hull strains", loop=True, level=-2.0, att=24)
def wood_strain_loop(rng, sr, v):
    n = loop_len(10.0, sr)
    L = n / sr
    out = np.zeros(n)
    for tt in poisson_times(rng.uniform(0.8, 1.1), L, rng, min_gap=0.25):
        d = rng.uniform(0.8, 2.0)
        r0 = rng.uniform(10, 35)
        c = creak(rng, sr, d, r0, r0 * rng.uniform(0.7, 1.5), body_modes(rng, 60, 600, 10, 0.08, 0.35, -0.15),
                  shape=rng.choice(["bump", "rise_fall"]), jitter=0.25, width=3, noise_amt=0.0, amp_jitter=0.5)
        place(out, norm(c) * rng.uniform(0.3, 1.0), int(tt * sr), circular=True)
    rum = filt(brown(n, rng, sr), [LP(120), HP(30)], sr, circular=True) * (0.7 + 0.3 * periodic_lfo(n, sr, rng, fmax=1.0))
    out += loudness_match(rum, out, 0.6)
    f = harmonic(rng.uniform(45, 70), n, sr)
    t = np.arange(n) / sr
    hum = np.sin(TWO_PI * f * t) * (0.6 + 0.4 * periodic_lfo(n, sr, rng, fmax=0.6))
    out += loudness_match(hum, out, 0.12)
    return cconv(out, reverb_ir(0.8, sr, rng, bright=0.3)) * 0.4 + out


@event("wood.wheel_creak", 4, "Une roue grince", "Wheel creaks")
def wood_wheel_creak(rng, sr, v):
    dur = rng.uniform(0.4, 0.9)
    r0 = rng.uniform(90, 260)
    return creak(rng, sr, dur, r0, r0 * rng.uniform(1.2, 1.8), body_modes(rng, 300, 2500, 14, 0.02, 0.1),
                 shape="bump", jitter=0.1, noise_amt=0.04, noise_band=(1800, 1.0))


@event("wood.axle_squeak", 4, "Un essieu couine", "Axle squeaks", level=-3.0)
def wood_axle_squeak(rng, sr, v):
    dur = rng.uniform(0.2, 0.5)
    r0 = rng.uniform(300, 650)
    return creak(rng, sr, dur, r0, r0 * rng.uniform(0.8, 1.4), body_modes(rng, 800, 4200, 10, 0.01, 0.05),
                 shape=rng.choice(["bump", "exp"]), jitter=0.05, noise_amt=0.02, noise_band=(3000, 1.2), width=1)


# ====================================================================================================== ROPE

@event("rope.tension", 6, "Les cordages se tendent", "Ropes strain")
def rope_tension(rng, sr, v):
    dur = rng.uniform(0.5, 1.2)
    r0 = rng.uniform(160, 380)
    y = creak(rng, sr, dur, r0, r0 * rng.uniform(1.1, 1.7), body_modes(rng, 600, 3500, 12, 0.015, 0.06),
              shape="exp", env_peak=rng.uniform(0.5, 0.75), jitter=0.1, noise_amt=0.05, noise_band=(2500, 1.0))
    n = len(y)
    cr = np.zeros(n)
    for tt in poisson_times(30.0, dur, rng):
        k = knock(rng, sr, 2000, 6000, 3, 0.003, 0.01, click=0.5)
        place(cr, k, int(tt * sr), gain=rng.uniform(0.2, 1.0) * swell(1000, 0.6)[min(999, int(tt / dur * 999))])
    return y + 0.2 * np.max(np.abs(y)) * norm(cr)


@event("rope.pulley", 5, "Une poulie couine", "Pulley squeaks")
def rope_pulley(rng, sr, v):
    out = np.zeros(int(0.9 * sr))
    clack = knock(rng, sr, 400, 2000, 10, 0.03, 0.07, click=0.4)
    place(out, clack, 0)
    d = rng.uniform(0.15, 0.35)
    r = rng.uniform(250, 500)
    sq = creak(rng, sr, d, r, r * rng.uniform(1.2, 1.8), body_modes(rng, 900, 3500, 8, 0.01, 0.04), shape="exp",
               jitter=0.06, noise_amt=0.02, width=1)
    place(out, norm(sq) * 0.8, int(rng.uniform(0.03, 0.1) * sr))
    if rng.random() < 0.5:
        place(out, knock(rng, sr, 400, 2000, 10, 0.03, 0.07, click=0.4), int(rng.uniform(0.35, 0.55) * sr), gain=0.6)
    return out


# ====================================================================================================== SAIL

def snap(rng, sr, strength=1.0, bright=2500.0):
    out = np.zeros(int(0.5 * sr))
    burst = noise_burst(rng, sr, 0.4, 0.003 if strength > 0.8 else 0.006, rng.uniform(0.06, 0.13) * (0.7 + 0.5 * strength),
                        [LP(bright * (0.7 + 0.6 * strength)), HP(120)], curve=4.0)
    place(out, norm(burst))
    bump = noise_burst(rng, sr, 0.3, 0.004, 0.09 + 0.08 * strength, [LP(160 if strength > 0.8 else 220)], kind="brown")
    place(out, norm(bump), 0, gain=0.6 * strength)
    return out


@event("sail.flap_light", 6, "La voile bat", "Sail flaps")
def sail_flap_light(rng, sr, v):
    out = np.zeros(int(1.0 * sr))
    t = 0.0
    for i in range(int(rng.integers(1, 4))):
        place(out, snap(rng, sr, rng.uniform(0.4, 0.7)), int(t * sr), gain=rng.uniform(0.5, 1.0) * (0.8 ** i))
        t += rng.uniform(0.08, 0.2)
    rust = noise_burst(rng, sr, 0.6, 0.03, 0.25, [BP(2200, 0.8)], curve=3.0)
    rust *= 0.5 + 0.5 * np.abs(smooth_random(len(rust), sr, rng, 40.0))
    place(out, 0.15 * norm(rust), int(0.02 * sr))
    return out


@event("sail.flap_strong", 6, "La voile claque", "Sail cracks", att=24)
def sail_flap_strong(rng, sr, v):
    dur = rng.uniform(0.8, 1.4)
    out = np.zeros(int(dur * sr) + int(0.3 * sr))
    place(out, snap(rng, sr, 1.0, 5000), 0)
    n = int(dur * sr)
    t = np.arange(n) / sr
    ph = np.cumsum(rng.uniform(11, 18) * (1.0 + 0.3 * smooth_random(n, sr, rng, 6.0))) / sr
    cyc = rng.uniform(0.35, 1.0, int(ph[-1]) + 2)[np.floor(ph).astype(int)]
    flut = filt(white(n, rng), [LP(2500), HP(100)], sr)[:n] * np.abs(np.sin(np.pi * ph)) ** 3 * cyc
    flut *= np.exp(-t / rng.uniform(0.25, 0.45)) * np.minimum(1, t / 0.05)
    place(out, 0.45 * norm(flut), int(0.05 * sr))
    if rng.random() < 0.5:
        place(out, snap(rng, sr, 0.7, 3500), int(rng.uniform(0.2, 0.4) * sr), gain=0.5)
    return out


@event("sail.flutter_loop", 3, "Les voiles battent", "Sails flutter", loop=True, level=-2.0)
def sail_flutter_loop(rng, sr, v):
    n = loop_len(6.0, sr)
    L = n / sr
    rate = rng.uniform(8, 12) * (1.0 + 0.3 * periodic_lfo(n, sr, rng, fmax=0.5))
    phase = np.cumsum(rate) / sr
    phase *= round(phase[-1]) / phase[-1]
    cycles = int(round(phase[-1]))
    cyc = rng.uniform(0.3, 1.0, cycles)[np.floor(phase).astype(int) % cycles]
    am = 0.2 + 0.8 * np.abs(np.sin(np.pi * phase)) ** 4 * cyc
    src = filt(white(n, rng), [LP(2200), HP(110)], sr, circular=True)
    gust = 0.55 + 0.45 * (0.5 + 0.5 * periodic_lfo(n, sr, rng, fmax=0.4))
    out = src * am * gust
    for tt in poisson_times(0.5, L, rng, min_gap=1.0):
        place(out, snap(rng, sr, 0.5), int(tt * sr), circular=True, gain=2.5 * rms(out))
    bump = filt(brown(n, rng, sr), [LP(150)], sr, circular=True) * am
    return out + loudness_match(bump, out, 0.5)


# ====================================================================================================== CHAIN

def link(rng, sr, f0, t60):
    return excite(rng, sr, metal_modes(rng, f0, 6, t60, spread=0.05), click=0.3, click_band=(3000, 12000))


@event("chain.rattle", 5, "Des chaînes cliquettent", "Chains rattle", sr=44100)
def chain_rattle(rng, sr, v):
    dur = rng.uniform(0.4, 1.0)
    out = np.zeros(int((dur + 0.3) * sr))
    pool = logu(rng, 1300, 3200, 3)
    cnt = int(rng.integers(10, 30))
    times = np.sort(dur * rng.beta(1.3, 2.2, cnt))
    for tt in times:
        f0 = pool[rng.integers(0, 3)] * rng.uniform(0.97, 1.03)
        place(out, link(rng, sr, f0, rng.uniform(0.04, 0.12)), int(tt * sr), gain=rng.uniform(0.3, 1.0))
    if rng.random() < 0.6:
        place(out, knock(rng, sr, 300, 900, 6, 0.03, 0.08, click=0.2), int(rng.uniform(0, dur * 0.5) * sr), gain=0.5)
    return filt(out, [HP(400)], sr)[: len(out)]


@event("chain.clank", 4, "Une lourde chaîne cogne", "Heavy chain clanks", sr=44100, att=24)
def chain_clank(rng, sr, v):
    dur = rng.uniform(0.7, 1.4)
    out = np.zeros(int((dur + 0.5) * sr))
    cnt = int(rng.integers(4, 10))
    pool = logu(rng, 450, 1100, 2)
    for i, tt in enumerate(np.sort(dur * rng.random(cnt) ** 1.3)):
        place(out, link(rng, sr, pool[i % 2] * rng.uniform(0.95, 1.05), rng.uniform(0.12, 0.3)), int(tt * sr),
              gain=rng.uniform(0.5, 1.0))
        th = noise_burst(rng, sr, 0.12, 0.002, 0.03, [LP(400)], kind="brown")
        place(out, norm(th), int(tt * sr), gain=0.5)
    scr = noise_burst(rng, sr, 0.3, 0.02, 0.1, [BP(2200, 1.5)])
    place(out, 0.2 * norm(scr), int(rng.uniform(0, dur * 0.5) * sr))
    return out


# ====================================================================================================== OAR

@event("oar.stroke", 6, "Coup de rame", "Oar strokes",
       vanilla=[{"name": "minecraft:entity.boat.paddle_water", "type": "event", "volume": 0.6, "weight": 2}])
def oar_stroke(rng, sr, v):
    dur = 1.3
    n = int(dur * sr)
    out = np.zeros(n + int(0.3 * sr))
    slap = noise_burst(rng, sr, 0.15, 0.003, 0.04, [LP(1600), HP(150)])
    place(out, norm(slap) * 0.7)
    place(out, norm(bubble(rng.uniform(250, 480), sr, 1.0, 0.5)) * 0.8, int(0.008 * sr))
    b = np.zeros(int(0.5 * sr))
    bubbles(b, sr, rng, rng.uniform(0.0, 0.12, rng.integers(3, 7)), 350, 1500)
    place(out, 0.4 * norm(b))
    pd = rng.uniform(0.35, 0.5)
    m = int(pd * sr)

    def sw(times, freqs):
        x = np.clip(times / pd, 0, 1)[:, None]
        fc = 750 * (0.55 ** x)
        return peak_gain(freqs[None, :], fc, 1.4)

    swish = tv_filter(white(m, rng), sw, sr) * swell(m, 0.45, 1.2)
    place(out, 0.45 * norm(swish), int(0.03 * sr))
    t_exit = rng.uniform(0.45, 0.62)
    place(out, 0.4 * norm(splash(rng, sr, 0.4, 0.3, 1.1)), int(t_exit * sr))
    d = np.zeros(int(0.9 * sr))
    bubbles(d, sr, rng, t_exit + 0.05 + np.sort(rng.uniform(0, 0.55, rng.integers(4, 10))), 900, 2600)
    place(out, 0.3 * norm(d))
    place(out, knock(rng, sr, 500, 1600, 6, 0.02, 0.05, click=0.2), 0, gain=0.15)
    return out


@event("oar.creak", 4, "Le tolet grince", "Oarlock creaks", level=-2.0)
def oar_creak(rng, sr, v):
    dur = rng.uniform(0.3, 0.6)
    r0 = rng.uniform(120, 300)
    return creak(rng, sr, dur, r0, r0 * rng.uniform(1.1, 1.6), body_modes(rng, 350, 2500, 12, 0.02, 0.08), shape="bump",
                 noise_amt=0.06, noise_band=(1500, 0.8))


# ====================================================================================================== IMPACT

@event("impact.wood_light", 4, "Choc de bois", "Wood bumps", level=1.0)
def impact_wood_light(rng, sr, v):
    k = knock(rng, sr, 180, 1800, 16, 0.04, 0.15, click=0.5)
    out = np.zeros(int(0.8 * sr))
    place(out, norm(k))
    place(out, rattle(rng, sr, int(rng.integers(3, 7)), 0.25, 300, 1600, 0.02, 0.06), int(0.03 * sr), gain=0.3)
    place(out, norm(noise_burst(rng, sr, 0.2, 0.002, 0.04, [LP(220)], kind="brown")), 0, gain=0.7)
    return out


@event("impact.wood_medium", 4, "Choc contre la coque", "Hull bumps", level=1.5, att=24)
def impact_wood_medium(rng, sr, v):
    out = np.zeros(int(1.3 * sr))
    place(out, norm(knock(rng, sr, 90, 1100, 18, 0.08, 0.35, click=0.6, tilt=-0.2)))
    place(out, norm(noise_burst(rng, sr, 0.3, 0.002, 0.07, [LP(180)], kind="brown")), 0, gain=0.9)
    place(out, rattle(rng, sr, int(rng.integers(4, 9)), 0.4, 250, 1400, 0.02, 0.08), int(0.05 * sr), gain=0.25)
    c = creak(rng, sr, 0.5, rng.uniform(25, 50), rng.uniform(15, 30), body_modes(rng, 80, 700, 10, 0.05, 0.25),
              shape="exp", noise_amt=0.0, env_peak=0.2)
    place(out, 0.25 * norm(c), int(0.12 * sr))
    return add_reverb(out, reverb_ir(0.6, sr, rng, bright=0.5), 0.15)


@event("impact.wood_large", 4, "Choc violent contre la coque", "Hull crashes", level=2.0, att=32)
def impact_wood_large(rng, sr, v):
    out = np.zeros(int(2.0 * sr))
    th = excite(rng, sr, body_modes(rng, 40, 110, 5, 0.4, 0.8, 0.0), soft=10)
    place(out, norm(th))
    place(out, norm(noise_burst(rng, sr, 0.08, 0.001, 0.012, [HP(300)])), 0, gain=0.7)
    place(out, norm(knock(rng, sr, 150, 900, 14, 0.1, 0.3, click=0.0)), 0, gain=0.6)
    c = creak(rng, sr, rng.uniform(0.5, 0.8), rng.uniform(12, 25), rng.uniform(8, 15), body_modes(rng, 60, 600, 12, 0.1, 0.35),
              shape="exp", noise_amt=0.0, env_peak=0.15, jitter=0.25, width=3)
    place(out, 0.35 * norm(c), int(0.1 * sr))
    place(out, rattle(rng, sr, int(rng.integers(6, 12)), 0.6, 200, 1500, 0.02, 0.1), int(0.06 * sr), gain=0.25)
    place(out, 0.3 * norm(splash(rng, sr, 0.9, 1.2, 0.9)), int(0.04 * sr))
    return add_reverb(out, reverb_ir(0.9, sr, rng, bright=0.4), 0.2)


@event("impact.metal", 4, "Choc métallique", "Metal clangs", sr=44100, level=1.0, att=24)
def impact_metal(rng, sr, v):
    out = np.zeros(int(1.8 * sr))
    clang = excite(rng, sr, metal_modes(rng, rng.uniform(180, 320), 9, rng.uniform(0.6, 1.2), spread=0.06), click=0.4,
                   click_band=(2000, 10000))
    place(out, norm(clang))
    place(out, norm(knock(rng, sr, 80, 400, 8, 0.06, 0.2, click=0.0)), 0, gain=0.8)
    for tt in np.sort(rng.uniform(0.04, 0.5, rng.integers(3, 7))):
        place(out, excite(rng, sr, metal_modes(rng, rng.uniform(900, 2500), 5, 0.08)), int(tt * sr), gain=rng.uniform(0.1, 0.3))
    return out


# ====================================================================================================== STEAM

@event("steam.engine_loop", 3, "Une machine ronronne", "Engine hums", loop=True, att=24)
def steam_engine_loop(rng, sr, v):
    n = loop_len(6.0, sr)
    L = n / sr
    t = np.arange(n) / sr
    f0 = harmonic(rng.uniform(38, 55), n, sr)
    tone = np.zeros(n)
    for h in range(1, 13):
        tone += rng.uniform(0.4, 1.0) / h ** 1.2 * np.sin(TWO_PI * h * f0 * t + rng.uniform(0, TWO_PI))
    tone *= 0.85 + 0.15 * periodic_lfo(n, sr, rng, fmax=2.0)
    fc = harmonic(rng.uniform(3.5, 5.5), n, sr)
    chug = filt(white(n, rng), [BP(rng.uniform(500, 900), 0.9)], sr, circular=True) * np.abs(np.sin(np.pi * fc * t)) ** 6
    rum = filt(brown(n, rng, sr), [LP(150)], sr, circular=True)
    out = loudness_match(tone, rum, 1.0) + loudness_match(chug, rum, 0.7) + rum
    ticks = np.zeros(n)
    for tt in poisson_times(18.0, L, rng):
        place(ticks, excite(rng, sr, metal_modes(rng, rng.uniform(1800, 3500), 4, 0.03)), int(tt * sr), circular=True,
              gain=rng.uniform(0.3, 1.0))
    return out + loudness_match(ticks, out, 0.12)


@event("steam.piston_loop", 3, "Des pistons cognent", "Pistons pound", loop=True, att=24)
def steam_piston_loop(rng, sr, v):
    n = loop_len(4.8, sr)
    L = n / sr
    beats = int(round(L / rng.uniform(0.28, 0.36) / 2)) * 2
    out = np.zeros(n)
    thunk_modes = body_modes(rng, 110, 600, 8, 0.06, 0.15, -0.2)
    for i in range(beats):
        t0 = (i + 0.37) * L / beats
        g = rng.uniform(0.85, 1.15)
        if i % 2 == 0:
            th = excite(rng, sr, (thunk_modes[0] * rng.uniform(0.98, 1.02), thunk_modes[1], thunk_modes[2]), click=0.15)
            place(out, norm(th) * g, int(t0 * sr), circular=True)
            place(out, norm(noise_burst(rng, sr, 0.15, 0.002, 0.04, [LP(200)], kind="brown")) * 0.6 * g, int(t0 * sr),
                  circular=True)
        else:
            th = excite(rng, sr, (thunk_modes[0] * 1.12, thunk_modes[1], thunk_modes[2]), click=0.1)
            place(out, norm(th) * 0.6 * g, int(t0 * sr), circular=True)
        ts = noise_burst(rng, sr, 0.25, 0.006, rng.uniform(0.05, 0.1), [BP(rng.uniform(2200, 4500), 1.2)], curve=3.5)
        place(out, norm(ts) * 0.35 * g, int((t0 + L / beats * 0.45) * sr), circular=True)
        place(out, excite(rng, sr, metal_modes(rng, rng.uniform(2500, 3500), 4, 0.02)) * 0.12, int((t0 + 0.02) * sr),
              circular=True)
    return out


@event("steam.gears_loop", 3, "Des engrenages tournent", "Gears turn", loop=True, level=-2.0)
def steam_gears_loop(rng, sr, v):
    n = loop_len(4.0, sr)
    L = n / sr
    t = np.arange(n) / sr
    out = np.zeros(n)
    fr = harmonic(rng.uniform(14, 24), n, sr)
    teeth = int(rng.integers(12, 20))
    k = int(round(fr * L))
    pat = rng.uniform(0.5, 1.0, teeth)
    modes = metal_modes(rng, rng.uniform(1600, 2600), 5, 0.025)
    for i in range(k):
        place(out, excite(rng, sr, (modes[0] * rng.uniform(0.99, 1.01), modes[1], modes[2])) * pat[i % teeth],
              int((i + 0.41) * L / k * sr), circular=True)
    fr2 = harmonic(rng.uniform(4.5, 8.0), n, sr)
    k2 = int(round(fr2 * L))
    m2 = metal_modes(rng, rng.uniform(600, 1100), 5, 0.06)
    for i in range(k2):
        place(out, excite(rng, sr, m2) * 0.7 * rng.uniform(0.8, 1.0), int((i * L / k2 + 0.013) * sr), circular=True)
    whine = np.sin(TWO_PI * harmonic(rng.uniform(300, 600), n, sr) * t) * (0.6 + 0.4 * periodic_lfo(n, sr, rng, fmax=1.0))
    out += loudness_match(whine, out, 0.06)
    rum = filt(brown(n, rng, sr), [LP(200)], sr, circular=True)
    return out + loudness_match(rum, out, 0.35)


@event("steam.paddle_wheel_loop", 3, "La roue à aubes brasse l'eau", "Paddle wheel churns", loop=True, att=24)
def steam_paddle_wheel_loop(rng, sr, v):
    n = loop_len(6.0, sr)
    L = n / sr
    t = np.arange(n) / sr
    pr = harmonic(rng.uniform(2.6, 3.6), n, sr)
    k = int(round(pr * L))
    out = np.zeros(n)
    for i in range(k):
        t0 = (i + 0.33) * L / k
        s = np.zeros(int(0.6 * sr))
        place(s, norm(noise_burst(rng, sr, 0.3, 0.004, 0.06, [LP(1200), HP(90)])))
        place(s, norm(noise_burst(rng, sr, 0.2, 0.003, 0.06, [LP(200)], kind="brown")), 0, gain=0.6)
        place(s, norm(noise_burst(rng, sr, 0.5, 0.02, 0.18, [HP(500), LP(4000)], curve=3.0)), int(0.03 * sr), gain=0.4)
        b = np.zeros(len(s))
        bubbles(b, sr, rng, rng.uniform(0.02, 0.3, rng.integers(5, 12)), 400, 2000)
        place(s, 0.25 * norm(b))
        place(out, s * rng.uniform(0.8, 1.1), int(t0 * sr), circular=True)
    churn = filt(pink(n, rng, sr), [HP(300), LP(2500)], sr, circular=True) * (0.6 + 0.4 * np.abs(np.sin(np.pi * pr * t)))
    out += loudness_match(churn, out, 0.5)
    rev = max(1, k // 8)
    for i in range(rev):
        c = creak(rng, sr, 0.35, rng.uniform(80, 160), rng.uniform(90, 200), body_modes(rng, 300, 2000, 8, 0.02, 0.08),
                  shape="bump", noise_amt=0.0)
        place(out, norm(c) * 0.15 * np.max(np.abs(out)), int((i * L / rev + 0.11) * sr), circular=True)
    return out


@event("steam.exhaust", 5, "Échappement de vapeur", "Steam chuffs")
def steam_exhaust(rng, sr, v):
    out = np.zeros(int(0.8 * sr))
    for i in range(int(rng.integers(1, 3))):
        p = noise_burst(rng, sr, 0.5, 0.006, rng.uniform(0.12, 0.25), [HP(250), LP(3000), PEAK(rng.uniform(600, 1000), 1.0, 5)],
                        curve=3.5)
        pf = noise_burst(rng, sr, 0.3, 0.005, 0.08, [LP(150)], kind="brown")
        g = 1.0 if i == 0 else 0.7
        pos = 0 if i == 0 else int(rng.uniform(0.15, 0.25) * sr)
        place(out, norm(p) * g, pos)
        place(out, norm(pf) * 0.5 * g, pos)
    return out


@event("steam.hiss", 4, "La vapeur siffle", "Steam hisses", sr=44100, level=-2.0)
def steam_hiss(rng, sr, v):
    dur = rng.uniform(0.8, 1.8)
    n = int(dur * sr)
    t = np.arange(n) / sr
    y = filt(white(n, rng), [HP(1500), LP(8000), PEAK(rng.uniform(3000, 5000), 1.2, 5)], sr)[:n]
    y *= 1.0 + 0.12 * np.sin(TWO_PI * rng.uniform(25, 40) * t)
    env = envelope(t, [(0, 0), (rng.uniform(0.04, 0.08), 1), (dur - 0.3, 0.85), (dur, 0)])
    y *= env
    if rng.random() < 0.6:
        y += 0.05 * np.std(y) * 3 * np.sin(TWO_PI * rng.uniform(3000, 5000) * t) * env
    return y


@event("steam.clank", 5, "Cliquetis métallique", "Machinery clanks", sr=44100,
       vanilla=[{"name": "minecraft:block.piston.extend", "type": "event", "volume": 0.35, "pitch": 0.8},
                {"name": "minecraft:block.piston.contract", "type": "event", "volume": 0.35, "pitch": 0.8}])
def steam_clank(rng, sr, v):
    out = np.zeros(int(0.9 * sr))
    t = 0.0
    for i in range(int(rng.integers(1, 4))):
        place(out, norm(excite(rng, sr, metal_modes(rng, rng.uniform(400, 1200), 7, rng.uniform(0.08, 0.3)), click=0.3,
                               click_band=(2000, 9000))), int(t * sr), gain=rng.uniform(0.6, 1.0))
        place(out, norm(knock(rng, sr, 100, 320, 5, 0.03, 0.06)), int(t * sr), gain=0.5)
        t += rng.uniform(0.07, 0.18)
    return out


@event("steam.whistle", 3, "Sifflet de chaudière", "Boiler whistle blows", sr=44100, level=-2.0, att=48)
def steam_whistle(rng, sr, v):
    dur = rng.uniform(1.6, 2.4)
    n = int(dur * sr)
    t = np.arange(n) / sr
    base = rng.uniform(280, 360)
    chord = [1.0, 1.26, 1.5] if rng.random() < 0.5 else [1.0, 1.19, 1.5]
    bend = 1.0 - 0.03 * np.exp(-t / 0.06)
    vib = 1.0 + 0.002 * np.sin(TWO_PI * 5.0 * t)
    env = envelope(t, [(0, 0), (0.12, 1.0), (dur - 0.35, 0.92), (dur, 0)])
    y = np.zeros(n)
    for r in chord:
        f = base * r * bend * vib
        y += sweep_tone(sr, f, 1.0, [1.0, 0.35, 0.18, 0.08, 0.05, 0.03], rng.uniform(0, TWO_PI))
        y += 0.15 * filt(white(n, rng), [BP(base * r, 12)], sr)[:n] * 8
    y *= env
    y += 0.08 * filt(white(n, rng), [HP(2000)], sr)[:n] * env * np.std(y)
    return add_reverb(y, reverb_ir(1.2, sr, rng, bright=0.6), 0.25)


@event("steam.shift", 4, "La machine change de régime", "Engine shifts", sr=44100)
def steam_shift(rng, sr, v):
    dur = rng.uniform(0.6, 1.0)
    r0 = rng.uniform(90, 180)
    f, t60, a = metal_modes(rng, rng.uniform(250, 450), 9, 0.3, spread=0.08)
    y = creak(rng, sr, dur, r0, r0 * rng.uniform(0.6, 1.6), (f, t60, a), shape=rng.choice(["exp", "bump"]), jitter=0.08,
              noise_amt=0.03, noise_band=(2500, 1.0))
    out = np.zeros(len(y) + int(0.4 * sr))
    place(out, norm(y))
    cl = excite(rng, sr, metal_modes(rng, rng.uniform(150, 300), 7, 0.25), click=0.3)
    place(out, norm(cl) * 0.8, int(dur * 0.9 * sr))
    place(out, norm(knock(rng, sr, 90, 300, 5, 0.04, 0.08)) * 0.6, int(dur * 0.9 * sr))
    return out


# ====================================================================================================== GHOST

@event("ghost.old_wood", 5, "Le vieux bois craque", "Ancient timbers creak", level=-2.0)
def ghost_old_wood(rng, sr, v):
    dur = rng.uniform(0.8, 1.8)
    r0 = rng.uniform(25, 80)
    y = creak(rng, sr, dur, r0, r0 * rng.uniform(0.5, 2.0), body_modes(rng, 120, 1400, 14, 0.03, 0.15), shape="bump",
              jitter=0.18, noise_amt=0.02)
    y = add_reverb(y, reverb_ir(rng.uniform(1.5, 2.5), sr, rng, bright=0.4), 0.5, 0.8)
    return filt(y, [LP(3000)], sr)[: len(y)]


@event("ghost.breath", 5, "Souffle spectral", "Spectral breath", level=-4.0)
def ghost_breath(rng, sr, v):
    dur = rng.uniform(1.6, 3.0)
    n = int(dur * sr)
    F1 = rng.uniform(300, 600)
    F2 = rng.uniform(800, 1400)
    g1 = rng.uniform(0.7, 1.3)
    tracks = [lambda tt: F1 * (1 + 0.15 * np.sin(np.pi * tt / dur)) * g1,
              lambda tt: F2 * (1 - 0.2 * tt / dur),
              lambda tt: 2500 + 0 * tt]
    y = tv_filter(pink(n, rng, sr), lambda tt, ff: formant_gain(tt, ff, tracks, widths=(120, 180, 300)), sr)
    y *= swell(n, rng.uniform(0.3, 0.5), 1.3)
    t = np.arange(n) / sr
    hollow = np.sin(TWO_PI * np.cumsum(rng.uniform(150, 260) * (1 + 0.01 * np.sin(TWO_PI * 0.7 * t))) / sr)
    y += 0.06 * np.std(y) * 3 * hollow * swell(n, 0.5, 2)
    y = add_reverb(y, reverb_ir(2.0, sr, rng, bright=0.3), 0.6, 0.7)
    return filt(y, [LP(4000), HP(120)], sr)[: len(y)]


@event("ghost.eerie_creak", 4, "Grincement inquiétant", "Eerie creak", level=-3.0)
def ghost_eerie_creak(rng, sr, v):
    dur = rng.uniform(1.5, 3.0)
    r0 = rng.uniform(40, 90)
    r1 = rng.uniform(150, 300)
    if rng.random() < 0.5:
        r0, r1 = r1, r0
    y = creak(rng, sr, dur, r0, r1, body_modes(rng, 200, 2000, 12, 0.03, 0.12), shape=rng.choice(["exp", "bump"]),
              jitter=0.05, noise_amt=0.01, env_peak=rng.uniform(0.4, 0.7), wobble=0.06)
    y = add_reverb(y, reverb_ir(2.2, sr, rng, bright=0.4), 0.5, 0.8)
    return filt(y, [LP(3500)], sr)[: len(y)]


VOWELS = {"a": (750, 1250, 2600), "e": (450, 1900, 2600), "i": (300, 2300, 3000), "o": (480, 850, 2500),
          "u": (330, 800, 2300), "eu": (420, 1500, 2400), "ou": (320, 700, 2400)}


@event("ghost.whisper", 5, "Murmures lointains", "Distant whispers", level=-6.0)
def ghost_whisper(rng, sr, v):
    syl = int(rng.integers(3, 8))
    segs = []
    t = 0.05
    for i in range(syl):
        cons = rng.random() < 0.6
        cd = rng.uniform(0.04, 0.11) if cons else 0.0
        vd = rng.uniform(0.11, 0.24)
        segs.append((t, cd, vd, VOWELS[list(VOWELS)[rng.integers(0, len(VOWELS))]], rng.uniform(2200, 4500)))
        t += cd + vd + rng.uniform(0.02, 0.12)
        if rng.random() < 0.2:
            t += rng.uniform(0.15, 0.3)
    dur = t + 0.1
    n = int(dur * sr)
    tt = np.arange(n) / sr
    amp = np.zeros(n)
    f_tracks = np.zeros((3, n)) + np.array(VOWELS["eu"])[:, None]
    hiss_amp = np.zeros(n)
    hiss_f = np.full(n, 3000.0)
    for (t0, cd, vd, fm, cf) in segs:
        if cd > 0:
            a, b = int(t0 * sr), int((t0 + cd) * sr)
            hiss_amp[a:b] = np.maximum(hiss_amp[a:b], np.sin(np.pi * np.linspace(0, 1, b - a)))
            hiss_f[a:b] = cf
        a, b = int((t0 + cd) * sr), int((t0 + cd + vd) * sr)
        amp[a:b] = np.maximum(amp[a:b], np.sin(np.pi * np.linspace(0, 1, b - a)) ** 0.8)
        for k in range(3):
            f_tracks[k, a:b] = fm[k] * rng.uniform(0.92, 1.08)
    sm = np.hanning(int(0.03 * sr))
    sm /= sm.sum()
    f_tracks = np.array([np.convolve(f, sm, mode="same") for f in f_tracks])
    f_tracks[:, : len(sm)] = f_tracks[:, len(sm): len(sm) + 1]
    f_tracks[:, -len(sm):] = f_tracks[:, -len(sm) - 1: -len(sm)]
    tracks = [lambda x, k=k: np.interp(x, tt, f_tracks[k]) for k in range(3)]
    voiced = tv_filter(white(n, rng), lambda x, ff: formant_gain(x, ff, tracks, widths=(90, 130, 200), floor=0.01), sr)
    voiced *= amp
    hiss = tv_filter(white(n, rng), lambda x, ff: peak_gain(ff[None, :], np.interp(x, tt, hiss_f)[:, None], 1.5), sr)
    hiss *= hiss_amp
    y = voiced + 0.6 * hiss * (np.std(voiced) / (np.std(hiss) + 1e-9))
    y = add_reverb(y, reverb_ir(2.5, sr, rng, bright=0.3), 0.75, 0.35)
    return filt(y, [LP(2600), HP(220)], sr)[: len(y)]


@event("ghost.ambience_loop", 3, "Ambiance spectrale", "Spectral ambience", loop=True, level=-5.0)
def ghost_ambience_loop(rng, sr, v):
    n = loop_len(12.0, sr)
    L = n / sr
    src = pink(n, rng, sr)
    c = [periodic_lfo(n, sr, rng, fmax=0.25) for _ in range(3)]
    base = [rng.uniform(300, 450), rng.uniform(600, 850), rng.uniform(1000, 1300)]

    def gain(times, freqs):
        i = (times / L * n).astype(int) % n
        G = 0.04 + np.zeros((len(times), len(freqs)))
        for k in range(3):
            G += [1.0, 0.6, 0.35][k] * peak_gain(freqs[None, :], (base[k] * 1.25 ** c[k][i])[:, None], 6.0)
        return G * (1.0 / np.sqrt(1 + (freqs[None, :] / 2500) ** 4))

    y = tv_filter(src, gain, sr, circular=True)
    y *= 0.6 + 0.4 * (0.5 + 0.5 * periodic_lfo(n, sr, rng, fmax=0.3))
    t = np.arange(n) / sr
    f = harmonic(rng.uniform(70, 110), n, sr)
    drone = np.sin(TWO_PI * f * t) + np.sin(TWO_PI * (f + 1.0 / L) * t + 1.0) + 0.5 * np.sin(TWO_PI * (2 * f + 2.0 / L) * t)
    y += loudness_match(drone, y, 0.15)
    return y


# ====================================================================================================== AIR

@event("air.rigging_wind_loop", 3, "Le vent siffle dans le gréement", "Wind whistles in the rigging", loop=True, level=-1.0)
def air_rigging_wind_loop(rng, sr, v):
    n = loop_len(10.0, sr)
    L = n / sr
    src = filt(pink(n, rng, sr), [HP(120), LP(3000)], sr, circular=True)
    gust = 0.5 + 0.5 * periodic_lfo(n, sr, rng, fmax=0.5)
    gust = 0.35 + 0.65 * gust
    wf = logu(rng, 350, 1100, 3)
    qs = rng.uniform(30, 60, 3)

    def gain(times, freqs):
        i = (times / L * n).astype(int) % n
        g = gust[i][:, None]
        G = g ** 1.2 * np.ones((1, len(freqs)))
        for k in range(3):
            G = G + 6.0 * g ** 3 * peak_gain(freqs[None, :], wf[k] * (0.9 + 0.2 * g), qs[k]) * [1.0, 0.6, 0.4][k]
        return G

    y = tv_filter(src, gain, sr, circular=True)
    rum = filt(brown(n, rng, sr), [LP(200)], sr, circular=True) * gust
    return y + loudness_match(rum, y, 0.3)


@event("air.burner", 4, "Le brûleur rugit", "Burner roars", level=-1.0, att=32)
def air_burner(rng, sr, v):
    dur = rng.uniform(1.6, 3.2)
    n = int(dur * sr)
    t = np.arange(n) / sr
    roar = filt(pink(n, rng, sr), [HP(150), LP(4500), PEAK(600, 0.7, 4)], sr)[:n]
    roar *= 1.0 + 0.35 * smooth_random(n, sr, rng, 40.0)
    roar *= envelope(t, [(0, 0), (0.06, 1.0), (dur - 0.25, 0.95), (dur, 0)])
    out = np.zeros(n + int(0.5 * sr))
    place(out, norm(roar))
    wh = noise_burst(rng, sr, 0.4, 0.01, 0.12, [LP(200)], kind="brown")
    place(out, norm(wh) * 0.8)
    place(out, 0.4 * sweep_tone(sr, np.linspace(90, 50, int(0.25 * sr)), 1.0) * np.exp(-np.arange(int(0.25 * sr)) / (0.07 * sr)))
    tail = noise_burst(rng, sr, 0.4, 0.005, 0.15, [HP(3000)])
    place(out, norm(tail) * 0.15, n - int(0.05 * sr))
    return out


@event("air.propeller_loop", 3, "Les hélices vrombissent", "Propellers whir", loop=True, att=24)
def air_propeller_loop(rng, sr, v):
    n = loop_len(4.0, sr)
    t = np.arange(n) / sr
    br = harmonic(rng.uniform(14, 22), n, sr)
    pulses = np.abs(np.sin(np.pi * br * t + rng.uniform(0, 3))) ** 6
    thrum = filt(pink(n, rng, sr), [LP(420), HP(40)], sr, circular=True) * (0.25 + 0.75 * pulses)
    tone = sum(np.sin(TWO_PI * h * br * t + rng.uniform(0, TWO_PI)) / h ** 1.5 for h in range(1, 11))
    whoosh = filt(pink(n, rng, sr), [BP(rng.uniform(650, 950), 0.7)], sr, circular=True) * (0.6 + 0.4 * pulses)
    wind = filt(pink(n, rng, sr), [HP(300), LP(2000)], sr, circular=True)
    out = thrum + loudness_match(tone, thrum, 0.45) + loudness_match(whoosh, thrum, 0.6) + loudness_match(wind, thrum, 0.2)
    return out * (0.9 + 0.1 * periodic_lfo(n, sr, rng, fmax=1.0))


@event("air.wind_gust", 4, "Une rafale de vent", "Wind gusts", level=-2.0)
def air_wind_gust(rng, sr, v):
    dur = rng.uniform(2.0, 3.2)
    n = int(dur * sr)
    f_lo, f_hi = rng.uniform(350, 500), rng.uniform(1000, 1500)
    pk = rng.uniform(0.4, 0.6)

    def gain(times, freqs):
        x = np.clip(times / dur, 0, 1)
        fc = f_lo + (f_hi - f_lo) * np.sin(np.pi * np.clip(x / (2 * pk), 0, 1))
        return 0.3 / np.sqrt(1 + (freqs[None, :] / 2500) ** 4) + peak_gain(freqs[None, :], fc[:, None], 1.2)

    y = tv_filter(pink(n, rng, sr), gain, sr) * swell(n, pk, 1.4)
    return filt(y, [HP(100)], sr)[:n]


# ====================================================================================================== CARAVAN

def rolling_bed(rng, sr, n, lp, pink_share=0.0, am_fmax=2.0, am_depth=0.15):
    """The continuous rumble of iron tyres on the ground (periodic): brown noise, plus some pink noise at speed."""
    rum = filt(brown(n, rng, sr), [LP(lp), HP(30)], sr, circular=True)
    if pink_share > 0:
        p = filt(pink(n, rng, sr), [LP(lp * 5), HP(60)], sr, circular=True)
        rum = rum + loudness_match(p, rum, pink_share)
    return rum * (1.0 - am_depth + am_depth * periodic_lfo(n, sr, rng, fmax=am_fmax))


def grit_bed(rng, sr, n, rate, band, dur=(0.001, 0.003)):
    """Small stones popping under the tyres: a Poisson cloud of tiny noise grains (periodic), heavy-tailed loudness."""
    g = np.zeros(n)
    for tt in poisson_times(rate, n / sr, rng):
        m = max(4, int(rng.uniform(*dur) * sr))
        place(g, white(m, rng) * np.hanning(m) * min(4.0, 0.2 + rng.pareto(2.5)), int(tt * sr), circular=True)
    return filt(g, [HP(band[0]), LP(band[1])], sr, circular=True)


def wheel_turns(rng, sr, n, revs, rattle_n=(2, 5), knock_band=(60, 160)):
    """Every turn of each wheel (revs: turns per second of each wheel, a whole number per loop): the joint of the iron
    tyre thumps, the hub knocks, the spokes rattle a little."""
    L = n / sr
    out = np.zeros(n)
    for rev in revs:
        k = max(1, int(round(rev * L)))
        off = rng.uniform(0.1, 0.9) * L / k
        for i in range(k):
            t0 = (off + (i + rng.uniform(-0.03, 0.03)) * L / k) % L
            place(out, excite(rng, sr, body_modes(rng, knock_band[0], knock_band[1], 3, 0.05, 0.1), soft=8), int(t0 * sr),
                  circular=True, gain=rng.uniform(0.6, 1.0))
            if rattle_n:
                place(out, rattle(rng, sr, int(rng.integers(*rattle_n)), 0.12, 300, 1500, 0.015, 0.05),
                      int((t0 + 0.01) * sr), circular=True, gain=0.4)
    return out


def wheel_creaks(rng, sr, n, rate, dur, r0, glide, min_gap=0.5, modes=(250, 1800)):
    """Wooden wheel and axle creaks (stick-slip through a wood body), placed around the loop; each one peaks at 0.6 to
    1 (sparse events are scaled on the bed's RMS by the caller, not loudness-matched: one creak is not louder because
    the draw gave few of them)."""
    out = np.zeros(n)
    for tt in poisson_times(rate, n / sr, rng, min_gap=min_gap):
        d = rng.uniform(*dur)
        a = rng.uniform(*r0)
        c = creak(rng, sr, d, a, a * rng.uniform(*glide), body_modes(rng, modes[0], modes[1], 9, 0.02, 0.08),
                  shape=rng.choice(["bump", "rise_fall"]), noise_amt=0.02, jitter=0.1, width=2)
        place(out, norm(c) * rng.uniform(0.6, 1.0), int(tt * sr), circular=True)
    return out


def jolts(rng, sr, n, rate_hz, rattle_p, lp=120.0, jitter=0.06):
    """The horse's gait shakes the shafts: a soft low thump at each stride (a whole number per loop), sometimes the
    body rattles after it."""
    L = n / sr
    out = np.zeros(n)
    k = max(1, int(round(rate_hz * L)))
    off = rng.uniform(0.1, 0.9) * L / k
    for i in range(k):
        t0 = (off + (i + rng.uniform(-jitter, jitter)) * L / k) % L
        th = noise_burst(rng, sr, 0.15, 0.004, 0.06, [LP(lp), HP(35)], kind="brown")
        place(out, norm(th), int(t0 * sr), circular=True, gain=rng.uniform(0.6, 1.0))
        if rng.random() < rattle_p:
            place(out, rattle(rng, sr, int(rng.integers(2, 5)), 0.1, 250, 1400, 0.015, 0.05), int((t0 + 0.02) * sr),
                  circular=True, gain=0.35)
    return out


# The three gaits of the caravans (1.42.0 speeds: walk ~0.09, trot ~0.17, gallop ~0.26 blocks per tick; wheels of about
# 0.6 block radius turn about 0.45, 0.9 and 1.4 times a second). Each loop has its own character, not just its own
# speed: the profiles cross-fade them with speed bands (when.min_speed / max_speed).

@event("caravan.wheels_slow_loop", 3, "Les roues roulent au pas", "Wheels roll slowly", loop=True, level=-3.0)
def caravan_wheels_slow_loop(rng, sr, v):
    """Walk: a quiet low rumble, single pebbles, and the slow wooden wheels creaking at each turn."""
    n = loop_len(8.0, sr)
    rum = rolling_bed(rng, sr, n, 110, 0.0, am_fmax=1.0, am_depth=0.2)
    out = rum.copy()
    out += loudness_match(grit_bed(rng, sr, n, 22, (700, 1700)), rum, 0.3)
    out += loudness_match(wheel_turns(rng, sr, n, (rng.uniform(0.42, 0.5), rng.uniform(0.55, 0.65)), rattle_n=(1, 3)), rum, 1.0)
    out += wheel_creaks(rng, sr, n, 0.45, (0.3, 0.6), (55, 100), (1.4, 2.2), min_gap=1.2) * (5.0 * rms(rum))
    pops = np.zeros(n)
    for tt in poisson_times(1.2, n / sr, rng):
        place(pops, knock(rng, sr, 700, 2500, 4, 0.01, 0.03, click=0.3), int(tt * sr), circular=True, gain=rng.uniform(0.3, 1.0))
    out += pops * (1.5 * rms(rum))
    return out


@event("caravan.wheels_medium_loop", 3, "Les roues roulent au trot", "Wheels rumble", loop=True, level=-1.0)
def caravan_wheels_medium_loop(rng, sr, v):
    """Trot: a steadier rumble with more grit, rhythmic thumps of the turns and of the trot, a few short creaks."""
    n = loop_len(8.0, sr)
    rum = rolling_bed(rng, sr, n, 170, 0.25, am_fmax=2.0, am_depth=0.15)
    out = rum.copy()
    out += loudness_match(grit_bed(rng, sr, n, 70, (900, 2400)), rum, 0.45)
    out += loudness_match(wheel_turns(rng, sr, n, (rng.uniform(0.85, 0.95), rng.uniform(1.1, 1.2))), rum, 0.8)
    out += loudness_match(jolts(rng, sr, n, rng.uniform(1.3, 1.5), 0.5), rum, 0.5)
    out += wheel_creaks(rng, sr, n, 0.3, (0.2, 0.35), (90, 160), (1.2, 1.8), min_gap=1.0) * (3.0 * rms(rum))
    return out


@event("caravan.wheels_fast_loop", 3, "Les roues grondent au galop", "Wheels rumble fast", loop=True)
def caravan_wheels_fast_loop(rng, sr, v):
    """Gallop: a dense rumble swelling with the strides, a spray of gravel, the body clattering, now and then a jolt."""
    n = loop_len(8.0, sr)
    L = n / sr
    rum = rolling_bed(rng, sr, n, 240, 0.45, am_fmax=3.0, am_depth=0.1)
    k = max(1, int(round(rng.uniform(1.9, 2.1) * L)))
    phase = k * np.arange(n) / n + rng.uniform(0, 1)
    rum *= 0.8 + 0.35 * (0.5 + 0.5 * np.cos(TWO_PI * phase)) ** 6
    out = rum.copy()
    out += loudness_match(grit_bed(rng, sr, n, 170, (900, 4000)), rum, 0.6)
    out += loudness_match(wheel_turns(rng, sr, n, (rng.uniform(1.3, 1.45), rng.uniform(1.65, 1.85)), rattle_n=(3, 6)), rum, 0.7)
    clatter = np.zeros(n)
    for tt in poisson_times(7.0, L, rng):
        place(clatter, knock(rng, sr, 250, 1600, 5, 0.015, 0.05, click=0.3), int(tt * sr), circular=True,
              gain=rng.uniform(0.2, 1.0))
    out += loudness_match(clatter, rum, 0.5)
    big = np.zeros(n)
    for tt in poisson_times(0.3, L, rng, min_gap=1.5):
        th = noise_burst(rng, sr, 0.2, 0.003, 0.08, [LP(160), HP(35)], kind="brown")
        place(big, norm(th), int(tt * sr), circular=True)
        place(big, norm(rattle(rng, sr, int(rng.integers(6, 11)), 0.25, 250, 1800, 0.02, 0.06)), int((tt + 0.015) * sr),
              circular=True, gain=0.6)
    out += big * (2.5 * rms(rum))
    out += wheel_creaks(rng, sr, n, 0.2, (0.12, 0.25), (140, 260), (1.1, 1.6), min_gap=1.0) * (1.5 * rms(rum))
    return out


@event("caravan.strap", 6, "Les sangles de cuir crissent", "Leather straps creak", level=-2.0)
def caravan_strap(rng, sr, v):
    out = np.zeros(int(1.0 * sr))
    t = 0.0
    for i in range(int(rng.integers(1, 3))):
        d = rng.uniform(0.2, 0.45)
        r0 = rng.uniform(50, 160)
        c = creak(rng, sr, d, r0, r0 * rng.uniform(0.8, 1.6), body_modes(rng, 250, 1800, 10, 0.012, 0.05),
                  shape=rng.choice(["bump", "exp"]), noise_amt=0.08, noise_band=(1200, 0.8), jitter=0.18, width=3)
        place(out, norm(c) * (1.0 if i == 0 else 0.6), int(t * sr))
        t += d + rng.uniform(0.03, 0.15)
    return out


@event("caravan.harness_jingle", 4, "Le harnais tinte", "Harness jingles", sr=44100, level=-3.0)
def caravan_harness_jingle(rng, sr, v):
    dur = rng.uniform(0.3, 0.6)
    out = np.zeros(int((dur + 0.3) * sr))
    pool = logu(rng, 2000, 4500, 3)
    for tt in np.sort(dur * rng.beta(1.2, 2.0, int(rng.integers(3, 8)))):
        place(out, excite(rng, sr, metal_modes(rng, pool[rng.integers(0, 3)], 5, rng.uniform(0.04, 0.15)), click=0.2,
                          click_band=(3000, 12000)), int(tt * sr), gain=rng.uniform(0.3, 1.0))
    return out


@event("caravan.lantern", 5, "Une lanterne grince sur son crochet", "Lantern creaks on its hook", sr=44100, level=-2.0)
def caravan_lantern(rng, sr, v):
    out = np.zeros(int(1.2 * sr))
    if rng.random() < 0.7:
        sq = creak(rng, sr, rng.uniform(0.1, 0.2), rng.uniform(400, 800), rng.uniform(500, 900),
                   metal_modes(rng, rng.uniform(1500, 2500), 5, 0.05), shape="bump", jitter=0.06, noise_amt=0.0, width=1)
        place(out, norm(sq) * 0.3)
    t = rng.uniform(0.05, 0.15)
    for i in range(int(rng.integers(1, 3))):
        f0 = rng.uniform(1800, 4000)
        place(out, norm(excite(rng, sr, glass_modes(rng, f0, rng.uniform(0.15, 0.5)), click=0.2, click_band=(4000, 15000))),
              int(t * sr), gain=1.0 if i == 0 else 0.6)
        place(out, norm(excite(rng, sr, metal_modes(rng, rng.uniform(600, 1500), 5, rng.uniform(0.05, 0.1)))), int(t * sr),
              gain=0.5)
        t += rng.uniform(0.12, 0.3)
    return out


@event("caravan.luggage", 5, "Les bagages s'entrechoquent", "Luggage rattles")
def caravan_luggage(rng, sr, v):
    out = np.zeros(int(1.2 * sr))
    t = 0.0
    for i in range(int(rng.integers(2, 5))):
        place(out, norm(knock(rng, sr, 150, 1000, 10, 0.03, 0.12, click=0.3)), int(t * sr), gain=rng.uniform(0.5, 1.0))
        place(out, norm(noise_burst(rng, sr, 0.15, 0.003, 0.05, [LP(300)], kind="brown")), int(t * sr), gain=0.4)
        cr = np.zeros(int(0.4 * sr))
        for tt in poisson_times(50.0, rng.uniform(0.1, 0.3), rng):
            place(cr, knock(rng, sr, 800, 3000, 3, 0.005, 0.02, click=0.3), int(tt * sr), gain=rng.uniform(0.2, 1.0))
        place(out, 0.25 * norm(cr), int((t + 0.01) * sr))
        t += rng.uniform(0.08, 0.22)
    return out


@event("caravan.fabric", 5, "La toile bruisse", "Canvas rustles", level=-4.0)
def caravan_fabric(rng, sr, v):
    dur = rng.uniform(0.5, 1.0)
    n = int(dur * sr)
    env = swell(n, rng.uniform(0.3, 0.6), 1.2)
    rust = filt(white(n, rng), [HP(700), LP(5000), PEAK(rng.uniform(1800, 3000), 1.0, 4)], sr)[:n]
    rust *= (0.25 + 0.75 * np.abs(smooth_random(n, sr, rng, rng.uniform(35, 60))) ** 2) * env
    out = np.zeros(n + int(0.1 * sr))
    place(out, norm(rust))
    cr = np.zeros(n + int(0.1 * sr))
    for tt in poisson_times(rng.uniform(15, 30), dur, rng):
        m = int(rng.uniform(0.003, 0.01) * sr)
        place(cr, white(m, rng) * np.hanning(m) * rng.uniform(0.3, 1.0) * env[min(n - 1, int(tt * sr))], int(tt * sr))
    place(out, 0.5 * norm(filt(cr, [BP(rng.uniform(2200, 4000), 0.9)], sr)[: len(cr)]))
    if rng.random() < 0.7:
        fl = noise_burst(rng, sr, 0.3, 0.012, 0.08, [LP(450)], kind="pink")
        place(out, norm(fl) * 0.7, int(rng.uniform(0, dur * 0.5) * sr))
    return out


@event("caravan.body_rattle", 4, "La caisse bringuebale", "Wagon body rattles")
def caravan_body_rattle(rng, sr, v):
    out = np.zeros(int(1.0 * sr))
    t = 0.0
    modes = body_modes(rng, 250, 1600, 10, 0.02, 0.07)
    for i in range(int(rng.integers(4, 11))):
        m = (modes[0] * rng.uniform(0.95, 1.05), modes[1], modes[2] * rng.uniform(0.5, 1.0, len(modes[2])))
        place(out, norm(excite(rng, sr, m, click=0.3)), int(t * sr), gain=rng.uniform(0.4, 1.0) * math.exp(-t / 0.4))
        t += rng.uniform(0.025, 0.07)
    return out


@event("caravan.gravel", 6, "Le gravier crisse sous les roues", "Gravel crunches under the wheels", level=-2.0)
def caravan_gravel(rng, sr, v):
    """A wheel rolls over a patch of gravel (variants 1-3) or of dry earth (4-6): a dense cloud of grains, split between a
    bright stony band and a duller soil band, a few bigger stones knocking, the low crush of the weight."""
    dirt = v > 3
    dur = rng.uniform(0.3, 0.7)
    n = int(dur * sr)
    env = swell(n, rng.uniform(0.25, 0.5), 1.0)
    m_out = n + int(0.08 * sr)
    stones = np.zeros(m_out)
    soil = np.zeros(m_out)
    for tt in poisson_times(rng.uniform(250, 500), dur, rng):
        e = env[min(n - 1, int(tt * sr))]
        if rng.random() > e:
            continue
        m = max(4, int(rng.uniform(0.0004, 0.002) * sr))
        g = min(3.0, 0.2 + rng.pareto(2.5)) * e
        target = soil if rng.random() < (0.65 if dirt else 0.3) else stones
        place(target, white(m, rng) * np.hanning(m) * g, int(tt * sr))
    stones = filt(stones, [BP(rng.uniform(2200, 4200) * (0.8 if dirt else 1.0), 0.8)], sr)[:m_out]
    soil = filt(soil, [BP(rng.uniform(450, 900), 0.7)], sr)[:m_out]
    out = norm(stones) * (0.6 if dirt else 1.0) + norm(soil) * (1.0 if dirt else 0.6)
    for tt in rng.uniform(0, dur * 0.8, int(rng.integers(1, 4 if dirt else 6))):
        place(out, norm(knock(rng, sr, 900, 3200, 4, 0.008, 0.03, click=0.3)), int(tt * sr), gain=rng.uniform(0.2, 0.5))
    crush = filt(brown(n, rng, sr), [LP(280), HP(50)], sr)[:n] * env
    place(out, norm(crush), 0, gain=0.35)
    return out


vanilla_event("caravan.horse_breath", "Le cheval souffle", "Horse breathes", [
    {"name": "minecraft:entity.horse.breathe", "type": "event", "volume": 0.8},
    {"name": "minecraft:entity.horse.breathe", "type": "event", "volume": 0.8, "pitch": 0.85}])
vanilla_event("caravan.horse_neigh", "Le cheval hennit", "Horse neighs", [
    {"name": "minecraft:entity.horse.ambient", "type": "event", "volume": 0.7}])
vanilla_event("caravan.horse_gallop", "Le cheval galope", "Horse gallops", [
    {"name": "minecraft:entity.horse.gallop", "type": "event", "volume": 0.6}])
vanilla_event("caravan.horse_snort", "Le cheval s'ébroue", "Horse snorts", [
    {"name": "minecraft:entity.horse.breathe", "type": "event", "volume": 1.0},
    {"name": "minecraft:entity.horse.breathe", "type": "event", "volume": 0.9, "pitch": 1.1}])


# ====================================================================================================== DRIVER
# The driver's reactions when the caravan changes speed (played by the caravan code at the change, not by a profile):
# mouth and leather noises only, no synthetic voice except the breathy "hooo".

def outdoor(x, sr, rng, wet=0.08, rt=0.25):
    """A touch of open-air space so that dry mouth noises do not sound pasted on."""
    return add_reverb(x, reverb_ir(rt, sr, rng, predelay=0.006, bright=0.6), wet)


def mouth_click(rng, sr, f1, lateral=True):
    """One tongue click: a sharp release of the tongue ringing in the mouth cavity (two or three short resonances, a
    weaker throat one), a wet noisy release (longer for the lateral click used on horses), a few saliva ticks and the
    dull thock of the tongue."""
    out = np.zeros(int(0.09 * sr))
    f1 = f1 * rng.uniform(0.96, 1.04)
    modes = (np.array([f1, f1 * rng.uniform(1.5, 1.9), f1 * rng.uniform(2.4, 3.1), rng.uniform(450, 750)]),
             np.array([rng.uniform(0.012, 0.025), rng.uniform(0.008, 0.016), rng.uniform(0.005, 0.01), rng.uniform(0.01, 0.02)]),
             np.array([1.0, rng.uniform(0.4, 0.8), rng.uniform(0.2, 0.4), rng.uniform(0.2, 0.5)]))
    place(out, norm(excite(rng, sr, modes, click=0.6, click_band=(2500, 9000))))
    rel = noise_burst(rng, sr, 0.05, 0.0005, rng.uniform(0.008, 0.02) * (1.6 if lateral else 1.0),
                      [BP(rng.uniform(2500, 4500), 1.2)], curve=4.0)
    place(out, norm(rel), int(0.0005 * sr), gain=rng.uniform(0.25, 0.5) * (1.3 if lateral else 0.8))
    for _ in range(int(rng.integers(0, 4))):
        m = max(8, int(rng.uniform(0.0003, 0.0012) * sr))
        tick = filt(white(m, rng), [HP(4000)], sr)[:m] * np.hanning(m)
        place(out, norm(tick), int(rng.uniform(0.004, 0.03) * sr), gain=rng.uniform(0.05, 0.15))
    thock = noise_burst(rng, sr, 0.03, 0.0005, 0.006, [LP(500), HP(120)], kind="pink")
    place(out, norm(thock), 0, gain=rng.uniform(0.15, 0.35))
    return out


@event("driver.click", 5, "Le cocher claque de la langue", "Driver clicks tongue", sr=44100, level=-3.0)
def driver_click(rng, sr, v):
    """« Clic-clic »: two or three lateral tongue clicks (variant 3: rounder palatal clicks), the same mouth each time."""
    count = [2, 2, 3, 2, 3][v - 1]
    lateral = v != 3
    f1 = rng.uniform(1300, 2100) if lateral else rng.uniform(2200, 3000)
    gap = rng.uniform(0.13, 0.22)
    out = np.zeros(int((count * gap + 0.3) * sr))
    t = rng.uniform(0.005, 0.02)
    for i in range(count):
        place(out, mouth_click(rng, sr, f1, lateral), int(t * sr), gain=rng.uniform(0.75, 1.0) * (1.0 if i == 0 else 0.9))
        t += gap * rng.uniform(0.85, 1.15)
    return filt(outdoor(out, sr, rng), [HP(150)], sr)[: len(out)]


def lip_kiss(rng, sr, f0):
    """One kiss to urge a horse: air sucked in through pursed lips gives a breathy squeak whose pitch rises as the lips
    tighten (narrow resonance on noise + a little tone), then the lips part with a wet smack."""
    d = rng.uniform(0.05, 0.12)
    n = int(d * sr)
    t = np.arange(n) / sr
    fc = f0 * rng.uniform(1.3, 1.9) ** ((t / d) ** 0.7)
    fc *= 1.0 + 0.02 * smooth_random(n, sr, rng, 60.0)
    q = rng.uniform(6, 10)
    sq = tv_filter(white(n, rng), lambda x, ff: peak_gain(ff[None, :], np.interp(x, t, fc)[:, None], q) + 0.015, sr)
    sq /= np.std(sq) + 1e-12
    body = (sq + rng.uniform(0.4, 0.9) * sweep_tone(sr, fc, 1.0)) * swell(n, rng.uniform(0.55, 0.8), 0.8)
    out = np.zeros(n + int(0.06 * sr))
    place(out, norm(body))

    def smack():
        modes = (np.array([rng.uniform(700, 1200), rng.uniform(1800, 2800), rng.uniform(3500, 5000)]),
                 np.array([0.012, 0.008, 0.005]) * rng.uniform(0.8, 1.3), np.array([1.0, 0.6, 0.3]))
        return norm(excite(rng, sr, modes, click=0.5, click_band=(2000, 9000)))

    place(out, smack(), 0, gain=0.12)
    place(out, smack(), n - int(0.004 * sr), gain=rng.uniform(0.5, 0.9))
    return out


@event("driver.kiss", 5, "Le cocher encourage le cheval d'un bisou", "Driver kisses to urge the horse", sr=44100, level=-3.0)
def driver_kiss(rng, sr, v):
    count = [2, 3, 1, 2, 3][v - 1]
    f0 = rng.uniform(1200, 2000)
    gap = rng.uniform(0.14, 0.22)
    out = np.zeros(int((count * (gap + 0.12) + 0.3) * sr))
    t = rng.uniform(0.01, 0.03)
    for i in range(count):
        place(out, lip_kiss(rng, sr, f0 * rng.uniform(0.95, 1.05)), int(t * sr), gain=rng.uniform(0.8, 1.0))
        t += gap * rng.uniform(0.85, 1.15)
    return filt(outdoor(out, sr, rng), [HP(250)], sr)[: len(out)]


@event("driver.rein_snap", 5, "Les rênes claquent", "Reins snap", sr=44100)
def driver_rein_snap(rng, sr, v):
    """The driver lifts the reins and lets them fall on the horse's back: the straps swish, land a few milliseconds
    apart (leather on hide: a bright slap over a dull, damped thump of the back), bounce once or twice; the rings of
    the bit and the buckles tinkle. Variants 3 and 5: two snaps (« hop, hop »)."""
    snaps = [1, 1, 2, 1, 2][v - 1]
    out = np.zeros(int((0.8 + 0.35 * (snaps - 1)) * sr))
    t = 0.0
    if rng.random() < 0.5:
        grip = creak(rng, sr, 0.12, rng.uniform(60, 120), rng.uniform(80, 160), body_modes(rng, 300, 1800, 8, 0.01, 0.04),
                     shape="bump", noise_amt=0.05, jitter=0.15, width=3)
        place(out, norm(grip), 0, gain=0.12)
        t = 0.06
    for k in range(snaps):
        sw_d = rng.uniform(0.1, 0.18)
        swn = int(sw_d * sr)
        tt = np.arange(swn) / sr
        fc = 350.0 * rng.uniform(3.5, 5.5) ** (tt / sw_d)
        sw = tv_filter(pink(swn, rng, sr), lambda x, ff: peak_gain(ff[None, :], np.interp(x, tt, fc)[:, None], 1.2) + 0.01, sr)
        place(out, norm(sw * swell(swn, 0.75, 1.5)), int(t * sr), gain=0.22)
        hit = t + sw_d * 0.92
        for j in range(2):
            dt = 0.0 if j == 0 else rng.uniform(0.004, 0.018)
            slap = noise_burst(rng, sr, 0.08, 0.0004, rng.uniform(0.008, 0.016),
                               [HP(250), LP(rng.uniform(5000, 7000)), PEAK(rng.uniform(1200, 2200), 1.0, 5)], curve=4.5)
            place(out, norm(slap), int((hit + dt) * sr), gain=1.0 if j == 0 else rng.uniform(0.5, 0.8))
        place(out, norm(excite(rng, sr, body_modes(rng, 90, 320, 5, 0.03, 0.08, tilt=-0.5), soft=3)), int(hit * sr), gain=0.45)
        place(out, norm(noise_burst(rng, sr, 0.12, 0.001, 0.035, [LP(260)], kind="brown")), int(hit * sr), gain=0.5)
        for b in range(int(rng.integers(1, 3))):
            s2 = noise_burst(rng, sr, 0.05, 0.0005, 0.007, [HP(400), LP(4500), PEAK(1600, 1.0, 4)], curve=4.5)
            place(out, norm(s2), int((hit + rng.uniform(0.04, 0.09) * (b + 1)) * sr), gain=rng.uniform(0.15, 0.3) / (b + 1))
        for _ in range(int(rng.integers(2, 5))):
            ring = excite(rng, sr, metal_modes(rng, rng.uniform(2400, 4200), 5, rng.uniform(0.04, 0.1)), click=0.1)
            place(out, norm(ring), int((hit + rng.uniform(0.0, 0.12)) * sr), gain=rng.uniform(0.04, 0.1))
        t = hit + rng.uniform(0.22, 0.32)
    return filt(outdoor(out, sr, rng, 0.1, 0.3), [HP(60)], sr)[: len(out)]


def raised(x):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))


@event("driver.whistle", 5, "Le cocher siffle", "Driver whistles", sr=44100, level=-5.0)
def driver_whistle(rng, sr, v):
    """A short two-tone whistle through the lips: an almost pure tone with a scoop at the attack, a glide (or a short
    break) to the second note, a little vibrato and pitch wander, the breath around the tone and some air."""
    f1 = rng.uniform(1300, 2000)
    up = v in (1, 3, 5)
    ratio = rng.uniform(1.25, 1.5)
    if up:
        f2 = f1 * ratio
    else:
        f1, f2 = f1 * ratio, f1
    gap = rng.uniform(0.05, 0.09) if v in (3, 4) else 0.0
    glide = rng.uniform(0.035, 0.07)
    d1 = rng.uniform(0.12, 0.22)
    d2 = rng.uniform(0.14, 0.3) * (1.3 if v == 5 else 1.0)
    lead = 0.03
    a1s, a1e = lead, lead + d1
    a2s = a1e + gap
    a2e = a2s + d2
    n = int((a2e + 0.1) * sr)
    t = np.arange(n) / sr
    f = f1 * (0.94 + 0.06 * raised((t - a1s) / 0.025))
    if gap:
        second = f2 * (0.96 + 0.04 * raised((t - a2s) / 0.02))
        f = np.where(t >= a1e + gap / 2, second, f)
    else:
        x = raised((t - (a1e - glide / 2)) / glide)
        f = f * (1 - x) + f2 * x
    f *= 1.0 - 0.03 * np.clip((t - (a2e - 0.04)) / 0.06, 0, 1)
    f *= 1.0 + np.where(t > a2s + 0.06, 0.004 * np.sin(TWO_PI * rng.uniform(5.0, 6.5) * t), 0.0) \
        + 0.003 * smooth_random(n, sr, rng, 25.0)

    def note(s, e, att=0.02, rel=0.04):
        return np.sin(0.5 * np.pi * np.clip((t - s) / att, 0, 1)) ** 2 * np.sin(0.5 * np.pi * np.clip((e - t) / rel, 0, 1)) ** 2

    if gap:
        a = note(a1s, a1e) + note(a2s, a2e) * rng.uniform(0.85, 1.1)
    else:
        a = note(a1s, a2e) * (1.0 - 0.25 * np.exp(-((t - a1e) / 0.02) ** 2))
    a *= 1.0 + 0.05 * smooth_random(n, sr, rng, 15.0)
    tone = sweep_tone(sr, f, 1.0, harmonics=[1.0, 0.03, 0.01])
    nb = tv_filter(white(n, rng), lambda x, ff: peak_gain(ff[None, :], np.interp(x, t, f)[:, None], 5.0), sr)
    nb /= np.std(nb) + 1e-12
    bb = filt(white(n, rng), [HP(1200), LP(7000)], sr)[:n]
    bb /= np.std(bb) + 1e-12
    puff = note(a1s - 0.03, a1s + 0.015, 0.01, 0.02)
    y = tone * a + 0.1 * nb * a + 0.025 * bb * np.sqrt(a) + 0.05 * bb * puff
    return filt(outdoor(y, sr, rng, 0.12, 0.35), [HP(400)], sr)[: len(y)]


def ho(rng, sr, d, f0a, f0b, voice=1.0, vowel_from=(520, 900, 2500), vowel_to=(340, 720, 2350)):
    """One breathy « ho »: the h is breath through the vowel's formants, then a low, soft, unsteady voice (harmonics
    falling 12 dB per octave, pitch jitter and shimmer, breath noise pulsed by the voice) glides from o to ou with a
    falling pitch, and the breath outlasts the voice. voice=0: a whispered, low exhale on the same vowel."""
    tail = 0.16
    n = int((d + tail) * sr)
    t = np.arange(n) / sr
    h = rng.uniform(0.05, 0.09)
    f0 = f0a + (f0b - f0a) * np.clip(t / d, 0, 1) ** 0.8
    f0 = f0 * (1.0 + 0.012 * smooth_random(n, sr, rng, 30.0) + 0.008 * smooth_random(n, sr, rng, 5.0))
    ph = np.cumsum(f0) / sr
    benv = np.interp(t, [0, h * 0.6, h, d * 0.7, d + tail * 0.8, d + tail], [0, 1.0, 0.55, 0.45, 0.0, 0.0])
    venv = np.interp(t, [0, h - 0.015, h + 0.05, d - 0.12, d - 0.02, d + tail], [0, 0, 1.0, 0.85, 0.0, 0.0])
    venv *= np.clip(1.0 + 0.12 * smooth_random(n, sr, rng, 40.0), 0, None)
    pulse = (0.5 + 0.5 * np.cos(TWO_PI * ph)) ** 3
    asp = filt(pink(n, rng, sr), [HP(150)], sr)[:n]
    asp *= 1.0 - 0.6 * np.minimum(1.0, venv * voice * 2) * (1.0 - pulse)
    asp /= np.std(asp) + 1e-12
    voiced = np.zeros(n)
    for k in range(1, int(1600 / f0a) + 1):
        voiced += k ** -2.0 * np.sin(TWO_PI * k * ph)
    voiced /= np.std(voiced) + 1e-12
    src = 1.4 * voice * venv * voiced + 0.7 * benv * asp
    tracks = [lambda x, k=k: np.interp(x, [0, h, d], [vowel_from[k], vowel_from[k], vowel_to[k]]) for k in range(3)]
    return tv_filter(src, lambda x, ff: formant_gain(x, ff, tracks, widths=(90, 110, 180), gains=(1.0, 0.45, 0.08),
                                                     floor=0.004), sr)


@event("driver.whoa", 5, "Le cocher calme le cheval", "Driver calls whoa", level=-2.0)
def driver_whoa(rng, sr, v):
    """« Hooo » / « ho… hooo »: low (90-120 Hz falling), breathy, short. Variant 4 is a whispered low exhale only."""
    parts = []
    if v in (2, 5):
        d0 = rng.uniform(0.16, 0.24) * (1.25 if v == 5 else 1.0)
        f = rng.uniform(108, 122)
        parts.append((0.0, ho(rng, sr, d0, f, f * 0.93, 0.9)))
        parts.append((d0 + rng.uniform(0.12, 0.2), ho(rng, sr, rng.uniform(0.5, 0.7), f * 0.95, f * 0.76, 0.9)))
    elif v == 4:
        parts.append((0.0, ho(rng, sr, rng.uniform(0.8, 1.0), 100, 90, 0.0, (560, 950, 2500), (380, 760, 2350))))
    else:
        f = rng.uniform(100, 118)
        parts.append((0.0, ho(rng, sr, rng.uniform(0.55, 0.9), f, f * rng.uniform(0.75, 0.82), 1.0 if v == 1 else 0.8)))
    out = np.zeros(int((parts[-1][0] + 0.1) * sr) + len(parts[-1][1]))
    for t0, y in parts:
        place(out, y, int(t0 * sr))
    return filt(outdoor(out, sr, rng, 0.1, 0.3), [LP4(2400), HP(70)], sr)[: len(out)]


# ====================================================================================================== CARAVAN 1.44.0
# The owner's whistle that calls his caravan, the rain drumming on its canvas heard from inside, the driver's tunes.

def whistle_notes(rng, sr, notes, breath=0.1):
    """A clear whistle through the lips (or two fingers): `notes` = [(start s, duration s, f_start Hz, f_end Hz)], each
    note a near-pure tone gliding from f_start to f_end (an S-curve), a scoop up at its attack and a little drop at its
    release, a light vibrato on the long notes, the breath around the tone and a puff of air at each onset."""
    end = max(s + d for s, d, _, _ in notes)
    n = int((end + 0.12) * sr)
    t = np.arange(n) / sr
    f = np.full(n, notes[0][2])
    a = np.zeros(n)
    for s, d, fa, fb in notes:
        x = np.clip((t - s) / d, 0, 1)
        glide = fa + (fb - fa) * raised(x)
        inside = (t >= s - 0.01) & (t <= s + d + 0.03)
        scoop = 1.0 - 0.07 * (1.0 - raised((t - s) / 0.03))
        drop = 1.0 - 0.05 * raised((t - (s + d - 0.03)) / 0.05)
        f = np.where(inside, glide * scoop * drop, f)
        att = np.sin(0.5 * np.pi * np.clip((t - s) / 0.018, 0, 1)) ** 2
        rel = np.sin(0.5 * np.pi * np.clip((s + d - t) / 0.045, 0, 1)) ** 2
        a = np.maximum(a, att * rel)
    long_note = np.zeros(n)
    for s, d, _, _ in notes:
        if d > 0.22:
            long_note = np.maximum(long_note, np.clip((t - s - 0.12) / 0.08, 0, 1) * (t < s + d))
    f *= 1.0 + 0.006 * long_note * np.sin(TWO_PI * rng.uniform(5.2, 6.4) * t) + 0.003 * smooth_random(n, sr, rng, 20.0)
    a *= 1.0 + 0.04 * smooth_random(n, sr, rng, 14.0)
    tone = sweep_tone(sr, f, 1.0, harmonics=[1.0, 0.04, 0.012])
    nb = tv_filter(white(n, rng), lambda x, ff: peak_gain(ff[None, :], np.interp(x, t, f)[:, None], 6.0), sr)
    nb /= np.std(nb) + 1e-12
    air = filt(white(n, rng), [HP(1500), LP(8000)], sr)[:n]
    air /= np.std(air) + 1e-12
    puff = np.zeros(n)
    for s, _, _, _ in notes:
        puff = np.maximum(puff, np.exp(-((t - s + 0.008) / 0.012) ** 2))
    y = tone * a + breath * nb * a + 0.02 * air * np.sqrt(a) + 0.06 * air * puff
    return filt(outdoor(y, sr, rng, 0.16, 0.45), [HP(500)], sr)[: len(y)]


@event("caravan.whistle_call", 5, "Un joueur siffle sa caravane", "Player whistles for their caravan", sr=44100, level=-1.0,
       att=48)
def caravan_whistle_call(rng, sr, v):
    """The call: louder, longer and higher than the driver's whistle. 1-2: a rising « fuuuit » then a falling « fuiiou »;
    3: two short rising notes and a long falling one; 4: one long rise and fall; 5: rise, fall, rise (a herder's call)."""
    lo = rng.uniform(1350, 1650)
    hi = lo * rng.uniform(1.55, 1.8)
    gap = rng.uniform(0.06, 0.1)
    if v in (1, 2):
        d1, d2 = rng.uniform(0.2, 0.28), rng.uniform(0.34, 0.46)
        notes = [(0.03, d1, lo, hi), (0.03 + d1 + gap, d2, hi * 1.02, lo * rng.uniform(1.0, 1.1))]
    elif v == 3:
        d = rng.uniform(0.09, 0.12)
        notes = [(0.03, d, lo, hi * 0.92), (0.03 + d + gap * 0.7, d, lo, hi * 0.95),
                 (0.03 + 2 * d + gap * 1.6, rng.uniform(0.38, 0.48), hi, lo * 1.05)]
    elif v == 4:
        d = rng.uniform(0.55, 0.7)
        notes = [(0.03, d * 0.45, lo, hi), (0.03 + d * 0.45, d * 0.55, hi, lo * 1.1)]
    else:
        d = rng.uniform(0.18, 0.24)
        notes = [(0.03, d, lo, hi), (0.03 + d + gap * 0.5, d * 1.2, hi, lo), (0.03 + 2.2 * d + gap, d * 1.4, lo, hi * 1.04)]
    return whistle_notes(rng, sr, notes)


@event("caravan.rain_canvas_loop", 3, "La pluie tambourine sur la bâche", "Rain drums on the canvas", loop=True, level=-2.0)
def caravan_rain_canvas_loop(rng, sr, v):
    """Rain on a taut canvas roof, heard from under it: a dense patter of small drops (each one a soft tap of the cloth,
    a short hollow resonance), heavier drops that thud lower now and then, rivulets trickling at the edges, a soft hiss
    of the rain all around, slowly swelling with the gusts. Periodic over its length (seamless loop)."""
    n = loop_len(rng.uniform(5.5, 7.0), sr)
    dur = n / sr
    gust = 1.0 + 0.35 * periodic_lfo(n, sr, rng, fmax=0.6)
    # small drops: an impulse train shaped by the gusts, through the cloth's short resonances
    small = np.zeros(n)
    for tt in poisson_times(rng.uniform(240, 330), dur, rng):
        i = int(tt * sr) % n
        small[i] += min(3.0, 0.25 + rng.pareto(3.0)) * gust[i] * (1.0 if rng.random() < 0.5 else -1.0)
    cloth = modal_ir(logu(rng, 380, 1500, 9), rng.uniform(0.012, 0.03, 9), rng.uniform(0.3, 1.0, 9), 0.06, sr, rng)
    tick = modal_ir(logu(rng, 2200, 5200, 6), rng.uniform(0.003, 0.008, 6), rng.uniform(0.2, 0.6, 6), 0.02, sr, rng)
    patter = cconv(small, cloth / (np.max(np.abs(cloth)) + 1e-9)) + 0.35 * cconv(small, tick / (np.max(np.abs(tick)) + 1e-9))
    # heavier drops: a lower, rounder thud of the whole sheet
    big = np.zeros(n)
    for tt in poisson_times(rng.uniform(10, 18), dur, rng):
        i = int(tt * sr) % n
        big[i] += rng.uniform(0.5, 1.0) * gust[i]
    sheet = modal_ir(logu(rng, 130, 360, 5), rng.uniform(0.04, 0.09, 5), rng.uniform(0.4, 1.0, 5), 0.2, sr, rng)
    thuds = cconv(big, sheet / (np.max(np.abs(sheet)) + 1e-9))
    # rivulets at the edges: little bubbly trickles
    trick = np.zeros(n)
    bubbles(trick, sr, rng, poisson_times(rng.uniform(6, 12), dur, rng), 700, 2400, amp=1.0, circular=True)
    # the rain all around, outside the canvas: a soft periodic hiss
    hiss = filt(colored_noise(n, rng, -1.5, sr), [HP(900), LP(6500)], sr, circular=True) * gust
    out = norm(patter) + 0.45 * norm(thuds) + 0.12 * norm(trick) + 0.18 * norm(hiss)
    return filt(out, [HP(90), LP(7000)], sr, circular=True)


@event("caravan.brake_loop", 3, "Le frein grince sur les jantes", "Brake shoes squeal on the rims", loop=True, level=-3.0)
def caravan_brake_loop(rng, sr, v):
    """1.46.0, the brake held on a descent: the wooden shoes pressed on the iron tyres of the rear wheels. A grinding
    friction (band-passed noise, its grain swelling with each turn of the rim), the squeal of the stick-slip coming and
    going (a thin wavering tone near 1.5-2.1 kHz through the rim's resonances, its harmonics), and the wood of the shoe
    groaning low under it. Periodic over its length (seamless loop)."""
    n = loop_len(rng.uniform(3.5, 4.5), sr)
    L = n / sr
    t = np.arange(n) / n
    # the grind: friction noise roughened by the turning rim
    k = max(1, int(round(rng.uniform(1.3, 1.7) * L)))
    turn = 0.75 + 0.25 * np.cos(TWO_PI * (k * t + rng.uniform(0, 1)))
    grind = filt(pink(n, rng, sr), [HP(500), LP(3800), PEAK(1400, 1.2, 5.0)], sr, circular=True)
    grind *= turn * (0.85 + 0.15 * periodic_lfo(n, sr, rng, fmax=6.0))
    # the squeal: stick-slip at a wavering rate, swelling and dying away, through the rim's thin modes
    f0 = rng.uniform(1500, 2100)
    wob = 1.0 + 0.012 * periodic_lfo(n, sr, rng, fmax=3.0) + 0.004 * np.sin(TWO_PI * max(1, int(round(5.5 * L))) * t)
    env = np.clip(0.5 + 0.9 * periodic_lfo(n, sr, rng, fmax=1.2, slope=0.7), 0, 1) ** 1.5
    exc = stick_slip(n, sr, rng, f0 * wob, env, jitter=0.02, amp_jitter=0.15)
    freqs = np.concatenate([f0 * np.array([1.0, 2.01, 3.03]), logu(rng, 2600, 5200, 3)])
    rim = modal_ir(freqs, np.array([0.03, 0.02, 0.012, 0.01, 0.008, 0.006]), np.array([1.0, 0.45, 0.2, 0.15, 0.1, 0.08]), 0.08, sr, rng)
    squeal = cconv(exc, rim / (np.max(np.abs(rim)) + 1e-9))
    # the shoe's wood: a low groan
    rate = rng.uniform(95, 140) * (1 + 0.03 * periodic_lfo(n, sr, rng, fmax=1.5))
    groan_exc = stick_slip(n, sr, rng, rate, 0.6 + 0.4 * turn, jitter=0.08, amp_jitter=0.3)
    wood = modal_ir(logu(rng, 180, 900, 6), rng.uniform(0.02, 0.05, 6), rng.uniform(0.4, 1.0, 6), 0.1, sr, rng)
    groan = cconv(groan_exc, wood / (np.max(np.abs(wood)) + 1e-9))
    out = norm(grind) + 0.55 * norm(squeal) + 0.35 * norm(groan)
    return filt(out, [HP(120), LP(7500)], sr, circular=True)


@event("caravan.grelots", 4, "Les grelots du cheval tintent", "The horse's bells jingle", sr=44100, level=-6.0)
def caravan_grelots(rng, sr, v):
    """1.47.0 (team C), the bells of the horse's collar shaken by a step: two to four little round bells (crotal bells:
    a pellet rattling in a split sphere), each a short bright ring (inharmonic metal modes near 3-6 kHz, quick decay) with
    the pellet's tick, close together; discreet (it plays at every stride)."""
    dur = rng.uniform(0.12, 0.25)
    out = np.zeros(int((dur + 0.35) * sr))
    pool = logu(rng, 3000, 5800, 4)
    for tt in np.sort(dur * rng.beta(1.3, 2.2, int(rng.integers(2, 5)))):
        f0 = pool[rng.integers(0, 4)]
        ring = excite(rng, sr, metal_modes(rng, f0, 5, rng.uniform(0.05, 0.12), ratios=[1.0, 1.52, 2.31, 2.9, 3.7]),
                      click=0.35, click_band=(5000, 14000))
        place(out, norm(ring), int(tt * sr), gain=rng.uniform(0.4, 1.0))
    return filt(out, [HP(1800), LP(12000)], sr)


# The driver's tunes on the way (1.44.0, brief C): six short airs whistled through the lips, original melodies composed for
# the mod in the old modes (dorian, mixolydian, aeolian, a major pentatonic, a waltz in the major), each 5-9 s. A note is
# (semitones above the tune's root or None for a rest, length in beats, articulation): "t" tongued (the air stops a moment
# and the note starts again with a little scoop), "s" slurred (the pitch glides from the note before, the air goes on),
# "g" a grace note (a quick flick of 60 ms slurred into the next).
DRIVER_TUNES = [
    # 1. a jig in D dorian (6/8, the eighth for a beat)
    dict(root=1150, beat=0.2, notes=[
        (0, 1, "t"), (0, 1, "t"), (2, 1, "s"), (3, 1, "t"), (2, 1, "s"), (0, 1, "s"), (7, 1, "t"), (5, 1, "s"), (3, 1, "s"), (2, 3, "t"),
        (0, 1, "t"), (0, 1, "t"), (2, 1, "s"), (3, 1, "t"), (5, 1, "s"), (7, 1, "s"), (9, 1, "t"), (7, 1, "s"), (5, 1, "s"), (7, 2, "t"),
        (None, 1, ""), (10, 1, "t"), (9, 1, "s"), (7, 1, "s"), (5, 1, "t"), (3, 1, "s"), (2, 1, "s"), (3, 1, "t"), (2, 1, "s"),
        (-2, 1, "s"), (0, 3, "t")]),
    # 2. a march in the mixolydian (4/4)
    dict(root=1050, beat=0.28, notes=[
        (7, 1, "t"), (7, 0.5, "t"), (4, 0.5, "s"), (5, 1, "t"), (7, 1, "t"), (9, 1.5, "t"), (7, 0.5, "s"), (5, 1, "t"), (4, 1, "t"),
        (2, 1, "t"), (4, 0.5, "s"), (5, 0.5, "s"), (4, 1, "t"), (2, 1, "t"), (0, 2, "t"), (None, 1, ""), (-2, 1, "t"),
        (0, 1, "t"), (2, 0.5, "s"), (4, 0.5, "s"), (5, 1, "t"), (7, 1, "t"), (10, 1.5, "t"), (9, 0.5, "s"), (7, 1, "t"), (5, 1, "t"),
        (4, 1, "t"), (2, 0.5, "t"), (4, 0.5, "s"), (-2, 1, "t"), (2, 1, "t"), (0, 3, "t")]),
    # 3. a slow air in the aeolian, long notes with their vibrato, a grace note
    dict(root=1250, beat=0.52, notes=[
        (0, 1.5, "t"), (3, 0.5, "s"), (5, 1, "t"), (8, 0, "g"), (7, 2, "s"), (8, 1, "t"), (7, 0.5, "s"), (5, 0.5, "s"), (3, 1, "t"),
        (2, 1, "s"), (3, 0.5, "t"), (2, 0.5, "s"), (0, 1, "s"), (-2, 1, "t"), (0, 2.5, "t")]),
    # 4. a carefree tune on the major pentatonic
    dict(root=1100, beat=0.42, notes=[
        (0, 0.5, "t"), (2, 0.5, "s"), (4, 1, "t"), (7, 0.5, "t"), (4, 0.5, "s"), (9, 1, "t"), (7, 0.5, "t"), (4, 0.5, "s"), (2, 1, "t"),
        (0, 0.5, "t"), (2, 0.5, "s"), (4, 0.5, "t"), (2, 0.5, "s"), (0, 1.5, "t"), (None, 0.5, ""), (7, 0.5, "t"), (9, 0.5, "s"),
        (12, 1, "t"), (9, 0.5, "t"), (7, 0.5, "s"), (4, 1, "t"), (2, 0.5, "t"), (4, 0.5, "s"), (0, 2, "t")]),
    # 5. a waltz in the major (3/4), a grace note before the top
    dict(root=1000, beat=0.3, notes=[
        (7, 1, "t"), (4, 1, "t"), (5, 1, "t"), (7, 2, "t"), (14, 0, "g"), (12, 1, "s"), (11, 1, "t"), (9, 1, "s"), (7, 1, "s"),
        (9, 3, "t"), (5, 1, "t"), (4, 1, "t"), (2, 1, "t"), (4, 2, "t"), (7, 1, "t"), (5, 1, "t"), (2, 1, "t"), (-1, 1, "t"),
        (0, 3, "t")]),
    # 6. a little dance in the dorian, repeated notes and ornaments
    dict(root=1200, beat=0.34, notes=[
        (0, 0.5, "t"), (0, 0.25, "t"), (2, 0.25, "s"), (3, 0.5, "t"), (5, 0.5, "t"), (7, 1, "t"), (5, 0.5, "s"), (3, 0.5, "s"),
        (2, 0.5, "t"), (3, 0.25, "s"), (2, 0.25, "s"), (0, 0.5, "t"), (-2, 0.5, "t"), (0, 1.5, "t"), (None, 0.5, ""),
        (7, 0.5, "t"), (7, 0.25, "t"), (9, 0.25, "s"), (10, 0.5, "t"), (9, 0.5, "s"), (7, 0.5, "t"), (5, 0.5, "s"), (3, 0.5, "t"),
        (5, 0.5, "s"), (3, 0, "g"), (2, 1, "s"), (-2, 0.5, "t"), (2, 0.5, "s"), (0, 2, "t")]),
]


def whistle_melody(rng, sr, notes, beat, root, breath=0.14):
    """A tune whistled through the lips: one continuous tone following the melody (a quick glide between slurred notes,
    the air stopping a moment and a scoop up at each tongued note), the timing a little loose and the last note of each
    phrase held, a light vibrato coming in on the long notes, the pitch wandering a little, the higher notes a little
    louder and breathier, the breath around the tone and a soft intake of air in the rests."""
    # the notes' times, loosened
    evs = []
    t = 0.05
    for i, (semi, beats, art) in enumerate(notes):
        if art == "g":
            d = 0.06
        else:
            d = beats * beat * (1.0 + 0.035 * rng.standard_normal())
            nxt = notes[i + 1] if i + 1 < len(notes) else None
            if semi is not None and beats >= 1.5 and (nxt is None or nxt[0] is None or nxt[1] >= 1):
                d *= 1.06  # a phrase's end, held a little
        evs.append((t, d, semi, art))
        t += d
    end = t + 0.25
    n = int(end * sr)
    tt = np.arange(n) / sr
    f = np.zeros(n)
    a = np.zeros(n)
    vib_w = np.zeros(n)
    puff = np.zeros(n)
    inhale = np.zeros(n)
    prev_f = None
    for k, (s, d, semi, art) in enumerate(evs):
        i0, i1 = int(s * sr), min(n, int((s + d) * sr))
        if semi is None:
            if d >= 0.2:
                # a soft breath in through the lips during the rest
                x = np.clip((tt[i0:i1] - s) / d, 0, 1)
                inhale[i0:i1] = np.sin(np.pi * x) ** 2
            continue
        fn = root * 2 ** (semi / 12.0)
        seg = tt[i0:i1] - s
        tongued = art in ("t", "g") or prev_f is None
        if prev_f is None:
            prev_f = fn
        if tongued:
            # a scoop up from a little flat at the attack
            ff = fn * 2 ** (-0.6 / 12.0 * (1.0 - raised(seg / 0.045)))
        else:
            ff = prev_f + (fn - prev_f) * raised(seg / 0.035)
        f[i0:i1] = ff
        loud = 0.8 + 0.25 * np.clip((semi + 2) / 14.0, 0, 1)
        if tongued:
            att = np.sin(0.5 * np.pi * np.clip(seg / 0.02, 0, 1)) ** 2
            puff[i0:i1] = np.maximum(puff[i0:i1], np.exp(-((seg - 0.006) / 0.01) ** 2))
        else:
            att = np.ones_like(seg)
        nxt = evs[k + 1] if k + 1 < len(evs) else None
        stops = nxt is None or nxt[2] is None or nxt[3] in ("t", "g")
        rel = np.sin(0.5 * np.pi * np.clip((d - seg) / (0.035 if stops else 0.001), 0, 1)) ** 2 if stops else np.ones_like(seg)
        # a long note swells a little then eases
        swell = 1.0 + (0.08 * np.sin(np.pi * np.clip(seg / d, 0, 1)) if d > 0.4 else 0.0)
        a[i0:i1] = np.maximum(a[i0:i1], att * rel * loud * swell)
        if d > 0.32:
            vib_w[i0:i1] = np.clip((seg - 0.16) / 0.12, 0, 1)
        prev_f = fn
    # rests: hold the last pitch (silent) so the oscillator never jumps
    last = root
    for i in range(n):
        if f[i] <= 0:
            f[i] = last
        else:
            last = f[i]
    vr = rng.uniform(5.0, 6.0)
    f *= 1.0 + rng.uniform(0.004, 0.006) * vib_w * np.sin(TWO_PI * vr * tt) + 0.0025 * smooth_random(n, sr, rng, 6.0)
    # the phrase: a gentle rise and fall of the whole tune, a little unsteady
    a *= (0.92 + 0.08 * np.sin(np.pi * np.clip(tt / end, 0, 1))) * (1.0 + 0.05 * smooth_random(n, sr, rng, 9.0))
    tone = sweep_tone(sr, f, 1.0, harmonics=[1.0, 0.035, 0.01])
    nb = tv_filter(white(n, rng), lambda x, fq: peak_gain(fq[None, :], np.interp(x, tt, f)[:, None], 5.0), sr)[:n]
    nb /= np.std(nb) + 1e-12
    air = filt(white(n, rng), [HP(1500), LP(8000)], sr)[:n]
    air /= np.std(air) + 1e-12
    breathy = breath * (1.0 + 0.6 * np.clip((f - root) / root, 0, 1))
    y = tone * a + breathy * nb * a + 0.02 * air * np.sqrt(a) + 0.05 * air * puff
    soft = filt(white(n, rng), [HP(500), LP(3200)], sr)[:n]
    soft /= np.std(soft) + 1e-12
    y += 0.018 * soft * inhale
    return filt(outdoor(y, sr, rng, 0.12, 0.35), [HP(450)], sr)[: len(y)]


# each tune whistled three ways (the variants): as written, a little slower and higher, a little quicker and lower; the
# clients all pick the same one (the caravan's code seeds the choice with the line's start)
TUNE_WAYS = {1: (1.0, 1.0), 2: (0.96, 1.05), 3: (1.04, 0.94)}


def driver_tune(rng, sr, k, v):
    tune = DRIVER_TUNES[k]
    pace, pitch = TUNE_WAYS[v]
    return whistle_melody(rng, sr, tune["notes"], tune["beat"] / pace, tune["root"] * pitch * rng.uniform(0.98, 1.02))


def _driver_tune_event(k):
    @event("driver.tune_%d" % (k + 1), 3, "Le cocher sifflote un air", "Driver whistles a tune", sr=44100, level=-5.0, att=24)
    def gen(rng, sr, v):
        return driver_tune(rng, sr, k, v)
    return gen


for _k in range(len(DRIVER_TUNES)):
    _driver_tune_event(_k)


# ====================================================================================================== LANTERN

@event("lantern.clink", 6, "Les vitres de la lanterne tintent", "Lantern glass clinks", sr=44100, level=-3.0)
def lantern_clink(rng, sr, v):
    """A swinging lantern knocks: the iron bail against its hook, the thin tin housing answering dull and short, the loose
    glass panes rattling in the frame a few milliseconds later; one to three knocks, softer each time."""
    out = np.zeros(int(0.9 * sr))
    bail = rng.uniform(900, 1900)
    pane = rng.uniform(2800, 5200)
    t = rng.uniform(0.0, 0.02)
    for i in range(int(rng.integers(1, 4))):
        g = rng.uniform(0.6, 1.0) * 0.7 ** i
        place(out, norm(excite(rng, sr, metal_modes(rng, bail * rng.uniform(0.98, 1.02), 6, rng.uniform(0.1, 0.25)), click=0.25,
                               click_band=(3000, 12000))), int(t * sr), gain=g)
        place(out, norm(excite(rng, sr, metal_modes(rng, rng.uniform(450, 900), 5, rng.uniform(0.03, 0.06), spread=0.08))),
              int(t * sr), gain=0.35 * g)
        for _ in range(int(rng.integers(2, 5))):
            place(out, norm(excite(rng, sr, glass_modes(rng, pane * rng.uniform(0.9, 1.1), rng.uniform(0.04, 0.12)), click=0.3,
                                   click_band=(5000, 16000))), int((t + rng.uniform(0.003, 0.035)) * sr), gain=rng.uniform(0.15, 0.4) * g)
        t += rng.uniform(0.09, 0.22)
    return filt(out, [HP(300)], sr)[: len(out)]


@event("lantern.chain", 5, "La chaîne de la lanterne cliquette", "Lantern chain rattles", sr=44100, level=-4.0)
def lantern_chain(rng, sr, v):
    """The small chain of a hanging lantern: a few fine links (higher and shorter than a ship's chain), in one or two
    clusters (the swing out and back)."""
    out = np.zeros(int(0.9 * sr))
    pool = logu(rng, 2400, 5200, 3)
    t = 0.0
    for s in range(int(rng.integers(1, 3))):
        span = rng.uniform(0.08, 0.2)
        for tt in np.sort(span * rng.beta(1.2, 2.0, int(rng.integers(4, 11)))):
            place(out, link(rng, sr, pool[rng.integers(0, 3)] * rng.uniform(0.97, 1.03), rng.uniform(0.025, 0.07)),
                  int((t + tt) * sr), gain=rng.uniform(0.3, 1.0) * 0.75 ** s)
        t += span + rng.uniform(0.12, 0.25)
    return filt(out, [HP(900)], sr)[: len(out)]


@event("lantern.flame", 3, "La flamme de la lanterne frémit", "Lantern flame flutters", loop=True, level=-6.0)
def lantern_flame(rng, sr, v):
    """The flame inside the lantern (very quiet): a soft low roar flickering irregularly (4-14 Hz, periodic on the loop),
    a breath of hiss, a gentle puff now and then and a rare tiny crackle of the wick."""
    n = loop_len(6.0, sr)
    L = n / sr
    am = np.clip(0.55 + 0.3 * periodic_lfo(n, sr, rng, fmax=14.0, fmin=4.0, slope=0.6) + 0.15 * periodic_lfo(n, sr, rng, fmax=0.8),
                 0.15, None)
    out = filt(pink(n, rng, sr), [LP(rng.uniform(450, 700)), HP(70), PEAK(rng.uniform(160, 260), 1.0, 4)], sr, circular=True) * am
    hiss = filt(white(n, rng), [HP(1800), LP(5000)], sr, circular=True) * am ** 2
    out += loudness_match(hiss, out, 0.12)
    ref = np.max(np.abs(out))
    for tt in poisson_times(0.6, L, rng, min_gap=0.8):
        place(out, norm(noise_burst(rng, sr, 0.25, 0.02, 0.08, [LP(400)], kind="pink")), int(tt * sr), circular=True,
              gain=0.5 * ref)
    for tt in poisson_times(0.4, L, rng, min_gap=1.0):
        m = int(0.002 * sr)
        c = filt(white(m, rng), [HP(2500)], sr)[:m] * np.hanning(m)
        place(out, norm(c), int(tt * sr), circular=True, gain=rng.uniform(0.15, 0.35) * ref)
    return out


# ====================================================================================================== MAGIC

@event("magic.hum_loop", 3, "Bourdonnement arcanique", "Arcane hum", loop=True, level=-3.0)
def magic_hum_loop(rng, sr, v):
    n = loop_len(8.0, sr)
    L = n / sr
    t = np.arange(n) / sr
    f0 = harmonic(rng.uniform(95, 140), n, sr)
    y = np.zeros(n)
    for r, a in zip([1.0, 1.5, 2.0, 3.0, 4.0], [1.0, 0.5, 0.35, 0.18, 0.1]):
        f = harmonic(f0 * r, n, sr)
        d = int(rng.integers(1, 3)) / L
        y += a * (np.sin(TWO_PI * f * t + rng.uniform(0, TWO_PI)) + 0.7 * np.sin(TWO_PI * (f + d) * t + rng.uniform(0, TWO_PI)))
    y *= 0.8 + 0.2 * periodic_lfo(n, sr, rng, fmax=0.4)
    sh = filt(white(n, rng), [BP(rng.uniform(4000, 6000), 2.0)], sr, circular=True) * (0.5 + 0.5 * periodic_lfo(n, sr, rng, fmax=2.0))
    return y + loudness_match(sh, y, 0.08)


PENTA = [1.0, 9 / 8, 5 / 4, 3 / 2, 5 / 3, 2.0]


@event("magic.chime", 6, "Tintement cristallin", "Crystals chime", sr=44100, level=-3.0)
def magic_chime(rng, sr, v):
    out = np.zeros(int(2.2 * sr))
    base = rng.uniform(1200, 2000)
    t = 0.0
    for i in range(int(rng.integers(1, 5))):
        f0 = base * PENTA[rng.integers(0, len(PENTA))]
        place(out, norm(excite(rng, sr, glass_modes(rng, f0, rng.uniform(0.8, 1.5)), click=0.1, click_band=(5000, 16000))),
              int(t * sr), gain=rng.uniform(0.5, 1.0))
        t += rng.uniform(0.06, 0.18)
    return add_reverb(out, reverb_ir(1.2, sr, rng, bright=0.8), 0.25)


@event("magic.energy", 5, "Crépitement d'énergie", "Energy crackles", sr=44100, level=-3.0)
def magic_energy(rng, sr, v):
    dur = rng.uniform(0.6, 1.2)
    n = int(dur * sr)
    out = np.zeros(n + int(0.3 * sr))
    env = swell(1000, rng.uniform(0.3, 0.6))
    cr = np.zeros(n)
    for tt in poisson_times(40.0, dur, rng):
        m = int(rng.uniform(0.0005, 0.002) * sr)
        place(cr, white(m, rng) * env[min(999, int(tt / dur * 999))] * rng.uniform(0.3, 1.0), int(tt * sr))
    place(out, norm(filt(cr, [HP(2000)], sr)[:n]) * 0.6)
    up = rng.random() < 0.5
    f_a, f_b = (800, 4000) if up else (4000, 900)

    def gain(times, freqs):
        x = np.clip(times / dur, 0, 1)[:, None]
        return peak_gain(freqs[None, :], f_a * (f_b / f_a) ** x, 2.0)

    sw = tv_filter(white(n, rng), gain, sr) * swell(n, 0.5)
    place(out, norm(sw) * 0.5)
    t = np.arange(n) / sr
    for k in range(int(rng.integers(2, 4))):
        fc = rng.uniform(2000, 4000)
        place(out, 0.12 * np.sin(TWO_PI * np.cumsum(fc * (1 + 0.01 * np.sin(TWO_PI * rng.uniform(8, 15) * t))) / sr) * swell(n, 0.5, 2))
    return out


@event("magic.pulse", 4, "Pulsation magique", "Magic pulses", level=-2.0)
def magic_pulse(rng, sr, v):
    dur = rng.uniform(1.0, 1.6)
    n = int(dur * sr)
    t = np.arange(n) / sr
    f = rng.uniform(100, 120) * np.exp(-t / 0.5) + rng.uniform(50, 65) * (1 - np.exp(-t / 0.5))
    y = np.sin(TWO_PI * np.cumsum(f) / sr) * ad_env(n, sr, 0.04, 0.8, 3.0)
    mid = filt(white(n, rng), [BP(rng.uniform(350, 500), 4)], sr)[:n] * swell(n, 0.3)
    y += loudness_match(mid, y, 0.35)
    return add_reverb(y, reverb_ir(1.5, sr, rng, bright=0.5), 0.4)


# ====================================================================================================== CREATURE

@event("creature.breath", 4, "Souffle grave de la créature", "Creature breathes deeply", level=-2.0, att=48)
def creature_breath(rng, sr, v):
    dur = rng.uniform(2.2, 3.6)
    n = int(dur * sr)
    F1, F2 = rng.uniform(180, 280), rng.uniform(450, 700)
    tracks = [lambda tt: F1 * (1 - 0.15 * tt / dur), lambda tt: F2 * (1 - 0.25 * tt / dur), lambda tt: 1100 + 0 * tt]
    y = tv_filter(pink(n, rng, sr), lambda tt, ff: formant_gain(tt, ff, tracks, widths=(90, 150, 250)), sr)
    y *= swell(n, rng.uniform(0.3, 0.45), 1.2)
    t = np.arange(n) / sr
    y *= 1.0 - 0.25 * np.clip((t / dur - 0.6) / 0.4, 0, 1) * (0.5 + 0.5 * np.sin(TWO_PI * rng.uniform(12, 18) * t))
    sub = filt(brown(n, rng, sr), [LP(80)], sr)[:n] * swell(n, 0.4, 1.5)
    y += loudness_match(sub, y, 0.6)
    y = add_reverb(y, reverb_ir(1.5, sr, rng, bright=0.3), 0.35)
    return filt(y, [LP(1500)], sr)[: len(y)]


@event("creature.groan", 4, "Plainte lointaine de la créature", "Creature groans far away", level=-3.0, att=64)
def creature_groan(rng, sr, v):
    dur = rng.uniform(2.5, 4.0)
    n = int(dur * sr)
    t = np.arange(n) / sr
    fa, fb, fc = rng.uniform(65, 80), rng.uniform(100, 130), rng.uniform(75, 95)
    f = np.where(t < dur * 0.4, fa + (fb - fa) * np.sin(0.5 * np.pi * t / (dur * 0.4)),
                 fb + (fc - fb) * np.sin(0.5 * np.pi * np.clip((t - dur * 0.4) / (dur * 0.6), 0, 1)))
    f *= 1 + 0.01 * np.sin(TWO_PI * 0.3 * t)
    src = sweep_tone(sr, f, 1.0, [1 / h ** 1.3 for h in range(1, 11)])
    src += 0.1 * pink(n, rng, sr) * np.std(src)
    tracks = [lambda tt: 350 + 60 * np.sin(np.pi * tt / dur), lambda tt: 900 - 150 * tt / dur, lambda tt: 2000 + 0 * tt]
    y = tv_filter(src, lambda tt, ff: formant_gain(tt, ff, tracks, widths=(120, 180, 300), floor=0.05), sr)
    y *= swell(n, 0.45, 1.3)
    y = add_reverb(y, reverb_ir(2.5, sr, rng, bright=0.3), 0.6, 0.6)
    return filt(y, [LP(2000)], sr)[: len(y)]


# ====================================================================================================== METAL (nautilus)

@event("metal.pressure_groan", 4, "La coque gémit sous la pression", "Hull groans under pressure", level=-1.0, att=24)
def metal_pressure_groan(rng, sr, v):
    dur = rng.uniform(1.6, 3.0)
    r0 = rng.uniform(8, 30)
    f, t60, a = metal_modes(rng, rng.uniform(60, 110), 9, 1.0, spread=0.08, t60_tilt=0.4)
    y = creak(rng, sr, dur, r0, r0 * rng.uniform(0.6, 1.8), (f, t60, a), shape=rng.choice(["bump", "rise_fall"]),
              jitter=0.2, width=3, noise_amt=0.0, body_dur=1.2)
    out = np.zeros(len(y) + int(0.8 * sr))
    place(out, norm(y))
    pg = excite(rng, sr, metal_modes(rng, rng.uniform(1500, 3000), 5, 0.6), click=0.2)
    place(out, norm(pg) * 0.35, int(rng.uniform(0.2, 0.8) * dur * sr))
    out = add_reverb(out, reverb_ir(1.4, sr, rng, bright=0.3), 0.35)
    return filt(out, [LP(3000)], sr)[: len(out)]


@event("metal.creak", 4, "Le métal travaille", "Metal ticks")
def metal_creak(rng, sr, v):
    out = np.zeros(int(1.0 * sr))
    t = 0.0
    for i in range(int(rng.integers(1, 4))):
        place(out, norm(excite(rng, sr, metal_modes(rng, rng.uniform(500, 1500), 6, rng.uniform(0.1, 0.35)), click=0.2)),
              int(t * sr), gain=rng.uniform(0.5, 1.0))
        t += rng.uniform(0.08, 0.25)
    if rng.random() < 0.6:
        c = creak(rng, sr, 0.12, rng.uniform(100, 200), rng.uniform(120, 220), metal_modes(rng, rng.uniform(400, 800), 6, 0.15),
                  shape="bump", noise_amt=0.0, jitter=0.1)
        place(out, norm(c) * 0.5, int(rng.uniform(0, 0.3) * sr))
    place(out, norm(knock(rng, sr, 90, 300, 4, 0.04, 0.08)) * 0.4)
    return filt(out, [LP(5000)], sr)[: len(out)]


# ====================================================================================================== STONE / BONE

@event("stone.grind", 4, "La pierre racle", "Stone grinds")
def stone_grind(rng, sr, v):
    dur = rng.uniform(0.8, 1.5)
    n = int(dur * sr)
    env = swell(n, rng.uniform(0.3, 0.6), 1.0)
    rate = rng.uniform(25, 60) * (1 + 0.4 * smooth_random(n, sr, rng, 8))
    exc = stick_slip(n, sr, rng, rate, env, jitter=0.35, amp_jitter=0.6, width=2)
    y = fftconv(exc, modal_ir(*body_modes(rng, 300, 2500, 12, 0.01, 0.03), 0.05, sr, rng))[:n]
    gr = np.zeros(n)
    for tt in poisson_times(200.0, dur, rng):
        m = int(0.0015 * sr)
        place(gr, white(m, rng) * rng.uniform(0.1, 1.0) * env[min(n - 1, int(tt * sr))], int(tt * sr))
    gr = filt(gr, [HP(1000)], sr)[:n]
    rum = filt(brown(n, rng, sr), [LP(150)], sr)[:n] * env
    return norm(y) + 0.4 * norm(gr) + 0.4 * norm(rum)


@event("stone.knock", 4, "Des pierres s'entrechoquent", "Stones knock")
def stone_knock(rng, sr, v):
    out = np.zeros(int(0.9 * sr))
    t = 0.0
    for i in range(int(rng.integers(1, 4))):
        place(out, norm(knock(rng, sr, 250, 2500, 10, 0.015, 0.05, click=0.5)), int(t * sr), gain=rng.uniform(0.5, 1.0))
        t += rng.uniform(0.06, 0.2)
    gv = np.zeros(len(out))
    for tt in poisson_times(60.0, 0.5, rng):
        place(gv, knock(rng, sr, 1500, 5000, 3, 0.004, 0.012, click=0.4), int((tt + 0.03) * sr), gain=rng.uniform(0.1, 0.5) * math.exp(-tt / 0.2))
    return out + 0.4 * norm(gv)


@event("bone.rattle", 4, "Des ossements cliquettent", "Bones rattle", sr=44100)
def bone_rattle(rng, sr, v):
    dur = rng.uniform(0.4, 0.9)
    out = np.zeros(int((dur + 0.2) * sr))
    for tt in np.sort(dur * rng.beta(1.2, 2.0, int(rng.integers(6, 15)))):
        f = rng.uniform(600, 1200)
        hollow = (np.array([f, 2.02 * f, 3.1 * f]), np.array([0.03, 0.02, 0.015]), np.array([1.0, 0.5, 0.3]))
        dry = body_modes(rng, 900, 4000, 5, 0.01, 0.04)
        m = (np.concatenate([hollow[0], dry[0]]), np.concatenate([hollow[1], dry[1]]), np.concatenate([hollow[2], dry[2] * 0.7]))
        place(out, norm(excite(rng, sr, m, click=0.4, click_band=(2500, 12000))), int(tt * sr), gain=rng.uniform(0.3, 1.0))
    return out


# ====================================================================================================== BUILD

def finish(y, sr, loop, level_db):
    y = np.asarray(y, float)
    if loop:
        y = filt(y, [HP(28)], sr, circular=True)
        y -= y.mean()
        y *= 10 ** ((LOOP_DB + level_db) / 20.0) / (rms(y) + 1e-12)
        return limiter(y, sr, PEAK_MAX * 0.97, circular=True)
    y = filt(y, [HP(28)], sr)[: len(y)]
    y = trim_tail(y, sr)
    y = fade_edges(y, sr, 0.001, 0.015)
    y *= 10 ** ((SHOT_DB + level_db) / 20.0) / (short_term_max_rms(y, sr) + 1e-12)
    y = limiter(y, sr, SHOT_LIMIT)
    # whole Vorbis blocks: decoders that ignore the end-trimming granule then still return exactly this length
    return np.concatenate([y, np.zeros((-len(y)) % 1024)])


def ogg_path(name, v):
    fam, base = name.split(".", 1)
    return os.path.join(SOUND_DIR, fam, "%s_%d.ogg" % (base, v))


def resource_id(name, v):
    fam, base = name.split(".", 1)
    return "medievalships:vehicle/%s/%s_%d" % (fam, base, v)


def render_one(job):
    name, v, wav_dir = job
    ev = EVENTS[name]
    sr = ev["sr"]
    rng = np.random.default_rng(seed_for("medievalships", "vehicle", name, v))
    y = ev["fn"](rng, sr, v)
    if ev["loop"]:
        expected = len(y)
        assert expected % 1024 == 0, name
    y = finish(y, sr, ev["loop"], ev["level"])
    wav = os.path.join(wav_dir, "%s_%d.wav" % (name, v))
    out = ogg_path(name, v)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for attempt in range(4):
        write_wav(wav, y, sr)
        encode(wav, out, sr)
        pk = float(np.max(np.abs(decode(out, sr))))
        if pk <= DECODED_MAX:
            break
        y = y * (0.9 * DECODED_MAX / pk)
    return name, v, len(y) / sr, os.path.getsize(out)


def encode(wav, out, sr):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "3", "-ac", "1",
                    "-ar", str(sr), "-fflags", "+bitexact", "-flags:a", "+bitexact", "-map_metadata", "-1", out],
                   check=True)


def decode(path, sr):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4")


def sounds_entries():
    out = {}
    for name in sorted(EVENTS):
        ev = EVENTS[name]
        snd = []
        for v in range(1, ev["variants"] + 1):
            e = {"name": resource_id(name, v)}
            if ev["att"]:
                e["attenuation_distance"] = ev["att"]
            snd.append(e)
        for e in ev["vanilla"]:
            e = dict(e)
            if ev["att"] and "attenuation_distance" not in e:
                e["attenuation_distance"] = ev["att"]
            snd.append(e)
        out["vehicle." + name] = {"subtitle": "subtitles.medievalships.vehicle." + name, "sounds": snd}
    return out


def write_sounds_json():
    with open(SOUNDS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    kept = {k: v for k, v in data.items() if not k.startswith("vehicle.")}
    kept.update(sounds_entries())
    with open(SOUNDS_JSON, "w", encoding="utf-8") as f:
        json.dump(kept, f, indent=2, ensure_ascii=False)
        f.write("\n")


def write_lang(lang, key):
    path = os.path.join(LANG_DIR, lang + ".json")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    data = json.loads(text)
    lines = text.rstrip().split("\n")
    assert lines[-1].strip() == "}"
    # 1.44.0: the caravans' and their drivers' subtitles are French in every language (the user's wish: the caravans'
    # dialogues in French whatever the game's language)
    wanted = {"subtitles.medievalships.vehicle." + n: EVENTS[n]["fr" if n.startswith(FRENCH_EVERYWHERE) else key]
              for n in sorted(EVENTS)}
    changed = False
    for k, val in wanted.items():
        if k in data and data[k] != val:
            # our own key from an earlier run: update the line in place
            for i, ln in enumerate(lines):
                if ln.strip().startswith(json.dumps(k, ensure_ascii=False) + ":"):
                    comma = "," if ln.rstrip().endswith(",") else ""
                    lines[i] = "  %s: %s%s" % (json.dumps(k, ensure_ascii=False), json.dumps(val, ensure_ascii=False), comma)
                    changed = True
    # subtitles of vehicle events that no longer exist (an event replaced by others): removed, nothing else is touched
    prefix = '"subtitles.medievalships.vehicle.'
    stale = [i for i, ln in enumerate(lines) if ln.strip().startswith(prefix)
             and json.loads("{" + ln.strip().rstrip(",") + "}").popitem()[0] not in wanted]
    if stale:
        lines = [ln for i, ln in enumerate(lines) if i not in set(stale)]
        last = len(lines) - 2
        lines[last] = lines[last].rstrip().rstrip(",")
        data = json.loads("\n".join(lines))
        changed = True
    new = [(k, v) for k, v in wanted.items() if k not in data]
    if new:
        # insert after the last existing subtitle line (keeps the subtitles together), else before the closing brace
        idx = max([i for i, ln in enumerate(lines) if ln.strip().startswith('"subtitles.medievalships.')] or [len(lines) - 2])
        block = ["  %s: %s," % (json.dumps(k, ensure_ascii=False), json.dumps(v, ensure_ascii=False)) for k, v in new]
        if idx == len(lines) - 2 and not lines[idx].rstrip().endswith(","):
            lines[idx] = lines[idx] + ","
            block[-1] = block[-1].rstrip(",")
        lines[idx + 1: idx + 1] = block
        changed = True
    if changed:
        text = "\n".join(lines) + "\n"
        json.loads(text)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 2)
    ap.add_argument("--wav", default="")
    ap.add_argument("--no-json", action="store_true")
    args = ap.parse_args()
    prefixes = [p for p in args.only.split(",") if p]
    names = [n for n in sorted(EVENTS) if EVENTS[n]["fn"] and (not prefixes or any(n.startswith(p) for p in prefixes))]
    wav_dir = args.wav or tempfile.mkdtemp(prefix="msvsnd_")
    os.makedirs(wav_dir, exist_ok=True)
    jobs = [(n, v, wav_dir) for n in names for v in range(1, EVENTS[n]["variants"] + 1)]
    with Pool(args.jobs) as pool:
        results = pool.map(render_one, jobs, chunksize=1)
    total = 0
    for name, v, dur, size in results:
        total += size
    if not prefixes:
        expected = {ogg_path(n, v) for n, v, _ in jobs}
        for d, _, files in os.walk(SOUND_DIR):
            for f in files:
                p = os.path.join(d, f)
                if p not in expected:
                    os.remove(p)
    if not args.no_json:
        write_sounds_json()
        write_lang("fr_fr", "fr")
        write_lang("en_us", "en")
    allsize = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(SOUND_DIR) for f in fs)
    print("%d files rendered (%.1f kB); %d events; sounds/vehicle holds %.2f MB" % (len(results), total / 1024.0,
                                                                                   len(EVENTS), allsize / 1048576.0))


if __name__ == "__main__":
    main()
