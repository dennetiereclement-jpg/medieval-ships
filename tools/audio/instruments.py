#!/usr/bin/env python3
"""Composite "instruments" built on synth.py: wood / metal / glass / stone bodies, creaks, knocks, rattles, noise bursts,
splashes, formant-filtered noise. Shared by the vehicle sound generators (vehicle_sounds.py)."""
import math

import numpy as np

from synth import (BP, HP, LP, PEAK, TWO_PI, bubble, bubbles, fftconv, filt, modal_ir, peak_gain, place, poisson_times,
                   smooth_random, stick_slip, swell, tv_filter, white, brown, pink, ad_env)


def logu(rng, lo, hi, size=None):
    return np.exp(rng.uniform(math.log(lo), math.log(hi), size))


def body_modes(rng, flo, fhi, count, t60lo, t60hi, tilt=-0.3):
    """Random modal body: log-uniform frequencies, decays shorter towards the treble, amplitudes tilted."""
    f = logu(rng, flo, fhi, count)
    u = (np.log(f) - math.log(flo)) / max(1e-9, math.log(fhi) - math.log(flo))
    t60 = t60hi * (t60lo / t60hi) ** u * rng.uniform(0.7, 1.3, count)
    a = (f / flo) ** tilt * rng.uniform(0.3, 1.0, count)
    return f, t60, a


def metal_modes(rng, f0, count=7, t60=0.4, spread=0.04, ratios=None, t60_tilt=0.6):
    """Inharmonic metal body (free bar / plate ratios, detuned), long and slightly unequal decays."""
    if ratios is None:
        ratios = [1.0, 2.76, 5.40, 8.93, 13.34, 1.47, 3.9, 6.8, 10.6]
    r = np.array(ratios[:count]) * (1 + spread * rng.standard_normal(min(count, len(ratios))))
    f = f0 * r
    t = t60 * (1.0 / r) ** t60_tilt * rng.uniform(0.7, 1.3, len(r))
    a = (1.0 / r) ** 0.4 * rng.uniform(0.4, 1.0, len(r))
    return f, t, a


def glass_modes(rng, f0, t60=1.0):
    r = np.array([1.0, 2.32, 4.25, 6.63, 9.38])
    r *= 1 + 0.01 * rng.standard_normal(len(r))
    return f0 * r, t60 * np.array([1.0, 0.55, 0.32, 0.2, 0.12]), np.array([1.0, 0.45, 0.22, 0.12, 0.06])


def excite(rng, sr, modes, click=0.0, click_band=(1500, 6000), dur=None, soft=0):
    """An impulse (plus an optional noise click) through a modal body."""
    f, t60, a = modes
    dur = dur or float(np.max(t60)) * 1.1 + 0.02
    ir = modal_ir(f, t60, a, dur, sr, rng)
    ir /= np.max(np.abs(ir)) + 1e-12
    if soft > 0:
        ker = np.hanning(soft * 2 + 1)
        ir = np.convolve(ir, ker / ker.sum())[: len(ir)]
    if click > 0:
        nc = int(0.004 * sr)
        c = filt(white(nc, rng), [HP(click_band[0]), LP(click_band[1])], sr)[:nc] * np.exp(-np.arange(nc) / (0.0008 * sr))
        ir[:nc] += click * c / (np.max(np.abs(c)) + 1e-12)
    return ir


def knock(rng, sr, flo, fhi, count=12, t60lo=0.02, t60hi=0.12, click=0.3, tilt=-0.3, soft=0):
    return excite(rng, sr, body_modes(rng, flo, fhi, count, t60lo, t60hi, tilt), click=click, soft=soft)


def noise_burst(rng, sr, dur, attack, decay, filters, curve=4.0, kind="white", hold=0.0):
    n = int(dur * sr)
    if kind == "pink":
        src = pink(n, rng, sr)
    elif kind == "brown":
        src = brown(n, rng, sr)
    else:
        src = white(n, rng)
    y = filt(src, filters, sr)[:n] if filters else src
    return y * ad_env(n, sr, attack, decay, curve, hold)


def rate_curve(t, dur, r0, r1, shape):
    x = t / dur
    if shape == "exp":
        return r0 * (r1 / r0) ** x
    if shape == "bump":
        return r0 + (r1 - r0) * np.sin(np.pi * x) ** 1.3
    if shape == "dip":
        return r0 + (r1 - r0) * (1.0 - np.sin(np.pi * x) ** 1.3)
    if shape == "rise_fall":
        return r0 + (r1 - r0) * np.sin(np.pi * np.clip(x * 1.25, 0, 1)) ** 0.8
    return np.full_like(t, r0)


def creak(rng, sr, dur, r0, r1, modes, shape="exp", wobble=0.12, env_peak=0.4, env_pow=1.2, noise_amt=0.04,
          noise_band=(900.0, 1.2), jitter=0.12, width=2, amp_jitter=0.35, body_dur=None, tremble=0.25):
    """Stick-slip friction (rate gliding from r0 to r1 with a given shape, wobbling) through a modal body."""
    n = int(dur * sr)
    t = np.arange(n) / sr
    rate = rate_curve(t, dur, r0, r1, shape) * (1.0 + wobble * smooth_random(n, sr, rng, 7.0))
    env = swell(n, env_peak, env_pow) * np.clip(1.0 + tremble * smooth_random(n, sr, rng, 12.0), 0.2, 2.0)
    exc = stick_slip(n, sr, rng, rate, env, jitter=jitter, width=width, amp_jitter=amp_jitter)
    f, t60, a = modes
    ir = modal_ir(f, t60, a, body_dur or float(np.max(t60)) * 1.05 + 0.01, sr, rng)
    ir /= np.max(np.abs(ir)) + 1e-12
    y = fftconv(exc, ir)
    if noise_amt > 0:
        fc, q = noise_band
        nz = filt(white(n, rng), [BP(fc, q)], sr)[:n] * env
        y[:n] += noise_amt * nz * (np.std(y[:n]) / (np.std(nz) + 1e-12))
    return y


def rattle(rng, sr, count, span, flo, fhi, t60lo, t60hi, decay=0.35, click=0.2, amp_floor=0.25):
    """A burst of small hits (count of them over span seconds, density and loudness decaying)."""
    out = np.zeros(int((span + t60hi * 1.2 + 0.05) * sr))
    times = np.sort(span * rng.random(count) ** 1.6)
    for tt in times:
        k = knock(rng, sr, flo, fhi, 5, t60lo, t60hi, click=click)
        g = max(amp_floor, math.exp(-tt / max(1e-3, decay))) * rng.uniform(0.4, 1.0)
        place(out, k, int(tt * sr), gain=g)
    return out


def formant_gain(times, freqs, tracks, widths=(80, 110, 160), gains=(1.0, 0.6, 0.35), floor=0.02):
    """Gain matrix for tv_filter: a sum of resonances whose centres follow tracks [F1(t), F2(t), F3(t)] (functions)."""
    F = freqs[None, :]
    G = np.zeros((len(times), len(freqs)))
    for k, tr in enumerate(tracks):
        fc = np.asarray(tr(times))[:, None]
        q = np.maximum(fc / widths[k], 0.7)
        G += gains[k] * peak_gain(F, fc, q)
    return G + floor


def splash(rng, sr, dur=1.0, size=1.0, bright=1.0):
    """Water splash: broadband burst + low whump + droplets (decaying cloud of small bubbles)."""
    n = int(dur * sr)
    out = np.zeros(n + int(0.3 * sr))
    body = noise_burst(rng, sr, dur, 0.004, 0.18 + 0.18 * size, [HP(350), LP(4200 * bright), PEAK(1400, 0.8, 4)], curve=3.0)
    place(out, body, 0, gain=1.0)
    whump = noise_burst(rng, sr, 0.25, 0.003, 0.07 + 0.05 * size, [LP(260)], kind="brown")
    place(out, whump, 0, gain=0.9 * size)
    t = poisson_times(55.0, dur * 0.85, rng)
    t = t[rng.random(len(t)) < np.exp(-t / (0.25 + 0.2 * size))]
    drops = np.zeros(n + int(0.3 * sr))
    bubbles(drops, sr, rng, t, 700, 3200 * bright, amp=1.0)
    place(out, drops, 0, gain=0.35 * np.std(body[: int(0.2 * sr)]) / (np.std(drops) + 1e-9) * 2.0)
    return out


def wash(rng, sr, dur, f_start, f_end, peak=0.15, power=1.0, kind="pink"):
    """A wave washing along a hull: noise whose low-pass cutoff sweeps from f_start to f_end, swelling then decaying."""
    n = int(dur * sr)
    src = pink(n, rng, sr) if kind == "pink" else white(n, rng)

    def gain(times, freqs):
        x = np.clip(times / dur, 0, 1)[:, None]
        fc = f_start * (f_end / f_start) ** x
        return 1.0 / np.sqrt(1.0 + (freqs[None, :] / fc) ** 4) * np.minimum(1.0, freqs[None, :] / 90.0)

    y = tv_filter(src, gain, sr)
    return y * swell(n, peak, power)


def sweep_tone(sr, f_of_t, amp, harmonics=None, phase0=0.0):
    """Oscillator following an instantaneous frequency array; optional harmonic amplitudes."""
    ph = TWO_PI * np.cumsum(f_of_t) / sr + phase0
    if harmonics is None:
        return amp * np.sin(ph)
    y = np.zeros_like(ph)
    nyq = sr * 0.47
    for h, a in enumerate(harmonics, start=1):
        mask = (f_of_t * h) < nyq
        y += a * np.sin(h * ph) * mask
    return amp * y
