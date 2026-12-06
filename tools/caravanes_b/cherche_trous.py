"""cherche_trous.py <id> [cle=valeur ...] : construit la caravane <id> avec des options de base en plus (valeurs
litterales python, par ex. shaft_rise=0.51 volee_dy=0.25 stair_foot=0.15 lantern_y=2.78), applique resolve +
fix_holes + jiggle, puis liste les trous restants (sans export ni planche).

Les trous d'un pixel sont chaotiques : un petit changement de parametre les deplace. Lancer plusieurs variantes en
parallele (sortie dans des fichiers, pas dans un tube) et garder celle qui donne « TROUS 0 », puis la reporter dans
les options du generateur.

    python3 tools/caravanes_b/cherche_trous.py corsaire shaft_rise=0.52
"""
import ast
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import carlib_b as cl  # noqa: E402
import caravane_base_b as cb  # noqa: E402

cid = sys.argv[1]
extra = {}
for a in sys.argv[2:]:
    k, v = a.split("=", 1)
    extra[k] = ast.literal_eval(v)
orig = cb.build


def build2(m, S, o=None):
    o = dict(o or {})
    o.update(extra)
    return orig(m, S, o)


cb.build = build2
g = importlib.import_module("generate_caravane_" + cid)
m, S, B, X = g.build()
m.resolve_all(verbose=False)
cl.fix_holes(m, verbose=False)
cl.jiggle_holes(m, passes=10, verbose=False)
m.resolve_all(verbose=False)
model = m.to_json(b"")
spots = cl.hole_spots(model, m.atlas.arr)
print("TROUS", len(spots), extra)
for s in spots:
    print("  ", s[0], "%.4f" % s[1], "(%.2f, %.2f)" % (s[2], s[3]))
