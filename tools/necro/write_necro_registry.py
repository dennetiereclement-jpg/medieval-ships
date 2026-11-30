#!/usr/bin/env python3
"""Writes the registry files of the eighty necromantic decorations (1.36.0) that are not the models' own.

The list (20 names x 4 variants) is the fixed one of src/main/java/fr/medievalships/core/NecroTypes.java (kept in step
by the JUnit test NecroTest). For each id ``necro_<name>_<variant>``:

* ``blockstates/<id>.json``: the four facings on the invisible block model ``block/necro`` (the renderer draws the
  decoration from its block entity);
* ``items/<id>.json`` and ``models/item/<id>.json``: the item drawn from its 16 x 16 icon
  ``textures/item/<id>.png`` (painted by the model generators of tools/necro/);
* the block and tab names in ``lang/fr_fr.json`` and ``lang/en_us.json`` ("Crâne géant (sang)", "Giant Skull (Blood)"),
  added or updated at the end of the file, the other entries left as they are.

The models, atlases, descriptors (``necro/<id>.json``) and icons come from the model generators, not from here.
Run from the repository root: ``python3 tools/necro/write_necro_registry.py``. Idempotent.
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets', 'medievalships')

# (key, French, English) in the order of the reference sheet; the same as NecroTypes.NAMES
NAMES = [
    ('cristal_geant', 'cristal géant', 'Giant Crystal'),
    ('amas_cristaux', 'amas de cristaux', 'Crystal Cluster'),
    ('cristaux_flottants', 'cristaux flottants', 'Floating Crystals'),
    ('obelisque', 'obélisque', 'Obelisk'),
    ('fissure', 'fissure lumineuse', 'Glowing Rift'),
    ('racines', 'racines tordues', 'Twisted Roots'),
    ('crane_geant', 'crâne géant', 'Giant Skull'),
    ('crane_dragon', 'crâne de dragon', 'Dragon Skull'),
    ('cage_thoracique', 'cage thoracique', 'Ribcage'),
    ('main_squelettique', 'main squelettique', 'Skeletal Hand'),
    ('monticule_ossements', "monticule d'ossements", 'Bone Pile'),
    ('colonne_vertebrale', 'colonne vertébrale', 'Giant Spine'),
    ('arbre_mort', 'arbre mort', 'Dead Tree'),
    ('champignons', 'champignons lumineux', 'Glowing Mushrooms'),
    ('plante', 'plante griffue', 'Clawed Plant'),
    ('oeufs', 'œufs de corruption', 'Corruption Eggs'),
    ('statue', 'statue encapuchonnée', 'Hooded Statue'),
    ('sarcophage', 'sarcophage ouvert', 'Open Sarcophagus'),
    ('puits', 'puits maudit', 'Cursed Well'),
    ('arche', 'arche en ruine', 'Ruined Arch'),
]
VARIANTS = [('necrotique', 'nécrotique', 'Necrotic'), ('sang', 'sang', 'Blood'), ('impie', 'impie', 'Unholy'),
            ('spectral', 'spectral', 'Spectral')]
TAB = {'fr_fr': 'Décorations nécromantiques', 'en_us': 'Necromantic Decorations'}


def ids():
    for key, fr, en in NAMES:
        for suffix, vfr, ven in VARIANTS:
            yield 'necro_%s_%s' % (key, suffix), '%s (%s)' % (fr[0].upper() + fr[1:], vfr), '%s (%s)' % (en, ven)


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


def main():
    write(os.path.join(ASSETS, 'models', 'block', 'necro.json'),
          {'parent': 'minecraft:block/block', 'textures': {'particle': 'minecraft:block/blackstone'}, 'elements': []})
    fr, en = [('itemGroup.medievalships.necro', TAB['fr_fr'])], [('itemGroup.medievalships.necro', TAB['en_us'])]
    n = 0
    for id_, name_fr, name_en in ids():
        write(os.path.join(ASSETS, 'blockstates', id_ + '.json'),
              {'variants': {'facing=%s' % f: {'model': 'medievalships:block/necro'} for f in ('north', 'south', 'west', 'east')}})
        write(os.path.join(ASSETS, 'items', id_ + '.json'), {'model': {'type': 'minecraft:model', 'model': 'medievalships:item/' + id_}})
        write(os.path.join(ASSETS, 'models', 'item', id_ + '.json'),
              {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'medievalships:item/' + id_}})
        fr.append(('block.medievalships.' + id_, name_fr))
        en.append(('block.medievalships.' + id_, name_en))
        n += 1
    lang('fr_fr', fr)
    lang('en_us', en)
    print('%d necromantic decorations: blockstates, items, item models and names written' % n)


if __name__ == '__main__':
    main()
