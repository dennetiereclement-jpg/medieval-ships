# tools/wreck : les épaves des navires (1.38.0)

Une épave n'est **pas** un modèle copié : c'est le `.bbmodel` du navire (`assets/medievalships/models/entity/<id>.bbmodel`,
jamais modifié) plus un **patch géométrique** calculé ici, la seule source de vérité de sa géométrie :

```
assets/medievalships/wreck/<id>.patch.json      le patch (éléments retirés / ajoutés, os posés, pose, déchirures)
assets/medievalships/wreck/epave_<id>_<v>.json   les 7 descripteurs (étendue, boîtes de collision, points nommés)
assets/medievalships/wreck/epave_<fantôme>.json  pour medieval_galley et trade_sloop : le descripteur de l'épave fantôme
textures/item/epave_<id>_<v>.png                 les 4 icônes 16 x 16 (+ celle du fantôme)
```

Le jeu (Java, `WreckPatch.apply`) applique le patch au modèle du navire quand l'épave est dessinée pour la première fois ;
les textures des 4 variantes sont calculées en Java à partir des textures du navire (`WreckTexture`, le **même**
algorithme que `wreck_texture.py`, vérifié par le test JUnit `WreckTest`).

**wrecklib est figé** après la phase fondation : n'y touchez pas, n'écrivez que `generate_wreck_<id>.py`. Les fichiers
partagés (noms FR/EN, blockstates, items, tags, atlas `wreck_details.png`) sont déjà écrits pour les 82 objets : ne
relancez **pas** `wrecklib.py registry` ni `wreck_atlas.py`.

## Écrire `generate_wreck_<id>.py`

Modèles de qualité : `generate_wreck_galleon.py` (voilier) et `generate_wreck_steampunk_airship.py` (dirigeable).
Structure imposée (le test en jeu et les autres outils l'attendent) :

```python
import numpy as np
import wrecklib as W

def damage(wk):            # pose + dégâts réels propres au navire
def details(wk):           # détails des variantes (os only_<variante>_*)
def collide(wk):           # wk.collide(include=[os structurels], exclude=W.NON_STRUCTURAL + (...))
def spots(wk):             # points nommés : au moins "pont_a", "pont_b" (deux points du pont : le test y marche)
                           # et, si l'épave a une cale accessible, "trou_dehors" et "cale"
def main():
    wk = W.Wreck("<id>")
    damage(wk); details(wk); collide(wk); wk.open_holds(); spots(wk)
    wk.finish()            # écrit tout, imprime l'AUDIT (doit finir à 0 défaut) et la planche de comparaison
```

Lancer : `cd tools/wreck && python3 generate_wreck_<id>.py` (`--fast` : sans la planche). La planche
`<scratchpad>/out138/<id>_planche.png` (variable d'environnement `WRECK_OUT` pour un autre dossier) montre le navire intact
et l'épave dans les 4 variantes ; **regardez-la** et corrigez jusqu'à ce que le navire soit reconnaissable et ses dégâts
crédibles. Le script de contrôle du galion (`wk.collide()` puis une coupe des boîtes) est un bon exemple pour vérifier les
collisions.

### Repères

* **Modèle** (tout ce qu'on passe à l'API) : blocs, `x = -bbX/16, y = bbY/16, z = -bbZ/16`, la proue vers **+z**, `+x` =
  bâbord (la gauche en regardant la proue). `wk.info()` imprime les os avec leurs bornes dans ce repère.
* **Monde** (points nommés, `y_range`, `facing`) : le prop posé face au sud, `y = 0` le niveau du bloc d'ancrage (le
  dessus du sol), `+z` la proue vers le joueur. `wk.world(p)` / `wk.model_of_world(w)` convertissent ; `wk.up()` est la
  verticale du monde dans le repère du modèle (les algues poussent, les lianes pendent selon elle).
* Une rotation se donne en **pas du modèle** : `rotate=[("z", 75), ("x", -10)]` (droite, dans l'ordre). Rotation
  positive autour de z : `+x` monte (bâbord se lève) ; autour de x : `+y` part vers `+z` ; autour de y : `+z` part vers `+x`.

### Pose (`damage`)

`wk.pose(roll, pitch, yaw=0, bury, offset=None)` : gîte (8 à 25°), assiette légère, enfouissement en blocs (la quille passe
sous le niveau de l'ancre). `offset=None` : placement automatique (largeur centrée sur l'ancre, la proue 1.5 bloc devant
elle, figé au premier `collide()`). Même pose pour les 4 variantes.

### Dégâts (`damage`) : tous travaillent sur les éléments vivants, dans l'ordre des appels

| appel | effet |
|---|---|
| `wk.select(bones=[...], names=[...], region=W.Ball/W.Box/W.Half, exclude=[...], fn=...)` | éléments vivants (préfixes des noms d'os de leur chaîne d'origine, préfixes des noms d'éléments, centre dans la région) |
| `wk.hole(centre, rayons, bones=[...], jag=0.35, seed=k)` | trou (ellipsoïde) : les planches traversantes sont **coupées** (morceaux gardés, UV recalculées, éléments tournés compris), bouts déchiquetés (longueurs irrégulières, dents) ; jamais une planche entière retirée |
| `wk.break_off(bones, at, normal, rotate, move, pivot, name, drop=[...], carry=[...])` | partie brisée (mât, vergue, beaupré, cheminée) : coupe au plan avec un bout éclaté, la partie du côté de la normale part dans un os posé ; `carry` emporte des os entiers (la vergue basse et sa voile), `drop` les retire |
| `wk.move(elems, pivot, rotate, move, name)` | éléments entiers dans un nouvel os posé (canon renversé, gouvernail arraché, aileron plié) |
| `wk.drop(nom_d_os, ground=0.0)` | pose une pièce tombée (un os ajouté par `move` / `break_off`) sur le sol du **monde**, après la gîte : son point le plus bas à `ground` (négatif : un peu enfoncée). À appeler en fin de `damage` (fige la place automatique) |
| `wk.jostle(elems, angle, shift, lift, seed)` | planches soulevées / arrachées (petites rotations et décalages) |
| `wk.deform(elems, fonction, keep_size=False, stretch=(min, max))` | écrasement / affaissement (enveloppes) : chaque cube suit un champ de déformation des points du modèle (`W.sag`, `W.wrinkle`, `W.chain` ou votre fonction numpy) |
| `wk.thin(elems, keep, seed)` / `wk.remove(elems)` | planches, cordages, lanternes arrachés au hasard / retirés. **Jamais `thin()` sur une voile, une enveloppe ou une toile** : des cubes retirés au hasard dans une voile faite d'une grille de cubes donnent un damier (« confettis ») ; une voile se déchire avec `wk.tear()` (et un grand pan arraché, avec `wk.remove()` d'une zone contiguë choisie par `region=`) |
| `wk.tear(bones=[...], names=[...], amount=0.4)` | voiles déchirées : les rectangles UV de ces faces (ceux qui se touchent forment une zone) deviennent des zones de trous alpha (0 ou 255) calculées par le jeu : quelques grands trous aux bords irréguliers (bruit basse fréquence, cellules du quart du petit côté de la zone, 6 à 48 texels), bas effiloché en lanières, bordure brûlée, aucun texel isolé ; `amount` ≈ part de toile perdue (0.25 à 0.5). Les texels utilisés par d'autres faces (planches, bannières rangées entre les voiles) sont gardés (`keep`). Ne déchirez que de la toile (pas les vergues ni les cordages) |

Règles : retirer les cordages, lanternes, drapeaux qui pendaient à une partie brisée (sinon ils flottent) ; utiliser des
angles non ronds pour une pièce posée contre une autre (pas de faces coplanaires) ; vérifier sur la planche qu'aucune pièce
ne flotte en l'air ; un dirigeable / ballon est posé au sol (enveloppe crevée affaissée, nacelle écrasée, hélices tordues).

**Préfixes d'os** (`bones=`, `exclude=`, `include=` de `select`, `collide`, `surface`…) : ils s'appliquent à toute la chaîne d'os d'un élément. L'os racine nommé comme le navire (`gear_steamship`, `galleon`…) n'est pris que par son nom exact : `exclude=["gear_"]` n'attrape plus l'os racine `gear_steamship` (ce qui excluait tout le navire). Tout autre os parent est pris par préfixe : vérifiez avec `wk.info()` qu'un préfixe court n'attrape pas un parent commun.

### Détails des variantes (`details`)

`V = wk.variant(clé)` avec la clé d'une variante (`classique`, `sous_marine`, `jungle`, `maudite`, `fantome`) ou du groupe
`seche` (toutes sauf la sous-marine). **4 variantes** : la maudite unique a les couleurs nécrotiques (violet) ; les anciennes
clés `maudite_sang`, `maudite_impie`, `maudite_spectral` sont **ignorées avec un avertissement** (aucun détail créé) et
`maudite_necrotique` est un alias de `maudite`. Écrivez les détails maudits une seule fois : `M = wk.variant("maudite")`. Chaque appel crée un os `only_<clé>_<nom>_<n>` (caché pour les autres variantes) et ses os animés du
contrat NecroRig. Les points viennent de `wk.surface(n, bones, facing="up"/"down"/"side", y_range=(min, max monde), seed)`
(points des faces, repère du modèle, avec leur normale) ou de `wk.attach(p)`.

| appel | détail | animation |
|---|---|---|
| `V.algae(p, h, count)` | algues qui montent | `wave_` / `wavez_` |
| `V.barnacles(p, n, count, radius)` / `V.coral(p, size)` | balanes, coquillages / corail branchu | |
| `V.moss(p, n, size)` / `V.fern(p)` / `V.flower(p)` / `V.root(p, dir, length)` | mousse en relief, fougère, fleur, racine | |
| `V.vine(p, length)` | liane qui pend, feuilles | `wave_` |
| `V.crystal(p, size, count)` / `V.vein(p, dir, length, n)` | cristaux et veines lumineux violets (maudite) | `pulse_` |
| `V.flame(p, size)` | flamme spectrale (+ point `fx_flame`) | `flicker_` |
| `V.rag(p, length, width)` / `V.rope(p, length, mat)` | lambeau de toile / cordage (ou chaîne) qui pend | `wavez_` / `sway_` |
| `V.fx(kind, p)` | point de particules : `bubble`, `leaf`, `insect`, `mist`, `flame`, `glint`, `soul`, `drip` | |
| `V.box(V.bone(nom), centre, taille, direction, mat, nom, glow)` / `wk.add_box(...)` | cube libre (matériau de l'atlas) | |

Matériaux (`wreck_atlas.MATERIALS`, atlas commun figé 512 x 512) : bois, cordages, toile, métal (`rope`, `cloth_dirty`,
`wood_grey`, `iron_rust`, `chain`, `canvas_envelope`…), fond marin (`algae`, `kelp`, `barnacle`, `shell`, `coral_*`…),
jungle (`moss*`, `vine`, `leaf*`, `fern`, `root`, `flower_*`…), maudite (`glow_crystal_necrotique`, `glow_vein_necrotique`,
`glow_flame_necrotique`, `corrupt_necrotique`, `bone`, `soot`, `tar`… ; l'atlas garde aussi les tuiles des trois anciennes
couleurs, inutilisées). Les cubes `glow*` sont en pleine lumière.

Visez une centaine à quelques centaines de cubes par variante : les détails ne doivent pas coûter plus que le navire.

### Collisions (`collide`) et points nommés (`spots`)

`wk.collide(include=[os structurels : coque, ponts, châteaux, cabines, nacelle], exclude=W.NON_STRUCTURAL + (...))` voxelise
au 1/4 de bloc la géométrie **posée et endommagée** des éléments structurels (pas les cordages, voiles, mâts couchés ni
détails), coupe sous le sol et fusionne en boîtes (écrites en entiers de quarts de bloc, `colliders_q`). Les trous de la
coque laissent passer, les ponts inclinés se montent par marches de 1/4. Donnez toujours une liste `include` (sans elle,
un grand navire dépasse 20 000 boîtes) et visez moins de 6 000 boîtes ; pour les plus grands (Nautilus, Léviathan,
Dirigeable de cristal) `step=0.5` divise le nombre de boîtes (marches d'un demi-bloc : encore montables). `wk.spot_floor(nom, point_modèle)` pose un point
nommé sur le plancher sous ce point, `wk.spot_ground(nom, point_modèle)` au sol ; `wk.solid_at(w)` / `wk.floor_below(x, z)`
interrogent les boîtes.

**Accès aux cales (`wk.open_holds()`, 1.38.1)**, appelé juste après `collide(wk)` (avant `spots(wk)`) : une simulation de
marche sur les boîtes (joueur 0,6 × 1,8 au quart de bloc, marches de 0,5 au plus, sans saut, départ au sol autour de
l'épave) trouve les espaces couverts (un plafond à moins de 4 blocs au-dessus de la tête) inaccessibles de plus de 2 blocs²
et ouvre pour chacun le plus court passage droit (selon x ou z, pente ≤ 45°) depuis une case atteignable : `hole()` le long
du passage (le bas de la brèche au ras du plancher, qui reste), une trappe (`_window`) dans les pièces trop larges pour
être coupées, et, s'il faut monter, descendre ou franchir un vide, des marches de collision d'un quart de bloc (gardées
dans `wk._ramps`, ajoutées à chaque `collide()`) sous une rampe de 3 ou 4 planches inégales sur traverses, avec des
paires d'étais (entretoises, écharpes) là où elle passe au-dessus du vide (os `wk_rampe_<n>`) ; des éclats au bord des
parois traversées et des planches arrachées au pied de la brèche (os `wk_breche_<n>`). Ces pièces sont taillées
(`_piece`, uv découpées) dans des planches et bordages du navire proches (`_donors` : ni dorées, ni cuivrées, ni trop
claires ; les planches de pont d'abord), donc à sa texture et à celle de chaque variante. Un passage qui
n'aboutit pas est défait (rampe retirée) et exclu ; on recommence (12 tours au plus). Le bilan est dans `wk.access`
(cases couvertes, atteignables, espaces restés fermés) et les points `acces_dep` / `acces_arr` (la plus grande brèche)
sont écrits pour le test en jeu.

### Audit (`finish`)

L'audit doit finir à **0 défaut** : pas de faces parallèles superposées à moins de 1/64 bloc entre un élément ajouté et un
élément visible dans la même variante (les détails en conflit sont retirés automatiquement ; une pièce posée en conflit se
corrige dans le générateur), pas de cube de détail plus mince que 1/64 bloc, texels alpha 0/255 seulement (atlas et textures
des variantes), contrat des os (`fx_*` vides, `pulse_*` / `flicker_*` en cubes `glow*`, `only_*` valides).

## Fichiers

* `wrecklib.py` : l'API ci-dessus, l'application du patch (comme Java), le registre des 82 objets (`python3 wrecklib.py
  registry`, fondation seulement), les icônes provisoires (`python3 wrecklib.py icons`), la fixture du test des textures
  (`python3 wrecklib.py fixture`, à relancer seulement si l'algorithme des textures change, avec Java).
* `wreck_texture.py` : textures des variantes (identique à `WreckTexture.java`).
* `wreck_atlas.py` : l'atlas commun des détails (figé).
* `wreck_render.py` : rasteriseur des aperçus, planches et icônes.
* `generate_wreck_<id>.py` : un générateur par navire.
