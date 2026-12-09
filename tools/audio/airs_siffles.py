#!/usr/bin/env python3
"""Airs complets sifflés par le cocher (1.48.1) : chaque air est SYNTHÉTISÉ ici (numpy) depuis sa partition écrite dans
le dépôt (`tools/audio/airs/<id>.air`) ; rien n'est enregistré ni téléchargé.

Usage :
    python3 tools/audio/airs_siffles.py [--only ID[,ID]] [--wav DIR] [--extraits DIR] [--analyse DIR] [--no-json] [--check]

Écrit, de façon déterministe (graines tirées du nom de l'air ; ffmpeg en mode bit-exact) :

  src/main/resources/assets/medievalships/sounds/airs/<id>.ogg   Ogg Vorbis MONO 32 kHz (≈ 55 kb/s)
  src/main/resources/assets/medievalships/sounds.json            les événements "air.<id>" ("stream": true ; les autres
                                                                 entrées sont gardées telles quelles)
  src/main/resources/assets/medievalships/lang/{fr_fr,en_us}.json  subtitles.medievalships.air.<id>, en français dans les
                                                                 deux (« Le cocher sifflote : <titre> »)

--check     vérifie seulement les partitions (mesures, registre, souffle, durée) et sort en erreur s'il y a un défaut.
--wav DIR   garde aussi les WAV 16 bits rendus ; --extraits DIR : un extrait de 25 s de chaque air (.ogg, fondu final).
--analyse DIR [--sans-rendu]  écoute les .ogg sans les entendre : durée, débit, crête, niveau, clics (pics de l'énergie aiguë d'une
            trame à l'autre), bords silencieux, et HAUTEUR suivie note par note comparée à la partition (écart en cents) ;
            planche de spectrogrammes airs.png et resume.txt (code 1 s'il y a un défaut).

Partition (`<id>.air`) : un en-tête `clé = valeur` (titre, source, mesure, temps, transposition, forme) puis des sections
`[nom]` de jetons : `C5:2` note (notation anglaise, la4 = A4 = 440 Hz) et durée en temps, `r:1` silence, `_D5:1` note
liée (glissé), `'D5:1` note attaquée (coup de langue), `^E5` petite note d'ornement, `A4:3@` point d'orgue, `,`
respiration, `!pp !p !mp !mf !f` nuances, `!rit` ralenti jusqu'à la fin de la section, `|` barre de mesure (chaque mesure
complète fait `mesure` temps ; la levée du début et la dernière mesure de l'air peuvent être incomplètes). `forme` donne
les sections jouées dans l'ordre (`nom!p` force une nuance au début de la section).

Le siffleur : un son presque pur qui suit la mélodie (2e harmonique très faible), les notes reprises par les lèvres (l'air
fléchit un instant), liées par un glissé, attaquées par la langue (l'air s'arrête, la note monte d'un peu en dessous) ;
un vibrato qui vient sur les notes longues, une justesse un peu humaine, un tempo un peu libre (fins de phrase tenues,
ralentis) ; le souffle autour du son (plus présent dans l'aigu et dans le piano), un peu d'air aux attaques, une
inspiration audible à chaque respiration et dans les silences ; les nuances qui glissent, chaque phrase qui s'enfle un peu ;
un rien d'espace en plein air. L'air commence par une inspiration et se termine par une note tenue qui s'éteint.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from synth import (HP, LP, BP, TWO_PI, add_reverb, fade_edges, filt, limiter, peak_gain, reverb_ir, rms,  # noqa: E402
                   seed_for, short_term_max_rms, smooth_random, tv_filter, white, write_wav)
from instruments import sweep_tone  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
AIRS_DIR = os.path.join(HERE, "airs")
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships")
OUT_DIR = os.path.join(ASSETS, "sounds", "airs")
SOUNDS_JSON = os.path.join(ASSETS, "sounds.json")
LANG_DIR = os.path.join(ASSETS, "lang")

# The airs in the order of fr.medievalships.core.caravan.CaravanAirs.IDS (the synced index is the position here).
ORDER = ["greensleeves", "scarborough", "tempus_adest", "claire_lune", "vous_dirai_je", "drunken_sailor", "gigue_cocher",
         "complainte_roulier", "branle_roulottes"]

SR = 32000           # a whistle and its breath stay under 8 kHz: 32 kHz is plenty (and saves bits)
QUALITY = "2"        # libvorbis -q:a: ≈ 55 kb/s for these airs
LOUD_DB = -19.0      # loudest 100 ms (RMS dBFS), as the 1.44 tunes (vehicle_sounds.py: -15 - 5 dB, a hair louder)
LIMIT = 0.80
ATTENUATION = 24     # blocks (as the 1.44 tunes)
F_MIN, F_MAX = 580.0, 2200.0   # the whistler's comfortable register (Hz) after transposition
MIN_S, MAX_S = 40.0, 120.0     # an air's length
MAX_PHRASE_S = 9.5             # longest stretch without a breath or a rest (seconds)
DYN = {"pp": 0.30, "p": 0.42, "mp": 0.56, "mf": 0.72, "f": 0.88, "ff": 1.0}
SEMI = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
TOKEN = re.compile(r"^(\^)?([_'])?([A-G](?:#|b)?[0-9]|r)(?::([0-9]*\.?[0-9]+))?(@)?$")
REQUIRED = ("titre", "source", "mesure", "temps", "transposition", "forme")
FERMATA = 1.8
GRACE_S = 0.065


# ====================================================================================================== partitions

def midi_of(name):
    letter, rest = name[0], name[1:]
    acc = 0
    if rest[0] in "#b":
        acc = 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + SEMI[letter] + acc


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def parse(path):
    meta, sections, current = {}, {}, None
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                current = line[1:-1].strip()
                sections[current] = []
                continue
            if current is None:
                k, _, v = line.partition("=")
                meta[k.strip()] = v.strip()
            else:
                sections[current].extend(line.split())
    form = []
    for entry in meta.get("forme", "").split():
        name, _, dyn = entry.partition("!")
        form.append((name, dyn or None))
    return dict(id=os.path.splitext(os.path.basename(path))[0], meta=meta, sections=sections, form=form)


def load(air_id):
    return parse(os.path.join(AIRS_DIR, air_id + ".air"))


def tokens(score):
    """The form's tokens in order: (section index in the form, section name, token)."""
    for k, (name, dyn) in enumerate(score["form"]):
        if dyn:
            yield k, name, "!" + dyn
        for tok in score["sections"].get(name, []):
            yield k, name, tok


def validate(score):
    """The score's defects (empty: valid)."""
    errs = []
    meta = score["meta"]
    for k in REQUIRED:
        if not meta.get(k):
            errs.append("clé manquante : " + k)
    if errs:
        return errs
    try:
        bar = int(meta["mesure"])
        beat = float(meta["temps"])
        tr = int(meta["transposition"])
    except ValueError as e:
        return ["en-tête illisible : %s" % e]
    if not (1 <= bar <= 12) or not (0.1 <= beat <= 1.5) or not (-12 <= tr <= 36):
        errs.append("mesure, temps ou transposition hors limites")
    for name, dyn in score["form"]:
        if name not in score["sections"]:
            errs.append("section inconnue dans la forme : " + name)
        if dyn and dyn not in DYN:
            errs.append("nuance inconnue dans la forme : " + dyn)
    for name in score["sections"]:
        if name not in [n for n, _ in score["form"]]:
            errs.append("section jamais jouée : " + name)
    segments, cur = [], 0.0
    for _, name, tok in tokens(score):
        if tok == "|":
            segments.append(cur)
            cur = 0.0
            continue
        if tok == "," or tok == "!rit":
            continue
        if tok.startswith("!"):
            if tok[1:] not in DYN:
                errs.append("[%s] nuance inconnue : %s" % (name, tok))
            continue
        m = TOKEN.match(tok)
        if not m:
            errs.append("[%s] jeton illisible : %s" % (name, tok))
            continue
        grace, art, pitch, dur, fermata = m.groups()
        if grace:
            if dur or pitch == "r" or art or fermata:
                errs.append("[%s] petite note mal écrite : %s" % (name, tok))
            continue
        if not dur or float(dur) <= 0:
            errs.append("[%s] durée manquante : %s" % (name, tok))
            continue
        if abs(float(dur) * 8 - round(float(dur) * 8)) > 1e-9:
            errs.append("[%s] durée hors de la grille des triples croches : %s" % (name, tok))
        cur += float(dur)
        if pitch != "r":
            f = hz(midi_of(pitch) + tr)
            if not (F_MIN <= f <= F_MAX):
                errs.append("[%s] %s hors du registre du siffleur (%.0f Hz)" % (name, tok, f))
    if cur > 1e-9:
        segments.append(cur)
    for i, s in enumerate(segments):
        if 0 < i < len(segments) - 1 and abs(s - bar) > 1e-6:
            errs.append("mesure %d : %.3g temps au lieu de %d" % (i + 1, s, bar))
        if (i == 0 or i == len(segments) - 1) and s > bar + 1e-6:
            errs.append("mesure %d trop longue : %.3g temps" % (i + 1, s))
    if not errs:
        evs = events(score, None)
        total = evs[-1]["t"] + evs[-1]["d"] + 1.0
        if not (MIN_S <= total <= MAX_S):
            errs.append("durée %.1f s hors de %d–%d s" % (total, MIN_S, MAX_S))
        start = None
        for e in evs:
            if e["midi"] is None:
                start = None
                continue
            start = e["t"] if start is None else start
            if e["t"] + e["d"] - start > MAX_PHRASE_S:
                errs.append("phrase de plus de %.1f s sans respirer (vers %.1f s)" % (MAX_PHRASE_S, e["t"]))
                start = None
            if e["breath"]:
                start = None
    return errs


def events(score, rng):
    """The notes in time: dicts t (start, s), d (length until the next note starts), midi (None: a rest or a breath),
    art ('' soft, '_' slurred, "'" tongued, 'g' grace), breath (a breath taken at its end: its gap in seconds), dyn
    (target level), section (its index in the form). rng None: the nominal timing (no rubato)."""
    meta = score["meta"]
    beat = float(meta["temps"])
    tr = int(meta["transposition"])
    out = []
    t = 0.55  # an intake of breath first
    dyn = DYN["mf"]
    bar = int(meta["mesure"])
    pulse = 3 if bar in (6, 9, 12) else 1
    since_bar = -1.0  # beats since the last bar line (-1: the pickup)
    for k, (name, dyn_override) in enumerate(score["form"]):
        toks = score["sections"][name]
        if dyn_override:
            dyn = DYN[dyn_override]
        total = sum(float(TOKEN.match(x).group(4) or 0) for x in toks if TOKEN.match(x) and not x.startswith("^"))
        done, rit_from = 0.0, None
        grace = None
        for tok in toks:
            if tok == "|":
                since_bar = 0.0
                continue
            if tok == "!rit":
                rit_from = done
                continue
            if tok.startswith("!"):
                dyn = DYN[tok[1:]]
                continue
            if tok == ",":
                if out and out[-1]["midi"] is not None:
                    prev = out[-1]
                    gap = min(0.26, max(0.13, 0.3 * prev["d"]))
                    # most of the breath is stolen from the note, a little is added (the whistler takes his time)
                    prev["breath"] = gap
                    prev["d"] += 0.3 * gap
                    t += 0.3 * gap
                continue
            grace_tok, art, pitch, dur, fermata = TOKEN.match(tok).groups()
            if grace_tok:
                grace = midi_of(pitch) + tr
                continue
            beats = float(dur)
            factor = 1.0
            if rit_from is not None and total > rit_from:
                x = (done + 0.5 * beats - rit_from) / max(1e-6, total - rit_from)
                factor *= 1.0 + 0.4 * min(1.0, max(0.0, x)) ** 1.3
            if fermata:
                factor *= FERMATA
            if rng is not None:
                factor *= 1.0 + float(np.clip(0.022 * rng.standard_normal(), -0.05, 0.05))
            d = beats * beat * factor
            m = None if pitch == "r" else midi_of(pitch) + tr
            if grace is not None and m is not None:
                g = min(GRACE_S, 0.3 * d)
                out.append(dict(t=t, d=g, midi=grace, art="g", breath=0.0, dyn=dyn, section=k))
                t += g
                d -= g
                art = "_"
            grace = None
            if since_bar == 0:
                accent = 1.08
            elif since_bar > 0 and abs(since_bar / pulse - round(since_bar / pulse)) < 1e-6:
                accent = 1.02
            else:
                accent = 0.95
            out.append(dict(t=t, d=d, midi=m, art=art or "", breath=0.0, dyn=dyn, section=k, fermata=bool(fermata),
                            accent=accent))
            t += d
            done += beats
            if since_bar >= 0:
                since_bar += beats
    # a phrase's last note before a breath or a rest is held a little longer (a human agogic)
    if rng is not None:
        shift = 0.0
        for i, e in enumerate(out):
            e["t"] += shift
            nxt = out[i + 1] if i + 1 < len(out) else None
            if e["midi"] is not None and (e["breath"] or (nxt is not None and nxt["midi"] is None)):
                extra = 0.05 * e["d"]
                e["d"] += extra
                shift += extra
    return out


def nominal_seconds(score):
    evs = events(score, None)
    return evs[-1]["t"] + evs[-1]["d"]


# ====================================================================================================== the whistler

def raised(x):
    return 0.5 - 0.5 * np.cos(np.pi * np.clip(x, 0, 1))


def smooth_track(values, sr, tau, step=0.005):
    """One-pole smoothing (time constant tau seconds) of a per-sample curve, computed on a coarse grid."""
    n = len(values)
    hop = max(1, int(step * sr))
    coarse = values[::hop].copy()
    a = 1.0 - math.exp(-step / tau)
    for i in range(1, len(coarse)):
        coarse[i] = coarse[i - 1] + a * (coarse[i] - coarse[i - 1])
    return np.interp(np.arange(n), np.arange(len(coarse)) * hop, coarse)


def whistle(score, rng, sr):
    evs = events(score, rng)
    end_note = evs[-1]["t"] + evs[-1]["d"]
    n = int((end_note + 1.1) * sr)
    tt = np.arange(n) / sr
    f = np.zeros(n)          # the target pitch (Hz), 0 in the silences (filled after)
    a = np.zeros(n)          # the tone's amplitude
    dip = np.ones(n)         # the lips' re-articulations
    vib = np.zeros(n)        # vibrato weight
    level = np.zeros(n)      # the dynamics' target
    puff = np.zeros(n)       # air at the attacks
    inhale = np.zeros(n)     # breaths in
    first = rng.uniform(0.32, 0.42)
    i0, i1 = int(0.05 * sr), int((0.05 + first) * sr)
    inhale[i0:i1] = np.sin(np.pi * np.linspace(0, 1, i1 - i0)) ** 2
    prev = None   # the last sounding note
    for k, e in enumerate(evs):
        s, d = e["t"], e["d"]
        if e["midi"] is None:
            if d >= 0.28:
                j0, j1 = int((s + 0.04) * sr), int((s + min(d - 0.04, 0.45)) * sr)
                if j1 > j0:
                    inhale[j0:j1] = np.maximum(inhale[j0:j1], 0.8 * np.sin(np.pi * np.linspace(0, 1, j1 - j0)) ** 2)
            prev = None
            continue
        sounding = d - e["breath"] * 1.3 if e["breath"] else d
        nxt = evs[k + 1] if k + 1 < len(evs) else None
        tongued_next = nxt is not None and nxt["art"] == "'"
        if tongued_next:
            sounding = min(sounding, d - 0.035)
        sounding = max(0.04, sounding)
        j0, j1 = int(s * sr), min(n, int((s + sounding) * sr))
        seg = tt[j0:j1] - s
        cents = 0.0 if e["art"] == "g" else float(np.clip(5.0 * rng.standard_normal(), -12, 12))
        fn = hz(e["midi"]) * 2 ** (cents / 1200.0)
        fresh = prev is None or prev["breath"] or e["art"] == "'"
        if fresh:
            scoop = -45.0 if e["art"] != "'" else -32.0
            ff = fn * 2 ** (scoop / 1200.0 * (1.0 - raised(seg / 0.05)))
            att = np.sin(0.5 * np.pi * np.clip(seg / (0.028 if e["art"] != "'" else 0.014), 0, 1)) ** 2
            pk = int((s + 0.004) * sr)
            w = int(0.03 * sr)
            if pk + w < n:
                puff[pk:pk + w] = np.maximum(puff[pk:pk + w], np.exp(-((np.arange(w) / sr - 0.006) / 0.007) ** 2)
                                             * (1.4 if e["art"] == "'" else 0.8))
        else:
            pf = prev["f"]
            interval = abs(12 * math.log2(fn / pf))
            glide = (0.06 + 0.007 * interval) if e["art"] in ("_", "g") else 0.032 + 0.004 * interval
            if prev["art"] == "g":
                glide = 0.035
            ff = pf + (fn - pf) * raised(seg / min(glide, 0.12))
            att = np.ones_like(seg)
            if e["art"] == "":
                # the lips re-articulate: the air bends a moment (deeper on a repeated note)
                depth = 0.62 if interval < 0.5 else 0.38
                wd = 0.05 if interval < 0.5 else 0.035
                c0, c1 = int((s - wd / 2) * sr), min(n, int((s + wd / 2) * sr))
                if c1 > c0 > 0:
                    x = np.linspace(0, 1, c1 - c0)
                    dip[c0:c1] = np.minimum(dip[c0:c1], 1.0 - depth * np.sin(np.pi * x) ** 2)
        f[j0:j1] = ff
        stops = nxt is None or nxt["midi"] is None or e["breath"] or tongued_next
        rel_t = 0.07 if (e["breath"] or nxt is None or (nxt is not None and nxt["midi"] is None)) else 0.025
        if nxt is None:
            rel_t = min(0.9, 0.45 * sounding)
        rel = np.sin(0.5 * np.pi * np.clip((sounding - seg) / rel_t, 0, 1)) ** 2 if stops else np.ones_like(seg)
        # the register: low notes are weaker and breathier, high ones fuller
        reg = 0.78 + 0.3 * float(np.clip((fn - 650.0) / 900.0, 0, 1))
        swell = 1.0 + (0.12 * np.sin(np.pi * np.clip(seg / sounding, 0, 1)) ** 1.5 - 0.06 * np.clip(seg / sounding - 0.7, 0, 1)
                       if sounding > 0.5 else 0.0)
        accent = 1.0 + (e.get("accent", 1.0) - 1.0) * np.exp(-seg / 0.22)
        a[j0:j1] = np.maximum(a[j0:j1], att * rel * reg * swell * accent * (1.0 + float(np.clip(0.07 * rng.standard_normal(), -0.14, 0.14))))
        level[j0:j1] = e["dyn"]
        if sounding > 0.34 and e["art"] != "g":
            onset = 0.16 + 0.05 * rng.random()
            depth = min(1.0, 0.55 + 0.35 * sounding)
            vib[j0:j1] = np.maximum(vib[j0:j1], depth * np.clip((seg - onset) / 0.16, 0, 1) * rel)
        if e["breath"]:
            b0 = int((s + sounding + 0.01) * sr)
            b1 = min(n, int((s + d - 0.012) * sr))
            if b1 > b0:
                inhale[b0:b1] = np.maximum(inhale[b0:b1], np.sin(np.pi * np.linspace(0, 1, b1 - b0)) ** 2)
        prev = dict(f=fn, breath=e["breath"] > 0 or stops, art=e["art"])
    # silences hold the last pitch (silent) so that the oscillator never jumps
    nz = np.nonzero(f > 0)[0]
    f = np.interp(np.arange(n), nz, f[nz])
    # the dynamics glide (the silences keep the last level); each phrase swells a little and eases
    held = np.maximum.accumulate(np.where(level > 0, np.arange(n), 0))
    filled = level[held]
    filled[filled <= 0] = evs[0]["dyn"]
    lev = smooth_track(filled, sr, 0.45)
    phrase = np.ones(n)
    starts = [0]
    for k, e in enumerate(evs):
        if e["breath"] or e["midi"] is None:
            starts.append(int((e["t"] + e["d"]) * sr))
    starts.append(n)
    for p0, p1 in zip(starts[:-1], starts[1:]):
        if p1 - p0 > 10:
            x = np.linspace(0, 1, p1 - p0)
            phrase[p0:p1] = 0.8 + 0.24 * np.sin(np.pi * x ** 0.85) ** 0.8
    # vibrato (a throat vibrato, its rate wandering a little) and its slight tremolo; the pitch drifts a hair
    rate = 5.5 + 0.4 * smooth_random(n, sr, rng, 0.6)
    vph = TWO_PI * np.cumsum(rate) / sr
    vib_s = smooth_track(vib, sr, 0.03)
    depth = rng.uniform(0.0085, 0.0110)
    fr = f * (1.0 + depth * vib_s * np.sin(vph) + 0.0016 * smooth_random(n, sr, rng, 0.8)
              + 0.0008 * smooth_random(n, sr, rng, 7.0))
    env = a * dip * lev * phrase * (1.0 + 0.06 * vib_s * np.sin(vph + 0.7)) * (1.0 + 0.03 * smooth_random(n, sr, rng, 3.0))
    tone = sweep_tone(sr, fr, 1.0, harmonics=[1.0, 0.028, 0.006])
    # the breath around the tone: a narrow band of noise on the pitch, more in the high notes and in the soft passages
    band = tv_filter(white(n, rng), lambda x, fq: peak_gain(fq[None, :], np.interp(x, tt, fr)[:, None], 7.0), sr)[:n]
    band /= np.std(band) + 1e-12
    breathy = 0.075 * (1.0 + 0.9 * np.clip((0.75 - lev) / 0.45, 0, 1)) * (1.0 + 0.6 * np.clip((fr - 1300.0) / 800.0, 0, 1))
    air = filt(white(n, rng), [HP(1800), LP(7500)], sr)[:n]
    air /= np.std(air) + 1e-12
    soft = filt(white(n, rng), [HP(380), LP(2600), BP(1100, 0.8)], sr)[:n]
    soft /= np.std(soft) + 1e-12
    pf = filt(white(n, rng), [HP(600), LP(4500)], sr)[:n]
    pf /= np.std(pf) + 1e-12
    y = tone * env + breathy * band * env + 0.014 * air * np.sqrt(env) + 0.05 * pf * puff * lev + 0.045 * soft * inhale
    y = add_reverb(y, reverb_ir(0.45, sr, rng, predelay=0.008, bright=0.55), 0.11)[:n]
    y = filt(y, [HP(330)], sr)[:n]
    # the tail: the last note has faded; a clean end
    tail0 = int((end_note + 0.6) * sr)
    if tail0 < n:
        y[tail0:] *= np.cos(0.5 * np.pi * np.clip(np.arange(n - tail0) / (n - tail0), 0, 1))
    y = fade_edges(y, sr, 0.004, 0.05)
    y *= 10 ** (LOUD_DB / 20.0) / (short_term_max_rms(y, sr) + 1e-12)
    y = limiter(y, sr, LIMIT)
    return np.concatenate([y, np.zeros((-len(y)) % 1024)]), evs


# ====================================================================================================== build

def ogg_path(air_id):
    return os.path.join(OUT_DIR, air_id + ".ogg")


def encode(wav, out, extra=()):
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-v", "error", "-i", wav, *extra, "-c:a", "libvorbis", "-q:a", QUALITY,
                    "-ac", "1", "-ar", str(SR), "-fflags", "+bitexact", "-flags:a", "+bitexact", "-map_metadata", "-1", out],
                   check=True)


def decode(path, sr=SR):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4").astype(float)


def render_one(job):
    air_id, wav_dir, extraits = job
    score = load(air_id)
    rng = np.random.default_rng(seed_for("medievalships", "airs", air_id))
    y, _ = whistle(score, rng, SR)
    wav = os.path.join(wav_dir, air_id + ".wav")
    out = ogg_path(air_id)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    for _ in range(4):
        write_wav(wav, y, SR)
        encode(wav, out)
        pk = float(np.max(np.abs(decode(out))))
        if pk <= 0.94:
            break
        y = y * (0.9 * 0.94 / pk)
    if extraits:
        os.makedirs(extraits, exist_ok=True)
        ex = os.path.join(extraits, air_id + "_extrait.ogg")
        encode(wav, ex, ("-af", "atrim=0:25,afade=t=out:st=23.5:d=1.5"))
    return air_id, len(y) / SR, os.path.getsize(out)


def sounds_entries():
    out = {}
    for air_id in ORDER:
        out["air." + air_id] = {"subtitle": "subtitles.medievalships.air." + air_id,
                                "sounds": [{"name": "medievalships:airs/" + air_id, "stream": True,
                                            "attenuation_distance": ATTENUATION}]}
    return out


def write_sounds_json():
    with open(SOUNDS_JSON, encoding="utf-8") as f:
        data = json.load(f)
    kept = {k: v for k, v in data.items() if not k.startswith("air.")}
    kept.update(sounds_entries())
    with open(SOUNDS_JSON, "w", encoding="utf-8") as f:
        json.dump(kept, f, indent=2, ensure_ascii=False)
        f.write("\n")


def subtitle(air_id):
    return "Le cocher sifflote : " + load(air_id)["meta"]["titre"]


def write_lang(lang):
    """subtitles.medievalships.air.<id>, French in every language (the caravans' drivers speak French, 1.44.0): added
    after the last subtitle line, updated in place, stale ones removed; nothing else is touched."""
    path = os.path.join(LANG_DIR, lang + ".json")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    lines = text.rstrip().split("\n")
    assert lines[-1].strip() == "}"
    prefix = '"subtitles.medievalships.air.'
    wanted = {"subtitles.medievalships.air." + i: subtitle(i) for i in ORDER}
    lines = [ln for ln in lines if not ln.strip().startswith(prefix)]
    last = len(lines) - 2
    lines[last] = lines[last].rstrip().rstrip(",")
    idx = max([i for i, ln in enumerate(lines) if ln.strip().startswith('"subtitles.medievalships.')] or [last])
    block = ["  %s: %s," % (json.dumps(k, ensure_ascii=False), json.dumps(v, ensure_ascii=False)) for k, v in wanted.items()]
    if not lines[idx].rstrip().endswith(","):
        lines[idx] = lines[idx] + ","
    if idx == last:
        block[-1] = block[-1].rstrip(",")
    lines[idx + 1: idx + 1] = block
    text = "\n".join(lines) + "\n"
    json.loads(text)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


# ====================================================================================================== listening

def pitch_track(x, sr, nfft=4096, hop=441):
    """The strongest partial between 450 and 2600 Hz per frame (parabolic interpolation) and its level (dBFS)."""
    win = np.hanning(nfft)
    nfr = 1 + (len(x) - nfft) // hop
    idx = np.arange(nfr)[:, None] * hop + np.arange(nfft)[None, :]
    S = np.abs(np.fft.rfft(x[idx] * win, axis=1))
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    lo, hi = np.searchsorted(freqs, 450), np.searchsorted(freqs, 2600)
    band = S[:, lo:hi]
    k = np.argmax(band, axis=1)
    kk = np.clip(k, 1, band.shape[1] - 2)
    l, c, r = (np.log(band[np.arange(nfr), kk + d] + 1e-12) for d in (-1, 0, 1))
    off = 0.5 * (l - r) / np.where(np.abs(l - 2 * c + r) < 1e-12, 1e-12, (l - 2 * c + r))
    f = (lo + kk + np.clip(off, -1, 1)) * sr / nfft
    lev = 20 * np.log10(np.max(band, axis=1) * 2 / np.sum(win) + 1e-12)
    times = (np.arange(nfr) * hop + nfft / 2) / sr
    return times, f, lev


def clicks(x, sr):
    """The worst jump of the high band's energy (8-16 kHz) from a 3 ms frame to the median of its neighbours (dB)."""
    hp = filt(x, [HP(8000), HP(8000)], sr)[: len(x)]
    w = int(0.003 * sr)
    nfr = len(hp) // w
    e = np.sqrt(np.mean(hp[: nfr * w].reshape(nfr, w) ** 2, axis=1)) + 1e-7
    tone = np.sqrt(np.mean(x[: nfr * w].reshape(nfr, w) ** 2, axis=1)) + 1e-7
    from numpy.lib.stride_tricks import sliding_window_view
    pad = np.concatenate([np.full(10, e[0]), e, np.full(10, e[-1])])
    med = np.median(sliding_window_view(pad, 21), axis=1)
    ratio = 20 * np.log10(e / np.maximum(med, 1e-7))
    ratio[20 * np.log10(e) < -70] = 0.0  # inaudible
    i = int(np.argmax(ratio))
    return float(ratio[i]), i * w / sr, float(20 * np.log10(e[i] / tone[i]))


def analyse(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    rows, defects, total = [], [], 0
    tiles = []
    for air_id in ORDER:
        path = ogg_path(air_id)
        x = decode(path)
        dur = len(x) / SR
        size = os.path.getsize(path)
        total += size
        kbps = size * 8 / dur / 1000
        pk = float(np.max(np.abs(x)))
        loud = 20 * math.log10(short_term_max_rms(x, SR) + 1e-12)
        head = 20 * math.log10(rms(x[: int(0.01 * SR)]) + 1e-12)
        tail = 20 * math.log10(rms(x[-int(0.01 * SR):]) + 1e-12)
        click_db, click_t, click_rel = clicks(x, SR)
        score = load(air_id)
        rng = np.random.default_rng(seed_for("medievalships", "airs", air_id))
        evs = events(score, rng)  # the same draws as the render's first ones: the same timing
        times, ftrack, lev = pitch_track(x, SR)
        errs, checked = [], 0
        for e in evs:
            if e["midi"] is None or e["art"] == "g":
                continue
            sounding = e["d"] - e["breath"] * 1.3 if e["breath"] else e["d"]
            if sounding < 0.13:
                continue
            m0, m1 = e["t"] + 0.3 * sounding, e["t"] + 0.75 * sounding
            sel = (times >= m0) & (times <= m1) & (lev > -60)
            if not np.any(sel):
                errs.append(1200.0)
                continue
            got = float(np.median(ftrack[sel]))
            errs.append(abs(1200 * math.log2(got / hz(e["midi"]))))
            checked += 1
        errs = np.array(errs)
        within = float(np.mean(errs < 50)) if len(errs) else 0.0
        rows.append((air_id, score["meta"]["titre"], dur, size, kbps, pk, loud, head, tail, click_db, click_t, checked,
                     float(np.median(errs)) if len(errs) else 0.0, float(np.max(errs)) if len(errs) else 0.0, within))
        if not (MIN_S <= dur <= MAX_S):
            defects.append("%s : durée %.1f s" % (air_id, dur))
        if pk > 0.95:
            defects.append("%s : crête %.3f" % (air_id, pk))
        if head > -55 or tail > -55:
            defects.append("%s : bords non silencieux (%.0f / %.0f dBFS)" % (air_id, head, tail))
        if click_db > 18:
            defects.append("%s : clic probable à %.2f s (+%.0f dB)" % (air_id, click_t, click_db))
        if within < 0.97:
            defects.append("%s : %.0f %% des notes justes à 50 cents près" % (air_id, 100 * within))
        tiles.append((air_id, x))
    if total > 4 * 1024 * 1024:
        defects.append("total %.2f Mo > 4 Mo" % (total / 1048576.0))
    with open(os.path.join(out_dir, "resume.txt"), "w", encoding="utf-8") as f:
        f.write("air\ttitre\tdurée s\toctets\tkb/s\tcrête\tmax100ms dBFS\tdébut dBFS\tfin dBFS\tclic dB\tclic à s\tnotes\t"
                "écart médian cents\técart max cents\tjustes <50c\n")
        for r in rows:
            f.write("%s\t%s\t%.2f\t%d\t%.1f\t%.3f\t%.1f\t%.0f\t%.0f\t%.1f\t%.2f\t%d\t%.1f\t%.1f\t%.3f\n" % r)
        f.write("total %.2f Mo\n" % (total / 1048576.0))
        f.write("défauts : %s\n" % ("; ".join(defects) if defects else "aucun"))
    planche(tiles, os.path.join(out_dir, "airs.png"))
    with open(os.path.join(out_dir, "resume.txt"), encoding="utf-8") as f:
        print(f.read())
    return not defects


def planche(tiles, path):
    from PIL import Image, ImageDraw
    width, h = 1400, 120
    img = Image.new("RGB", (width, h * len(tiles)), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    for row, (air_id, x) in enumerate(tiles):
        nfft, hop = 2048, max(256, len(x) // width)
        nfr = min(width, 1 + (len(x) - nfft) // hop)
        idx = np.arange(nfr)[:, None] * hop + np.arange(nfft)[None, :]
        win = np.hanning(nfft)
        S = 20 * np.log10(np.abs(np.fft.rfft(x[idx] * win, axis=1)) * 2 / np.sum(win) + 1e-9)
        freqs = np.fft.rfftfreq(nfft, 1.0 / SR)
        rows = np.geomspace(300, 12000, h - 16)[::-1]
        cols = np.array([np.interp(rows, freqs, S[i]) for i in range(nfr)]).T
        v = np.clip((cols + 100) / 80, 0, 1)
        rgb = np.stack([v * 255, v ** 2 * 230, v ** 4 * 160], axis=-1).astype(np.uint8)
        img.paste(Image.fromarray(rgb), (0, row * h + 16))
        draw.text((4, row * h + 2), "%s  %.1f s" % (air_id, len(x) / SR), fill=(255, 255, 255))
    img.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--wav", default="")
    ap.add_argument("--extraits", default="")
    ap.add_argument("--analyse", default="")
    ap.add_argument("--no-json", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--sans-rendu", action="store_true", help="avec --analyse : analyse les .ogg déjà écrits")
    args = ap.parse_args()
    bad = False
    for air_id in ORDER:
        errs = validate(load(air_id))
        print("%-20s %5.1f s nominal  %s" % (air_id, nominal_seconds(load(air_id)), "ok" if not errs else "; ".join(errs)))
        bad |= bool(errs)
    if bad:
        sys.exit(1)
    if args.check:
        return
    if args.analyse and args.sans_rendu:
        sys.exit(0 if analyse(args.analyse) else 1)
    ids = [i for i in ORDER if not args.only or i in args.only.split(",")]
    wav_dir = args.wav or tempfile.mkdtemp(prefix="msairs_")
    os.makedirs(wav_dir, exist_ok=True)
    with Pool(min(len(ids), os.cpu_count() or 2)) as pool:
        results = pool.map(render_one, [(i, wav_dir, args.extraits) for i in ids], chunksize=1)
    for air_id, dur, size in results:
        print("%-20s %6.2f s  %7.1f kB  %5.1f kb/s" % (air_id, dur, size / 1024, size * 8 / dur / 1000))
    if not args.no_json:
        write_sounds_json()
        write_lang("fr_fr")
        write_lang("en_us")
    total = sum(os.path.getsize(ogg_path(i)) for i in ORDER if os.path.exists(ogg_path(i)))
    print("sounds/airs : %.2f Mo" % (total / 1048576.0))
    print("Java (CaravanAirs.SECONDS) : {%s}" % ", ".join("%.2f" % (len(decode(ogg_path(i))) / SR) for i in ORDER
                                                          if os.path.exists(ogg_path(i))))
    if args.analyse:
        sys.exit(0 if analyse(args.analyse) else 1)


if __name__ == "__main__":
    main()
