"""Lossless PNG recompression (1.49.0, team O1): smaller files, the very same image.

Each PNG is compressed again (oxipng, level 6, every colour, bit depth and palette reduction off) and written back
only when the result is smaller AND, decoded, gives exactly the same image: the same size, colour type, bit depth and
interlacing (the IHDR chunk byte for byte), the same ancillary chunks, the same pixels (alpha included, and the colour
of the fully transparent pixels too). The game reads them as before (Minecraft's NativeImage keeps the colour type).
Without the oxipng module (pip install pyoxipng), Pillow's optimize is tried instead, under the same checks.

usage:
    python tools/pngopt.py PATH...                 recompress the PNGs of these files or directories in place
    python tools/pngopt.py --dry-run PATH...       tell the gain, write nothing
    python tools/pngopt.py --compare OLD NEW       check that two trees hold the same images, file by file

A generator may call optimize_file(path) right after writing a PNG.
"""
import argparse
import io
import os
import struct
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor

from PIL import Image

try:
    import oxipng
except ImportError:  # Pillow's optimize instead
    oxipng = None

SIGNATURE = b'\x89PNG\r\n\x1a\n'
LEVEL = 6


def chunks(data):
    """The PNG's chunks, (type, payload) in order; raises ValueError on a damaged file."""
    if not data.startswith(SIGNATURE):
        raise ValueError('not a PNG')
    out, pos = [], len(SIGNATURE)
    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError('truncated chunk header')
        length, kind = struct.unpack('>I4s', data[pos:pos + 8])
        payload = data[pos + 8:pos + 8 + length]
        if len(payload) != length or pos + 12 + length > len(data):
            raise ValueError('truncated chunk')
        (crc,) = struct.unpack('>I', data[pos + 8 + length:pos + 12 + length])
        if zlib.crc32(kind + payload) & 0xffffffff != crc:
            raise ValueError('bad CRC in ' + kind.decode('latin-1'))
        out.append((kind, payload))
        pos += 12 + length
        if kind == b'IEND':
            break
    return out


def _header(data):
    """What must not change: the IHDR payload and every chunk other than the image data, in order."""
    return [(k, p) for k, p in chunks(data) if k != b'IDAT']


def _pixels(data):
    with Image.open(io.BytesIO(data)) as im:
        im.load()
        return im.mode, im.size, im.info.get('transparency'), im.tobytes()


def same_image(a, b):
    """True when the two PNGs decode to exactly the same image, with the same header and ancillary chunks."""
    try:
        return _header(a) == _header(b) and _pixels(a) == _pixels(b)
    except Exception:
        return False


def recompress(data, level=LEVEL):
    """A smaller encoding of the very same image, or None."""
    if oxipng is not None:
        out = oxipng.optimize_from_memory(data, level=level, color_type_reduction=False, bit_depth_reduction=False,
                                          palette_reduction=False, grayscale_reduction=False, interlace=None,
                                          optimize_alpha=False)
    else:
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            buf = io.BytesIO()
            im.save(buf, 'PNG', optimize=True)
            out = buf.getvalue()
    if len(out) < len(data) and same_image(data, out):
        return out
    return None


def optimize_file(path, level=LEVEL, dry_run=False):
    """Recompresses one PNG in place when that makes it smaller; (bytes before, bytes after)."""
    with open(path, 'rb') as f:
        data = f.read()
    try:
        out = recompress(data, level)
    except Exception as e:
        print(f'pngopt: {path}: left as it is ({e})', file=sys.stderr)
        return len(data), len(data)
    if out is None:
        return len(data), len(data)
    if not dry_run:
        tmp = path + '.pngopt'
        with open(tmp, 'wb') as f:
            f.write(out)
        os.replace(tmp, path)
    return len(data), len(out)


def pngs(paths):
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for name in sorted(files):
                    if name.lower().endswith('.png'):
                        yield os.path.join(root, name)
        elif p.lower().endswith('.png'):
            yield p


def _job(args):
    path, level, dry_run = args
    return path, optimize_file(path, level, dry_run)


def compare(old_root, new_root):
    """Every PNG of old_root has its twin in new_root with the same image; returns the number of differences."""
    bad = n = before = after = 0
    for path in pngs([old_root]):
        rel = os.path.relpath(path, old_root)
        twin = os.path.join(new_root, rel)
        n += 1
        with open(path, 'rb') as f:
            a = f.read()
        if not os.path.isfile(twin):
            print('missing:', rel)
            bad += 1
            continue
        with open(twin, 'rb') as f:
            b = f.read()
        before += len(a)
        after += len(b)
        if not same_image(a, b):
            print('DIFFERENT:', rel)
            bad += 1
    print(f'{n} PNG compared, {bad} different; {before / 1e6:.2f} MB -> {after / 1e6:.2f} MB')
    return bad


def main():
    ap = argparse.ArgumentParser(description='Lossless PNG recompression (the very same image, smaller files).')
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--dry-run', action='store_true', help='tell the gain, write nothing')
    ap.add_argument('--compare', action='store_true', help='check two trees (OLD NEW) hold the same images')
    ap.add_argument('--level', type=int, default=LEVEL)
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 1)
    args = ap.parse_args()
    if args.compare:
        if len(args.paths) != 2:
            ap.error('--compare takes OLD and NEW')
        sys.exit(1 if compare(*args.paths) else 0)
    files = list(pngs(args.paths))
    before = after = changed = 0
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        for path, (b, a) in ex.map(_job, [(f, args.level, args.dry_run) for f in files], chunksize=4):
            before += b
            after += a
            changed += a < b
    what = 'could be made smaller' if args.dry_run else 'made smaller'
    print(f'pngopt ({"oxipng" if oxipng else "Pillow"}): {len(files)} PNG, {changed} {what}; '
          f'{before / 1e6:.2f} MB -> {after / 1e6:.2f} MB ({100.0 * (before - after) / max(1, before):.1f} % less)')


if __name__ == '__main__':
    main()
