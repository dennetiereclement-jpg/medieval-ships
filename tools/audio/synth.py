#!/usr/bin/env python3
"""Small procedural-audio toolkit (numpy only: no scipy) for the vehicle sounds of Medieval Ships (1.42.0).

Everything here is deterministic for a given numpy Generator: the build script seeds one per (event, variant).

Building blocks
---------------
* coloured noise (white / pink / brown) shaped in the frequency domain: PERIODIC by construction (a loop of it
  never clicks at the seam);
* RBJ "cookbook" biquads (low/high/band-pass, peak, shelves) applied through their exact frequency response on an FFT
  grid: linear (zero-padded, the IIR tail is kept) or circular (for loops: the filtered loop stays periodic);
* a time-varying magnitude filter (STFT overlap-add, Hann windows), circular for loops: moving formants, wind
  whistles, sweeping washes;
* modal resonators (sums of exponentially damped sinusoids) and FFT convolution: wood, metal, glass, stone bodies;
* comb filters, a synthetic reverberation (noise impulse response with frequency-dependent decay);
* Minnaert / van den Doel bubbles (rising-pitch damped sinusoids) for every water sound;
* a stick-slip friction exciter (pulse train whose rate glides, with jitter) for every creak and squeak;
* periodic smooth random modulators (sums of harmonics of 1/L), event placement with wrap-around (loops);
* envelopes, a look-ahead peak limiter (vectorised, provably below its threshold), loudness measurements.
"""
import hashlib
import math
import wave

import numpy as np

TWO_PI = 2.0 * math.pi


# ---------------------------------------------------------------------------------------------------------- seeds

def seed_for(*parts):
    """A stable 64-bit seed from text parts (Python's hash() is salted per process: never used)."""
    h = hashlib.sha256("/".join(str(p) for p in parts).encode("utf-8")).digest()
    return int.from_bytes(h[:8], "little")


def loop_len(seconds, sr, block=1024):
    """Sample count of a loop close to `seconds`, a multiple of `block` (the STFT hop divides it)."""
    return max(block, int(round(seconds * sr / block)) * block)


def harmonic(freq, n, sr):
    """Nearest frequency with a whole number of periods in a loop of n samples (so the loop is periodic)."""
    base = sr / n
    return max(1, int(round(freq / base))) * base


# ---------------------------------------------------------------------------------------------------------- noise

def colored_noise(n, rng, slope_db_oct=0.0, sr=22050, fmin=20.0):
    """Gaussian noise of n samples whose spectrum falls by `slope_db_oct` dB per octave (0 white, -3 pink, -6 brown).

    Built in the frequency domain: the result is periodic over n samples (seamless loop). Unit standard deviation."""
    nb = n // 2 + 1
    spec = rng.standard_normal(nb) + 1j * rng.standard_normal(nb)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    g = (np.maximum(f, fmin) / 1000.0) ** (slope_db_oct / 6.0206)
    spec *= g
    spec[0] = 0.0
    x = np.fft.irfft(spec, n)
    s = np.std(x)
    return x / s if s > 0 else x


def white(n, rng):
    return rng.standard_normal(n)


def pink(n, rng, sr=22050):
    return colored_noise(n, rng, -3.0, sr)


def brown(n, rng, sr=22050):
    return colored_noise(n, rng, -6.0, sr)


# ---------------------------------------------------------------------------------------------------------- biquads

def LP(f, q=0.7071):
    return ("lp", f, q, 0.0)


def HP(f, q=0.7071):
    return ("hp", f, q, 0.0)


def BP(f, q=1.0):
    return ("bp", f, q, 0.0)


def PEAK(f, q, gain_db):
    return ("peak", f, q, gain_db)


def LS(f, gain_db, q=0.7071):
    return ("ls", f, q, gain_db)


def HS(f, gain_db, q=0.7071):
    return ("hs", f, q, gain_db)


def LP4(f):
    """4th-order Butterworth low-pass as two biquads."""
    return [LP(f, 0.5412), LP(f, 1.3066)]


def HP4(f):
    return [HP(f, 0.5412), HP(f, 1.3066)]


def _rbj(kind, f0, q, gain_db, sr):
    f0 = min(max(float(f0), 1.0), sr * 0.49)
    w0 = TWO_PI * f0 / sr
    c, s = math.cos(w0), math.sin(w0)
    alpha = s / (2.0 * q)
    A = 10.0 ** (gain_db / 40.0)
    if kind == "lp":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
        a = [1 + alpha, -2 * c, 1 - alpha]
    elif kind == "hp":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
        a = [1 + alpha, -2 * c, 1 - alpha]
    elif kind == "bp":
        b = [alpha, 0.0, -alpha]
        a = [1 + alpha, -2 * c, 1 - alpha]
    elif kind == "peak":
        b = [1 + alpha * A, -2 * c, 1 - alpha * A]
        a = [1 + alpha / A, -2 * c, 1 - alpha / A]
    elif kind == "ls":
        sq = 2 * math.sqrt(A) * alpha
        b = [A * ((A + 1) - (A - 1) * c + sq), 2 * A * ((A - 1) - (A + 1) * c), A * ((A + 1) - (A - 1) * c - sq)]
        a = [(A + 1) + (A - 1) * c + sq, -2 * ((A - 1) + (A + 1) * c), (A + 1) + (A - 1) * c - sq]
    elif kind == "hs":
        sq = 2 * math.sqrt(A) * alpha
        b = [A * ((A + 1) + (A - 1) * c + sq), -2 * A * ((A - 1) + (A + 1) * c), A * ((A + 1) + (A - 1) * c - sq)]
        a = [(A + 1) - (A - 1) * c + sq, 2 * ((A - 1) - (A + 1) * c), (A + 1) - (A - 1) * c - sq]
    else:
        raise ValueError(kind)
    return [v / a[0] for v in b], [v / a[0] for v in a]


def _flatten(filters):
    out = []
    for f in filters:
        if isinstance(f, list):
            out.extend(_flatten(f))
        else:
            out.append(f)
    return out


def response(filters, freqs, sr):
    """Complex frequency response of a cascade of biquads at the given frequencies (Hz)."""
    z1 = np.exp(-1j * TWO_PI * np.asarray(freqs) / sr)
    z2 = z1 * z1
    h = np.ones_like(z1)
    for kind, f0, q, g in _flatten(filters):
        b, a = _rbj(kind, f0, q, g, sr)
        h *= (b[0] + b[1] * z1 + b[2] * z2) / (a[0] + a[1] * z1 + a[2] * z2)
    return h


def _nfft(n):
    return 1 << int(math.ceil(math.log2(max(2, n))))


def filt(x, filters, sr, circular=False, tail=0.0):
    """Apply a cascade of biquads. Linear (default): zero-padded, returns len(x) + tail seconds. Circular: same length,
    the response wraps around (a periodic loop stays periodic)."""
    filters = _flatten(filters)
    if not filters:
        return x.copy()
    n = len(x)
    if circular:
        X = np.fft.rfft(x)
        return np.fft.irfft(X * response(filters, np.fft.rfftfreq(n, 1.0 / sr), sr), n)
    extra = int(tail * sr)
    N = _nfft(n + extra + int(0.35 * sr))
    X = np.fft.rfft(x, N)
    y = np.fft.irfft(X * response(filters, np.fft.rfftfreq(N, 1.0 / sr), sr), N)
    return y[: n + extra]


def tv_filter(x, gain_fn, sr, nfft=1024, hop=256, circular=False):
    """Time-varying magnitude filter by STFT overlap-add (Hann analysis and synthesis windows).

    gain_fn(times, freqs) -> array [len(times), len(freqs)] of linear gains; times are the frame centres in seconds
    (modulo the loop length when circular)."""
    n = len(x)
    win = 0.5 - 0.5 * np.cos(TWO_PI * np.arange(nfft) / nfft)
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    if circular:
        assert n % hop == 0, "loop length must be a multiple of the hop"
        nfr = n // hop
        idx = (np.arange(nfr)[:, None] * hop + np.arange(nfft)[None, :]) % n
        src = x
        length = n
        times = ((np.arange(nfr) * hop + nfft / 2) % n) / sr
    else:
        pad = nfft
        src = np.concatenate([np.zeros(pad), x, np.zeros(pad + hop)])
        length = len(src)
        nfr = (length - nfft) // hop + 1
        idx = np.arange(nfr)[:, None] * hop + np.arange(nfft)[None, :]
        times = (np.arange(nfr) * hop + nfft / 2 - pad) / sr
    frames = src[idx] * win
    G = np.asarray(gain_fn(times, freqs), dtype=float)
    Y = np.fft.irfft(np.fft.rfft(frames, axis=1) * G, nfft, axis=1) * win
    out = np.zeros(length)
    wsum = np.zeros(length)
    np.add.at(out, idx, Y)
    np.add.at(wsum, idx, np.broadcast_to(win * win, Y.shape))
    out /= np.maximum(wsum, 1e-6)
    if circular:
        return out
    return out[nfft: nfft + n]


def peak_gain(freqs, f0, q, gain=1.0):
    """Magnitude of a resonance (2nd-order band-pass shape, unit peak) at freqs, centre f0 (scalar or column)."""
    f = np.maximum(freqs, 1.0)
    r = f / np.maximum(f0, 1.0)
    return gain / np.sqrt(1.0 + (q * (r - 1.0 / r)) ** 2)


# ---------------------------------------------------------------------------------------------------------- convolution

def fftconv(a, b):
    n = len(a) + len(b) - 1
    N = _nfft(n)
    return np.fft.irfft(np.fft.rfft(a, N) * np.fft.rfft(b, N), N)[:n]


def cconv(x, ir):
    """Circular convolution (x periodic): the result has len(x) samples and is periodic."""
    n = len(x)
    if len(ir) > n:
        ir = ir[:n]
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir, n), n)


def modal_ir(freqs, t60, amps, dur, sr, rng=None, phases=None):
    """Impulse response of a bank of modes: sum a_i * exp(-6.91 t / T60_i) * sin(2 pi f_i t + phi_i)."""
    freqs = np.atleast_1d(np.asarray(freqs, float))
    t60 = np.broadcast_to(np.asarray(t60, float), freqs.shape)
    amps = np.broadcast_to(np.asarray(amps, float), freqs.shape)
    keep = freqs < sr * 0.47
    freqs, t60, amps = freqs[keep], t60[keep], amps[keep]
    n = int(dur * sr)
    t = np.arange(n) / sr
    if phases is None:
        phases = rng.uniform(0, TWO_PI, len(freqs)) if rng is not None else np.zeros(len(freqs))
    else:
        phases = np.asarray(phases)[keep]
    out = np.zeros(n)
    for i in range(0, len(freqs), 16):
        f = freqs[i:i + 16, None]
        out += (amps[i:i + 16, None] * np.exp(-6.9078 * t[None, :] / t60[i:i + 16, None])
                * np.sin(TWO_PI * f * t[None, :] + phases[i:i + 16, None])).sum(0)
    return out


def comb_ir(delay_s, feedback, dur, sr):
    """Impulse response of a feedback comb filter (delta, then echoes every delay with gain feedback^k)."""
    n = int(dur * sr)
    ir = np.zeros(n)
    d = max(1, int(round(delay_s * sr)))
    k = np.arange(0, n, d)
    ir[k] = feedback ** np.arange(len(k))
    return ir


def reverb_ir(rt60, sr, rng, predelay=0.012, bright=1.0, dur=None):
    """Synthetic room / hull / cavern response: noise with frequency-dependent exponential decay, unit energy."""
    dur = dur or rt60 * 1.1
    n = int(dur * sr)
    t = np.arange(n) / sr
    noise = rng.standard_normal(n)
    low = filt(noise, [LP(400)], sr)[:n] * np.exp(-6.9078 * t / (rt60 * 1.25))
    mid = filt(noise, [HP(400), LP(3000)], sr)[:n] * np.exp(-6.9078 * t / rt60)
    high = filt(noise, [HP(3000)], sr)[:n] * np.exp(-6.9078 * t / max(0.05, rt60 * 0.5 * bright)) * 0.6 * bright
    ir = low + mid + high
    ir[: int(predelay * sr)] = 0.0
    fade = np.minimum(1.0, (n - np.arange(n)) / (0.05 * sr))
    ir *= fade
    return ir / math.sqrt(np.sum(ir * ir) + 1e-12)


def add_reverb(x, ir, wet, dry=1.0, circular=False):
    if circular:
        return dry * x + wet * cconv(x, ir)
    y = fftconv(x, ir) * wet
    y[: len(x)] += dry * x
    return y


# ---------------------------------------------------------------------------------------------------------- events

def place(out, sig, pos=0, circular=False, gain=1.0):
    """Add sig into out starting at sample pos (wrapping around when circular, clipped otherwise)."""
    n = len(out)
    pos = int(pos)
    m = len(sig)
    if circular:
        pos %= n
        while m > 0:
            k = min(m, n - pos)
            out[pos:pos + k] += gain * sig[len(sig) - m: len(sig) - m + k]
            m -= k
            pos = 0
    else:
        if pos >= n or pos + m <= 0:
            return
        a = max(0, -pos)
        b = min(m, n - pos)
        out[pos + a: pos + b] += gain * sig[a:b]


def poisson_times(rate, dur, rng, min_gap=0.0):
    """Event times (s) of a Poisson process of `rate` per second over dur, with an optional refractory gap."""
    times = []
    t = rng.exponential(1.0 / rate) if rate > 0 else dur
    while t < dur:
        times.append(t)
        t += min_gap + rng.exponential(1.0 / rate)
    return np.array(times)


def bubble(f0, sr, amp=1.0, sigma=0.35, dur=None, rng=None):
    """A single bubble (van den Doel): a sine whose pitch rises while it decays; damping from the Minnaert model."""
    d = 0.13 * f0 + 0.0072 * f0 ** 1.5
    dur = dur or min(0.3, 7.0 / d)
    t = np.arange(max(8, int(dur * sr))) / sr
    f = f0 * (1.0 + sigma * d * t)
    ph = TWO_PI * np.cumsum(f) / sr
    att = np.minimum(1.0, t / 0.0006)
    return amp * np.sin(ph) * np.exp(-d * t) * att


def bubbles(out, sr, rng, times, fmin, fmax, amp=1.0, sigma=(0.1, 0.6), circular=False, amp_jitter=0.6):
    """Scatter bubbles at the given times (s), log-uniform frequencies, random amplitudes."""
    for tt in times:
        f0 = math.exp(rng.uniform(math.log(fmin), math.log(fmax)))
        a = amp * (1.0 - amp_jitter * rng.random()) * (600.0 / f0) ** 0.35
        place(out, bubble(f0, sr, a, rng.uniform(*sigma)), int(tt * sr), circular)


def stick_slip(n, sr, rng, rate, amp, jitter=0.12, amp_jitter=0.35, width=0):
    """Friction excitation: one impulse per period of an instantaneous rate (Hz, array or scalar), with timing and
    amplitude jitter. amp: array (envelope) or scalar. width > 0 smears each impulse over a few samples."""
    rate = np.broadcast_to(np.asarray(rate, float), (n,))
    amp = np.broadcast_to(np.asarray(amp, float), (n,))
    phase = np.cumsum(rate) / sr
    k = np.floor(phase)
    idx = np.nonzero(np.diff(k) > 0)[0] + 1
    exc = np.zeros(n)
    if len(idx) == 0:
        return exc
    per = sr / np.maximum(rate[idx], 1.0)
    pos = idx + (rng.standard_normal(len(idx)) * jitter * per).astype(int)
    pos = np.clip(pos, 0, n - 1)
    a = amp[pos] * np.clip(1.0 + amp_jitter * rng.standard_normal(len(pos)), 0.15, 2.5)
    np.add.at(exc, pos, a)
    if width > 0:
        ker = np.exp(-np.arange(width * 3) / max(1, width)) * rng.uniform(0.5, 1.0, width * 3)
        exc = np.convolve(exc, ker)[:n]
    return exc


# ---------------------------------------------------------------------------------------------------------- modulators

def periodic_lfo(n, sr, rng, fmax=1.0, fmin=None, slope=1.0):
    """Smooth periodic random modulator over n samples: harmonics k/L (L = n/sr) up to fmax Hz, amplitude ~ 1/k^slope.
    Zero mean, peak about 1."""
    L = n / sr
    kmin = max(1, int(round((fmin or 1.0 / L) * L)))
    kmax = max(kmin, int(round(fmax * L)))
    t = np.arange(n) / n
    out = np.zeros(n)
    for k in range(kmin, kmax + 1):
        out += rng.standard_normal() / (k ** slope) * np.sin(TWO_PI * k * t + rng.uniform(0, TWO_PI))
    m = np.max(np.abs(out))
    return out / m if m > 0 else out


def smooth_random(n, sr, rng, rate_hz):
    """Smooth (non periodic) random curve in [-1, 1] with control points every 1/rate_hz seconds (cosine interp)."""
    npts = max(2, int(n / sr * rate_hz) + 2)
    pts = rng.uniform(-1, 1, npts)
    x = np.linspace(0, npts - 1, n)
    i = np.floor(x).astype(int)
    i = np.minimum(i, npts - 2)
    fr = x - i
    w = 0.5 - 0.5 * np.cos(np.pi * fr)
    return pts[i] * (1 - w) + pts[i + 1] * w


def envelope(t, pts):
    """Piecewise-linear envelope through (time, value) points."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return np.interp(t, xs, ys)


def ad_env(n, sr, attack, decay, curve=4.0, hold=0.0):
    """Attack (raised cosine) / hold / exponential-ish decay envelope of n samples."""
    t = np.arange(n) / sr
    a = np.where(t < attack, 0.5 - 0.5 * np.cos(np.pi * np.minimum(t / max(attack, 1e-6), 1.0)), 1.0)
    td = np.maximum(0.0, t - attack - hold)
    d = np.exp(-curve * td / max(decay, 1e-6))
    return a * d


def swell(n, peak=0.4, power=1.5):
    """Smooth bump over n samples, maximum at fraction `peak`, zero at both ends."""
    x = np.linspace(0.0, 1.0, n)
    left = np.sin(0.5 * np.pi * np.clip(x / peak, 0, 1))
    right = np.cos(0.5 * np.pi * np.clip((x - peak) / (1 - peak), 0, 1))
    return (np.where(x < peak, left, right)) ** power


def fade_edges(x, sr, fin=0.002, fout=0.02):
    y = x.copy()
    a = max(1, int(fin * sr))
    b = max(1, int(fout * sr))
    y[:a] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    y[-b:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(b) / b)
    return y


def trim_tail(x, sr, floor_db=-60.0, keep=0.03):
    """Cut the inaudible end of a one-shot (below floor_db of its peak), keeping `keep` seconds of margin."""
    p = np.max(np.abs(x)) + 1e-12
    thr = p * 10 ** (floor_db / 20)
    idx = np.nonzero(np.abs(x) > thr)[0]
    if len(idx) == 0:
        return x[: int(0.05 * sr)]
    end = min(len(x), idx[-1] + int(keep * sr))
    return x[:end]


# ---------------------------------------------------------------------------------------------------------- levels

def db(x):
    return 20.0 * math.log10(max(x, 1e-12))


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x, float) ** 2)))


def short_term_max_rms(x, sr, win=0.1):
    """Loudest RMS over a sliding window of `win` seconds (the level of a one-shot as heard at its strongest)."""
    w = max(1, int(win * sr))
    if len(x) <= w:
        return rms(x)
    c = np.concatenate([[0.0], np.cumsum(np.asarray(x, float) ** 2)])
    e = (c[w:] - c[:-w]) / w
    return float(np.sqrt(np.max(e)))


def limiter(x, sr, thr=0.89, look=0.004, circular=False):
    """Look-ahead peak limiter: gain from a running maximum, smoothed by a moving average over the same window, so
    every output sample stays below thr. Circular: the loop stays seamless."""
    a = np.abs(x)
    if a.max() <= thr:
        return x
    w = max(1, int(look * sr))
    if circular:
        pad = np.concatenate([a[-w:], a, a[:w]])
    else:
        pad = np.concatenate([np.zeros(w), a, np.zeros(w)])
    from numpy.lib.stride_tricks import sliding_window_view
    m = sliding_window_view(pad, 2 * w + 1).max(axis=1)
    g = np.minimum(1.0, thr / np.maximum(m, 1e-12))
    if circular:
        gp = np.concatenate([g[-w:], g, g[:w]])
    else:
        gp = np.concatenate([np.ones(w), g, np.ones(w)])
    c = np.concatenate([[0.0], np.cumsum(gp)])
    gs = (c[2 * w + 1:] - c[: -(2 * w + 1)]) / (2 * w + 1)
    return x * gs[: len(x)]


def write_wav(path, x, sr):
    y = np.clip(np.round(np.asarray(x) * 32767.0), -32768, 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(y.tobytes())
