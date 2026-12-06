#!/usr/bin/env python3
"""Look at the vehicle sounds without listening to them (1.42.0).

Usage:  python3 tools/audio/analyze.py OUT_DIR [--wav WAV_DIR]

Decodes every Ogg file referenced by the "vehicle.*" events of sounds.json (ffmpeg), then writes into OUT_DIR:

  planche_<family>.png   one row per event, one tile per variant: waveform envelope + log-frequency spectrogram on an
                         ABSOLUTE dBFS scale (tiles compare with each other); loops are shown around their seam (the
                         last 1.5 s, a white tick, then the first 1.5 s), so a click or a jump would show as a vertical
                         line in the spectrogram
  sons.tsv / sons.md     per file: duration, rate, channels, size, peak, RMS, loudest-100-ms RMS, seam jump ratio
  resume.txt             per family: median levels, and every defect found (exit code 1 when there is one)

Checks: mono, 22050 or 44100 Hz, no clipping (peak < 0.995), loops seamless after decoding (the jump across the seam is
no larger than the signal's own 99.9th-percentile sample-to-sample step), decoded length equal to the WAV's (with
--wav), level spread between families (loudest-100-ms RMS of one-shots, RMS of loops).
"""
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.path.join(ROOT, "src", "main", "resources", "assets", "medievalships")

LOOPS = set()
LUT_KEYS = [(0.0, (0, 0, 4)), (0.25, (60, 12, 100)), (0.5, (160, 40, 100)), (0.7, (230, 95, 40)), (0.85, (250, 170, 20)),
            (1.0, (252, 255, 164))]


def lut():
    xs = np.linspace(0, 1, 256)
    out = np.zeros((256, 3))
    for c in range(3):
        out[:, c] = np.interp(xs, [k[0] for k in LUT_KEYS], [k[1][c] for k in LUT_KEYS])
    return out.astype(np.uint8)


LUT = lut()


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                        "stream=channels,sample_rate,codec_name,duration_ts", "-of", "json", path],
                       capture_output=True, text=True, check=True)
    s = json.loads(r.stdout)["streams"][0]
    return int(s["channels"]), int(s["sample_rate"]), s["codec_name"], int(s.get("duration_ts", -1))


def decode(path, sr):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4").astype(float)


def short_term_max_rms(x, sr, win=0.1):
    w = max(1, int(win * sr))
    if len(x) <= w:
        return float(np.sqrt(np.mean(x * x)))
    c = np.concatenate([[0.0], np.cumsum(x * x)])
    return float(np.sqrt(np.max((c[w:] - c[:-w]) / w)))


def dbfs(v):
    return 20 * np.log10(max(v, 1e-9))


def spectral_shape(x, sr):
    """Spectral centroid (Hz) and share of the energy above 4 kHz (%)."""
    X = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / sr)
    e = np.sum(X) + 1e-12
    return float(np.sum(f * X) / e), float(100.0 * np.sum(X[f > 4000]) / e)


def seam_ratio(x):
    d = np.abs(np.diff(x))
    typical = np.percentile(d, 99.9) + 1e-9
    return float(abs(x[0] - x[-1]) / typical)


def spectrogram(x, sr, width, height=96, fmin=40.0):
    nfft = 1024 if sr > 30000 else 512
    hop = max(1, (len(x) - nfft) // max(1, width - 1)) if len(x) > nfft else 1
    win = np.hanning(nfft)
    pad = np.concatenate([x, np.zeros(nfft)])
    cols = []
    for i in range(width):
        a = min(i * hop, len(pad) - nfft)
        cols.append(np.abs(np.fft.rfft(pad[a:a + nfft] * win)) / (nfft / 4))
    S = np.array(cols).T
    freqs = np.fft.rfftfreq(nfft, 1.0 / sr)
    fmax = sr / 2
    rows = np.exp(np.linspace(np.log(fmax), np.log(fmin), height))
    img = np.zeros((height, width))
    for j, f in enumerate(rows):
        k = np.searchsorted(freqs, f)
        k = min(max(k, 1), len(freqs) - 1)
        img[j] = S[k]
    db = 20 * np.log10(img + 1e-9)
    v = np.clip((db + 85.0) / 70.0, 0, 1)
    return LUT[(v * 255).astype(int)]


def envelope_strip(x, width, height=28):
    out = np.zeros((height, width, 3), np.uint8) + np.array([18, 22, 30], np.uint8)
    n = len(x)
    for i in range(width):
        a, b = int(i * n / width), max(int(i * n / width) + 1, int((i + 1) * n / width))
        seg = x[a:b]
        pk = np.max(np.abs(seg)) if len(seg) else 0
        r = np.sqrt(np.mean(seg * seg)) if len(seg) else 0
        hp = int(min(1.0, pk) * (height // 2 - 1))
        hr = int(min(1.0, r) * (height // 2 - 1))
        c = height // 2
        out[c - hp: c + hp + 1, i] = (90, 140, 200)
        out[c - hr: c + hr + 1, i] = (190, 220, 255)
        if pk >= 0.995:
            out[:, i] = (255, 40, 40)
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    out_dir = sys.argv[1]
    wav_dir = sys.argv[sys.argv.index("--wav") + 1] if "--wav" in sys.argv else None
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(ASSETS, "sounds.json"), encoding="utf-8") as f:
        sounds = json.load(f)
    # which events are loops: the generator's registry says so (a loop is not always named *_loop: lantern.flame)
    sys.path.insert(0, HERE)
    from vehicle_sounds import EVENTS
    global LOOPS
    LOOPS = {n for n, e in EVENTS.items() if e["loop"]}
    defects = []
    rows = []
    fams = {}
    font = ImageFont.load_default()
    for ev in sorted(k for k in sounds if k.startswith("vehicle.")):
        fam = ev.split(".")[1]
        files = [s["name"] if isinstance(s, dict) else s for s in sounds[ev]["sounds"]
                 if not (isinstance(s, dict) and s.get("type") == "event")]
        tiles = []
        for rid in files:
            ns, p = rid.split(":", 1)
            path = os.path.join(ROOT, "src", "main", "resources", "assets", ns, "sounds", p + ".ogg")
            if not os.path.exists(path):
                defects.append("%s: missing file %s" % (ev, path))
                continue
            ch, sr, codec, nts = probe(path)
            x = decode(path, sr)
            loop = ev[len("vehicle."):] in LOOPS or ev.endswith("_loop")
            peak = float(np.max(np.abs(x)))
            r = float(np.sqrt(np.mean(x * x)))
            st = short_term_max_rms(x, sr)
            seam = seam_ratio(x) if loop else float("nan")
            size = os.path.getsize(path)
            name = os.path.basename(p)
            cen, hf = spectral_shape(x, sr)
            if ch != 1:
                defects.append("%s: %d channels (mono expected)" % (name, ch))
            if codec != "vorbis":
                defects.append("%s: codec %s" % (name, codec))
            if sr not in (22050, 44100):
                defects.append("%s: %d Hz" % (name, sr))
            if peak >= 0.995:
                defects.append("%s: clipping (peak %.3f)" % (name, peak))
            if loop and seam > 1.0:
                defects.append("%s: loop seam jump %.2f x the 99.9th percentile step" % (name, seam))
            if wav_dir:
                wp = os.path.join(wav_dir, "%s_%s.wav" % (ev[len("vehicle."):], name.rsplit("_", 1)[1]))
                if os.path.exists(wp):
                    import wave
                    with wave.open(wp) as w:
                        nw = w.getnframes()
                    # the Ogg granule (container length) must be exact; ffmpeg's decoder ignores the end trimming
                    # of a final short block, so a one-shot may decode up to one block of silence longer or
                    # shorter (its padded tail); a loop must decode to exactly its length (seamless repeat)
                    if nts != nw:
                        defects.append("%s: container length %d samples, wav %d" % (name, nts, nw))
                    if (loop and len(x) != nw) or abs(len(x) - nw) > 1024:
                        defects.append("%s: decoded %d samples, wav %d" % (name, len(x), nw))
            rows.append((fam, ev, name, len(x) / sr, sr, ch, size, dbfs(peak), dbfs(r), dbfs(st), seam, loop, cen, hf))
            fams.setdefault(fam, []).append(rows[-1])
            if loop:
                k = int(1.5 * sr)
                view = np.concatenate([x[-k:], x[:k]])
                w = 270
            else:
                view = x
                w = int(min(3.0, max(0.4, len(x) / sr)) * 90)
            sp = spectrogram(view, sr, w)
            env = envelope_strip(view, w)
            tile = np.concatenate([env, sp], axis=0)
            if loop:
                tile[:, w // 2] = (255, 255, 255)
            tiles.append((name, tile, dbfs(peak), dbfs(st if not loop else r)))
        fams.setdefault(fam, [])
        if tiles:
            sheet = os.path.join(out_dir, "planche_%s.png" % fam)
            entry = (ev, tiles)
            fams.setdefault("_tiles_" + fam, []).append(entry)
    for fam in sorted(k for k in fams if k.startswith("_tiles_")):
        entries = fams[fam]
        label_w = 190
        row_h = 28 + 96 + 16
        width = label_w + max(sum(t[1].shape[1] + 6 for t in tiles) for _, tiles in entries)
        img = Image.new("RGB", (width, row_h * len(entries) + 8), (10, 12, 18))
        d = ImageDraw.Draw(img)
        y = 4
        for ev, tiles in entries:
            d.text((6, y + 40), ev[len("vehicle."):], fill=(230, 230, 230), font=font)
            x0 = label_w
            for name, tile, pk, lv in tiles:
                img.paste(Image.fromarray(tile), (x0, y))
                d.text((x0 + 2, y + 124), "%s  pk %.1f  lv %.1f" % (name.rsplit("_", 1)[1], pk, lv), fill=(200, 200, 200), font=font)
                x0 += tile.shape[1] + 6
            y += row_h
        img.save(os.path.join(out_dir, "planche_%s.png" % fam[len("_tiles_"):]))
    with open(os.path.join(out_dir, "sons.tsv"), "w", encoding="utf-8") as f:
        f.write("famille\tevenement\tfichier\tduree_s\thz\tcanaux\toctets\tcrete_dbfs\trms_dbfs\trms100ms_dbfs\traccord"
                "\tcentroide_hz\taigus_pct\n")
        for r in rows:
            f.write("%s\t%s\t%s\t%.3f\t%d\t%d\t%d\t%.1f\t%.1f\t%.1f\t%s\t%.0f\t%.1f\n" % (
                r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8], r[9], "" if not r[11] else "%.2f" % r[10], r[12], r[13]))
    lines = []
    total = sum(r[6] for r in rows)
    lines.append("%d fichiers, %.2f Mo, %d événements" % (len(rows), total / 1048576.0, len({r[1] for r in rows})))
    shot_levels, loop_levels = {}, {}
    for r in rows:
        (loop_levels if r[11] else shot_levels).setdefault(r[0], []).append(r[8] if r[11] else r[9])
    lines.append("niveau médian par famille (one-shots: RMS des 100 ms les plus fortes ; boucles: RMS global), dBFS")
    for fam in sorted(set(shot_levels) | set(loop_levels)):
        s = shot_levels.get(fam)
        lp = loop_levels.get(fam)
        lines.append("  %-9s  ponctuels %s   boucles %s" % (fam, "%6.1f" % np.median(s) if s else "     -",
                                                          "%6.1f" % np.median(lp) if lp else "     -"))
    pk = max(r[7] for r in rows)
    lines.append("crête maximale %.2f dBFS ; raccord de boucle le pire %.2f" % (pk, max([r[10] for r in rows if r[11]] or [0])))
    lines.append("défauts : %d" % len(defects))
    lines.extend("  " + d for d in defects)
    with open(os.path.join(out_dir, "resume.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(1 if defects else 0)


if __name__ == "__main__":
    main()
