#!/usr/bin/env python3
"""Writes the registry files of the functional war tents (1.41.0, « tentes de guerre »), the extension of
write_bataille_registry.py (whose helpers it reuses) for the 312 ids of their own list.

The list is the fixed one of src/main/java/fr/medievalships/core/TenteTypes.java (kept in step by the JUnit test TentesTest):
8 types x 3 states x 13 variants, id ``bataille_tente_<type>_<etat>_<variante>``, in the order of the tab (each type, its
three states, each in its 13 variants: the six cloth colours, then faction1 ... faction7). For each id:

* ``blockstates/<id>.json``: the four facings on the invisible block model ``block/bataille`` (shared with the decorations);
* ``items/<id>.json`` and ``models/item/<id>.json``: the item drawn from its icon ``textures/item/<id>.png`` (painted by the
  tents' model generators);
* the names in ``lang/fr_fr.json`` and ``lang/en_us.json``: « Tente médicale endommagée (bleu sombre) », "Damaged Medical
  Tent (Dark Blue)"; for the faction slots the GENERIC names « Faction 1 » ... (a resource pack renames the factions through
  its own lang file: the keys ``medievalships.faction.faction<n>``; the faction tents' items show
  ``block.medievalships.bataille_tente_<type>_<etat>_faction`` with the faction's name as ``%s``);
* the ids in the block tags ``minecraft:dragon_immune`` and ``minecraft:wither_immune``.

It also writes the default faction palette ``bataille/factions.json`` (the seven GENERIC slots of the brief) and the seven
GENERIC placeholder coats of arms ``textures/faction/faction<n>.png`` (32 x 32: cross, chevron, star, tower, sun, wave,
crown, in the slot's secondary colour edged with its trim colour, on a transparent background). Never any real faction,
city or server name: the user's come from his own resource pack.

Run from anywhere: ``python3 tools/bataille/write_bataille_tentes_registry.py``. Idempotent.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import write_bataille_registry as reg  # noqa: E402

ASSETS = reg.ASSETS

# (key, French, English) in the order of the tab; the same as TenteTypes.Kind
KINDS = [
    ('commandement', 'tente de commandement', 'Command Tent'),
    ('medicale', 'tente médicale', 'Medical Tent'),
    ('ravitaillement', 'tente de ravitaillement', 'Supply Tent'),
    ('forge', 'tente de forge', 'Forge Tent'),
    ('soldats', 'tente des soldats', "Soldiers' Tent"),
    ('arsenal', "grande tente d'arsenal", 'Great Armoury Tent'),
    ('cuisine', 'tente de cuisine', 'Kitchen Tent'),
    ('officier', "grande tente d'officier", "Great Officer's Tent"),
]
# (key, French, English); the same as TenteTypes.State
STATES = [
    ('intacte', 'intacte', 'Intact'),
    ('endommagee', 'endommagée', 'Damaged'),
    ('detruite', 'détruite', 'Destroyed'),
]
FACTIONS = 7
# the GENERIC palettes of the brief (main, secondary, trim) and the placeholder blason of each slot
PALETTES = [
    ('#8b1a1a', '#e8d9a8', '#d4a017', 'croix'),
    ('#1d3b6e', '#c9ced6', '#c0c0c0', 'chevron'),
    ('#2f5d2a', '#e0d7b5', '#b8860b', 'etoile'),
    ('#4a2a5e', '#d8c8e0', '#d4a017', 'tour'),
    ('#6b4a1e', '#e9d8a6', '#8b0000', 'soleil'),
    ('#0f4c5c', '#e6e1cf', '#d4a017', 'vague'),
    ('#2b2b2b', '#b33a3a', '#d4a017', 'couronne'),
]


def variants():
    """(suffix, French label, English label) of the 13 variants: the six colours, then the faction slots (generic names)."""
    for suffix, fr, en in reg.COLORS:
        yield suffix, fr, en
    for n in range(1, FACTIONS + 1):
        yield 'faction%d' % n, 'Faction %d' % n, 'Faction %d' % n


def ids():
    """(id, French name, English name) of the 312, in the order of the tab."""
    for key, kfr, ken in KINDS:
        for skey, sfr, sen in STATES:
            for vsuf, vfr, ven in variants():
                fr = '%s %s (%s)' % (kfr, sfr, vfr)
                yield 'bataille_tente_%s_%s_%s' % (key, skey, vsuf), fr[0].upper() + fr[1:], '%s %s (%s)' % (sen, ken, ven)


def patterns():
    """(key, French, English) of the faction tents' name patterns, %s = the faction's name."""
    for key, kfr, ken in KINDS:
        for skey, sfr, sen in STATES:
            fr = '%s %s (%%s)' % (kfr, sfr)
            yield 'block.medievalships.bataille_tente_%s_%s_faction' % (key, skey), fr[0].upper() + fr[1:], '%s %s (%%s)' % (sen, ken)


# ---------------------------------------------------------------- the generic blasons (32 x 32, drawn by hand, no font)

def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shape(name, x, y):
    """Is the pixel centre (x, y) in [0, 32) inside the slot's simple shape?"""
    cx, cy = x - 15.5, y - 15.5
    if name == 'croix':
        return (abs(cx) <= 3.5 and abs(cy) <= 12.5) or (abs(cy) <= 3.5 and abs(cx) <= 12.5)
    if name == 'chevron':
        # the heraldic chevron: an inverted V (its point up), 7 thick
        d = abs(cy - abs(cx) * 0.9 + 5)
        return d <= 3.6 and abs(cx) <= 13 and -12 <= cy <= 12
    if name == 'etoile':
        r = math.hypot(cx, cy)
        a = math.atan2(cy, cx) + math.pi / 2
        k = (a % (2 * math.pi / 5)) / (2 * math.pi / 5)
        lim = 5.5 + 7.5 * abs(1 - 2 * k) ** 1.6
        return r <= lim
    if name == 'tour':
        body = abs(cx) <= 7 and -5 <= cy <= 12.5
        merlons = -11 <= cy < -5 and abs(cx) <= 9 and int((cx + 9) // 3.6) % 2 == 0
        door = abs(cx) <= 2.5 and 6 <= cy <= 12.5
        return (body or merlons) and not door
    if name == 'soleil':
        r = math.hypot(cx, cy)
        a = math.atan2(cy, cx)
        rays = r <= 13.5 and (math.cos(a * 8) > 0.55)
        return r <= 7 or (rays and r >= 8.5)
    if name == 'vague':
        for base in (-6, 1, 8):
            yy = base + 3.2 * math.sin(cx / 3.2)
            if abs(cy - yy) <= 1.8 and abs(cx) <= 13.5:
                return True
        return False
    if name == 'couronne':
        band = 4 <= cy <= 10 and abs(cx) <= 11
        spikes = -10 <= cy < 4 and abs(cx) <= 11 and (abs((cx + 11) % 7.33 - 3.67) <= (cy + 10) / 14 * 3.67)
        return band or spikes
    return False


def blason(n):
    """The 32 x 32 RGBA pixels of slot n: the shape in the secondary colour, edged with the trim colour."""
    _, sec, trim, name = PALETTES[n - 1]
    s, t = rgb(sec), rgb(trim)
    inside = [[shape(name, x, y) for x in range(32)] for y in range(32)]
    px = []
    for y in range(32):
        for x in range(32):
            if inside[y][x]:
                edge = any(not (0 <= x + dx < 32 and 0 <= y + dy < 32 and inside[y + dy][x + dx])
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                px.append(t + (255,) if edge else s + (255,))
            else:
                near = any(0 <= x + dx < 32 and 0 <= y + dy < 32 and inside[y + dy][x + dx]
                           for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                px.append(t + (255,) if near else (0, 0, 0, 0))
    return px


def write_png(path, w, h, pixels):
    import struct
    import zlib
    raw = b''.join(b'\x00' + b''.join(bytes(p) for p in pixels[y * w:(y + 1) * w]) for y in range(h))

    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)


def palette_json():
    out = {
        '_comment': 'Palette GÉNÉRIQUE des 7 emplacements de faction des tentes de guerre (Medieval Ships 1.41.0). '
                    'Remplacez ce fichier, les blasons textures/faction/faction<n>.png (32x32) et les noms '
                    '(clés medievalships.faction.faction<n> de votre langue) dans un pack de ressources : voir docs/TENTES.md.',
        'factions': {},
    }
    for n, (main, sec, trim, _) in enumerate(PALETTES, start=1):
        out['factions']['faction%d' % n] = {
            'name': 'medievalships.faction.faction%d' % n,
            'main': main,
            'secondary': sec,
            'trim': trim,
            'emblem': 'medievalships:textures/faction/faction%d.png' % n,
        }
    return out


def main():
    fr, en = [], []
    all_ids = []
    for id_, name_fr, name_en in ids():
        reg.write(os.path.join(ASSETS, 'blockstates', id_ + '.json'),
                  {'variants': {'facing=%s' % f: {'model': 'medievalships:block/bataille'} for f in ('north', 'south', 'west', 'east')}})
        reg.write(os.path.join(ASSETS, 'items', id_ + '.json'), {'model': {'type': 'minecraft:model', 'model': 'medievalships:item/' + id_}})
        reg.write(os.path.join(ASSETS, 'models', 'item', id_ + '.json'),
                  {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'medievalships:item/' + id_}})
        fr.append(('block.medievalships.' + id_, name_fr))
        en.append(('block.medievalships.' + id_, name_en))
        all_ids.append(id_)
    for key, pfr, pen in patterns():
        fr.append((key, pfr))
        en.append((key, pen))
    for n in range(1, FACTIONS + 1):
        fr.append(('medievalships.faction.faction%d' % n, 'Faction %d' % n))
        en.append(('medievalships.faction.faction%d' % n, 'Faction %d' % n))
    reg.lang('fr_fr', fr)
    reg.lang('en_us', en)
    reg.tags(all_ids)
    reg.write(os.path.join(ASSETS, 'bataille', 'factions.json'), palette_json())
    for n in range(1, FACTIONS + 1):
        write_png(os.path.join(ASSETS, 'textures', 'faction', 'faction%d.png' % n), 32, 32, blason(n))
    print('%d war tents: blockstates, items, item models, names and immunity tags written; palette and %d generic blasons'
          % (len(all_ids), FACTIONS))


if __name__ == '__main__':
    main()
