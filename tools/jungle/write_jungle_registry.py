#!/usr/bin/env python3
"""Writes the registry files of the twenty jungle decorations (1.37.0) that are not the models' own.

The list (20 names, one look each) is the fixed one of src/main/java/fr/medievalships/core/JungleTypes.java (kept in step
by the JUnit test JungleTest). For each id ``jungle_<name>``:

* ``blockstates/<id>.json``: the four facings on the invisible block model ``block/jungle`` (the renderer draws the
  decoration from its block entity; the model only gives the anchor's breaking particles, mossy cobblestone);
* ``items/<id>.json`` and ``models/item/<id>.json``: the item drawn from its 16 x 16 icon ``textures/item/<id>.png``
  (painted by the model generators of tools/jungle/);
* the block and tab names in ``lang/fr_fr.json`` and ``lang/en_us.json`` ("Charrette d'explorateur renversée",
  "Overturned Explorer's Cart"), added or updated at the end of the file, the other entries left as they are;
* the ids in the block tags ``minecraft:dragon_immune`` and ``minecraft:wither_immune`` (like the necromantic
  decorations: neither the dragon nor the Wither destroys them), added when missing.

The models, atlases, descriptors (``jungle/<id>.json``) and icons come from the model generators, not from here.
Run from the repository root: ``python3 tools/jungle/write_jungle_registry.py``. Idempotent.
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets', 'medievalships')

# (key, French, English) in the order of the reference sheet; the same as JungleTypes.NAMES
NAMES = [
    ('charrette_renversee', "charrette d'explorateur renversée", "Overturned Explorer's Cart"),
    ('camp_abandonne', 'petit camp abandonné', 'Small Abandoned Camp'),
    ('statue_moussue', 'statue ancienne moussue', 'Mossy Ancient Statue'),
    ('totem_casse', 'totem tribal cassé', 'Broken Tribal Totem'),
    ('pont_corde', 'pont de corde effondré', 'Collapsed Rope Bridge'),
    ('piege_pointes', 'piège à pointes', 'Spike Trap'),
    ('cage_prisonnier', 'cage de prisonnier', 'Prisoner Cage'),
    ('caisses_exploration', "caisses d'exploration", 'Expedition Crates'),
    ('arche_ruinee', 'arche ruinée', 'Ruined Arch'),
    ('colonne_brisee', 'colonne brisée', 'Broken Column'),
    ('autel_sacrificiel', 'autel sacrificiel', 'Sacrificial Altar'),
    ('disque_ancien', 'disque ancien', 'Ancient Disc'),
    ('bannieres_rituelles', 'bannières rituelles', 'Ritual Banners'),
    ('lanternes_suspendues', 'lanternes suspendues', 'Hanging Lanterns'),
    ('paniers_tresses', 'paniers tressés', 'Woven Baskets'),
    ('plateforme_observation', "plateforme d'observation", 'Lookout Platform'),
    ('statue_serpent', 'statue serpent', 'Serpent Statue'),
    ('arche_naturelle', 'arche naturelle', 'Natural Arch'),
    ('epave_tente', 'épave de tente', 'Tent Wreck'),
    ('bassin_ancien', 'bassin ancien', 'Ancient Basin'),
]
TAB = {'fr_fr': 'Décorations de jungle', 'en_us': 'Jungle Decorations'}
TAGS = ['dragon_immune', 'wither_immune']


def ids():
    for key, fr, en in NAMES:
        yield 'jungle_' + key, fr[0].upper() + fr[1:], en


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(json.dumps(data, indent=1, ensure_ascii=False) + '\n')


def lang(file, entries):
    """Adds or updates the entries in a lang file, keeping its other lines and their order."""
    path = os.path.join(ASSETS, 'lang', file + '.json')
    with open(path, encoding='utf-8') as f:
        text = f.read()
    current = json.loads(text)
    lines = text.rstrip().rstrip('}').rstrip().split('\n')
    for k, v in entries:
        if k in current:
            pat = re.compile(r'^(\s*)' + re.escape(json.dumps(k, ensure_ascii=False)) + r'\s*:.*?(,?)$')
            for i, line in enumerate(lines):
                m = pat.match(line)
                if m:
                    lines[i] = '%s%s: %s%s' % (m.group(1), json.dumps(k, ensure_ascii=False), json.dumps(v, ensure_ascii=False), m.group(2))
        else:
            if not lines[-1].rstrip().endswith(',') and not lines[-1].rstrip().endswith('{'):
                lines[-1] = lines[-1].rstrip() + ','
            lines.append('  %s: %s,' % (json.dumps(k, ensure_ascii=False), json.dumps(v, ensure_ascii=False)))
    if lines[-1].endswith(','):
        lines[-1] = lines[-1][:-1]
    out = '\n'.join(lines) + '\n}\n'
    json.loads(out)  # still valid
    with open(path, 'w', encoding='utf-8') as f:
        f.write(out)


def tags(ids_):
    """Adds the ids missing from the block tags dragon_immune and wither_immune (the other entries kept, in order)."""
    for name in TAGS:
        path = os.path.join(ROOT, 'src', 'main', 'resources', 'data', 'minecraft', 'tags', 'block', name + '.json')
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        values = data.setdefault('values', [])
        for i in ids_:
            if 'medievalships:' + i not in values:
                values.append('medievalships:' + i)
        data.setdefault('replace', False)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'replace': data['replace'], 'values': values}, indent=2, ensure_ascii=False) + '\n')


def main():
    write(os.path.join(ASSETS, 'models', 'block', 'jungle.json'),
          {'parent': 'minecraft:block/block', 'textures': {'particle': 'minecraft:block/mossy_cobblestone'}, 'elements': []})
    fr, en = [('itemGroup.medievalships.jungle', TAB['fr_fr'])], [('itemGroup.medievalships.jungle', TAB['en_us'])]
    all_ids = []
    for id_, name_fr, name_en in ids():
        write(os.path.join(ASSETS, 'blockstates', id_ + '.json'),
              {'variants': {'facing=%s' % f: {'model': 'medievalships:block/jungle'} for f in ('north', 'south', 'west', 'east')}})
        write(os.path.join(ASSETS, 'items', id_ + '.json'), {'model': {'type': 'minecraft:model', 'model': 'medievalships:item/' + id_}})
        write(os.path.join(ASSETS, 'models', 'item', id_ + '.json'),
              {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'medievalships:item/' + id_}})
        fr.append(('block.medievalships.' + id_, name_fr))
        en.append(('block.medievalships.' + id_, name_en))
        all_ids.append(id_)
    lang('fr_fr', fr)
    lang('en_us', en)
    tags(all_ids)
    print('%d jungle decorations: blockstates, items, item models, names and immunity tags written' % len(all_ids))


if __name__ == '__main__':
    main()
