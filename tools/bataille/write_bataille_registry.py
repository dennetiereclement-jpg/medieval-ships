#!/usr/bin/env python3
"""Writes the registry files of the battlefield decorations (1.39.0, « Champ de bataille ») that are not the models' own.

The list (30 names, twelve of them in the six cloth colours: 90 ids) is the fixed one of
src/main/java/fr/medievalships/core/BatailleTypes.java (kept in step by the JUnit test BatailleTest). For each id
``bataille_<name>`` (one look) or ``bataille_<name>_<colour>`` (rouge, bleu, vert, beige, noir, blanc):

* ``blockstates/<id>.json``: the four facings on the invisible block model ``block/bataille`` (the renderer draws the
  decoration from its block entity; the model only gives the anchor's breaking particles, dark oak planks);
* ``items/<id>.json`` and ``models/item/<id>.json``: the item drawn from its 16 x 16 icon ``textures/item/<id>.png``
  (painted by the model generators of tools/bataille/);
* the block and tab names in ``lang/fr_fr.json`` and ``lang/en_us.json`` (« Tente de campagne déchirée (rouge sombre) »,
  "Torn Field Tent (Dark Red)"), added or updated at the end of the file, the other entries left as they are;
* the ids in the block tags ``minecraft:dragon_immune`` and ``minecraft:wither_immune`` (like the necromantic and jungle
  decorations: neither the dragon nor the Wither destroys them), added when missing.

The models, atlases, descriptors (``bataille/<id>.json``) and icons come from the model generators, not from here.
Run from anywhere: ``python3 tools/bataille/write_bataille_registry.py``. Idempotent.
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ASSETS = os.path.join(ROOT, 'src', 'main', 'resources', 'assets', 'medievalships')

# (key, French, English, in the six colours) in the order of the reference sheet; the same as BatailleTypes.NAMES
NAMES = [
    ('charrette_detruite', 'charrette détruite', 'Destroyed Cart', True),
    ('charrette_renversee', 'charrette renversée', 'Overturned Cart', False),
    ('camp_abandonne', 'camp abandonné', 'Abandoned Camp', True),
    ('tente_dechiree', 'tente de campagne déchirée', 'Torn Field Tent', True),
    ('camp_soins', 'camp de soins détruit', 'Destroyed Medical Camp', True),
    ('piquets_brises', 'piquets brisés', 'Broken Stakes', True),
    ('tour_guet', 'tour de guet effondrée', 'Collapsed Watchtower', False),
    ('ruine_batiment', 'ruine de bâtiment', 'Building Ruin', False),
    ('entree_ruine', 'entrée en ruine', 'Ruined Gateway', True),
    ('mur_effondre', 'mur effondré', 'Collapsed Wall', False),
    ('stock_ravitaillement', 'stock de ravitaillement', 'Supply Cache', True),
    ('feu_camp', 'feu de camp militaire', 'Military Campfire', False),
    ('poste_commandement', 'poste de commandement', 'Command Post', True),
    ('obstacle_anticavalerie', 'obstacle anti-cavalerie', 'Anti-Cavalry Barricade', False),
    ('ratelier_armes', "râtelier d'armes abandonné", 'Abandoned Weapon Rack', True),
    ('banniere_bataille', 'bannière de bataille', 'Battle Banner', True),
    ('tombe_soldat', 'tombe de soldat', "Soldier's Grave", False),
    ('fosse_commune', 'fosse commune', 'Mass Grave', False),
    ('epave_feu', 'épave en feu', 'Burning Wreckage', False),
    ('engin_siege', 'engin de siège détruit', 'Destroyed Siege Engine', False),
    ('roue_cassee', 'roue de charrette cassée', 'Broken Cart Wheel', False),
    ('pieu_incline', 'pieu en bois incliné', 'Leaning Wooden Stake', False),
    ('pieu_brise', 'pieu brisé', 'Broken Stake', False),
    ('poutre_carbonisee', 'poutre carbonisée', 'Charred Beam', False),
    ('tas_gravats', 'tas de gravats', 'Rubble Pile', False),
    ('toile_dechiree', 'toile militaire déchirée', 'Torn Military Canvas', True),
    ('bouclier', 'bouclier abandonné', 'Abandoned Shield', True),
    ('epee_plantee', 'épée plantée dans le sol', 'Sword in the Ground', False),
    ('casque', 'casque abandonné', 'Abandoned Helmet', False),
    ('caisses_detruites', 'petit tas de caisses détruites', 'Pile of Broken Crates', False),
]
# (suffix, French, English) in the order of the tab; the same as BatailleTypes.Color
COLORS = [
    ('rouge', 'rouge sombre', 'Dark Red'),
    ('bleu', 'bleu sombre', 'Dark Blue'),
    ('vert', 'vert militaire', 'Military Green'),
    ('beige', 'beige', 'Beige'),
    ('noir', 'noir', 'Black'),
    ('blanc', 'blanc sale', 'Dirty White'),
]
TAB = {'fr_fr': 'Décorations — Champ de bataille', 'en_us': 'Decorations — Battlefield'}
TAGS = ['dragon_immune', 'wither_immune']


def ids():
    """(id, French name, English name) of the ninety, in the order of the tab."""
    for key, fr, en, colored in NAMES:
        fr = fr[0].upper() + fr[1:]
        if colored:
            for suffix, cfr, cen in COLORS:
                yield 'bataille_%s_%s' % (key, suffix), '%s (%s)' % (fr, cfr), '%s (%s)' % (en, cen)
        else:
            yield 'bataille_' + key, fr, en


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
    write(os.path.join(ASSETS, 'models', 'block', 'bataille.json'),
          {'parent': 'minecraft:block/block', 'textures': {'particle': 'minecraft:block/dark_oak_planks'}, 'elements': []})
    fr, en = [('itemGroup.medievalships.bataille', TAB['fr_fr'])], [('itemGroup.medievalships.bataille', TAB['en_us'])]
    all_ids = []
    for id_, name_fr, name_en in ids():
        write(os.path.join(ASSETS, 'blockstates', id_ + '.json'),
              {'variants': {'facing=%s' % f: {'model': 'medievalships:block/bataille'} for f in ('north', 'south', 'west', 'east')}})
        write(os.path.join(ASSETS, 'items', id_ + '.json'), {'model': {'type': 'minecraft:model', 'model': 'medievalships:item/' + id_}})
        write(os.path.join(ASSETS, 'models', 'item', id_ + '.json'),
              {'parent': 'minecraft:item/generated', 'textures': {'layer0': 'medievalships:item/' + id_}})
        fr.append(('block.medievalships.' + id_, name_fr))
        en.append(('block.medievalships.' + id_, name_en))
        all_ids.append(id_)
    lang('fr_fr', fr)
    lang('en_us', en)
    tags(all_ids)
    print('%d battlefield decorations: blockstates, items, item models, names and immunity tags written' % len(all_ids))


if __name__ == '__main__':
    main()
