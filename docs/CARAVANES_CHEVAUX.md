# Chevaux des caravanes (1.42.0) : armures et cheval de secours

## 1. Contrat des armures (à lire en premier)

Ce contrat lie les fichiers d'armure (équipe E) au moteur qui les dessine sur le cheval (équipe B), que ce cheval soit
le cheval externe (modèle Bedrock/GeckoLib lu à l'exécution depuis l'autre mod, jamais copié) ou notre cheval de secours
(`caravane_cheval.bbmodel`).

1. **Fichiers.** `assets/medievalships/models/entity/caravane_armure_<id>.bbmodel` (Blockbench, format « free », une
   seule texture, embarquée et aussi rangée en `textures/entity/caravane_armure_<id>.png`, 256 × 256). Copies
   d'édition dans `blockbench/`.
2. **Repère.** Celui du fichier geo du cheval externe, tel qu'il est ÉCRIT dans le fichier (repère « brut ») :
   pixels (1/16 de bloc), le cheval regarde vers **−X** avant la rotation de l'os `Main` (lacet −90°), sa **gauche est
   en −Z**, le haut en +Y, les sabots posés vers y = 0. Les armures sont dessinées dans ce repère, **au repos**.
   Blockbench et GeckoLib, à l'import d'un geo, retournent l'axe X (x ↦ −x sur les cubes et les pivots) : un moteur qui
   travaille dans cet espace retourné applique le même x ↦ −x aux sommets des armures (ce qui inverse le sens des
   triangles : dessiner sans élimination des faces arrière, comme `entityCutoutNoCull`, ou inverser l'ordre des
   sommets). Un moteur qui reste dans le repère brut n'a rien à retourner. Le cheval de secours est écrit dans le même
   repère brut que les armures : `BbModel.java` dessine les deux tels quels, sans retournement.
3. **Groupes.** Chaque groupe de PREMIER niveau porte le **nom exact** de l'os du cheval qu'il suit (liste au §2). Pas
   de sous-groupes. L'`origin` et la `rotation` des groupes sont indicatives (pivot approximatif, rotation 0) : le
   moteur ne les utilise pas, il prend la transformation de l'os du cheval.
4. **Éléments.** `from`, `to`, `origin` en coordonnées **absolues**, exprimées **comme les cubes du geo** : dans le
   repère NON tourné de l'os, c'est-à-dire avant ses rotations de repos et celles de ses parents. Le moteur applique à
   chaque élément la **matrice complète** de son os, exactement comme aux cubes du geo : chaîne des parents, pivots,
   rotations de repos + animation, positions et échelles animées. Pour les os tournés au repos (toute la tête via
   `NeckJoint1`, l'encolure via `NeckJoint1` puis `MainNeck1`), les éléments ouverts seuls dans Blockbench paraissent
   donc décalés (groupes à rotation 0) : c'est normal, ils retombent en place sur le cheval.
5. **Rotation d'un élément.** `rotation` en degrés, R = Rz · Ry · Rx (convention Blockbench / `BbModel.java`),
   appliquée telle quelle dans le repère brut autour de `origin` : p' = R·(p − origin) + origin, puis la matrice de l'os.
6. **Rotation des os du geo dans le repère brut** (pour qui calcule les matrices lui-même) : la rotation (rx, ry, rz) d'un
   os ou d'une clé d'animation du geo agit dans le repère brut comme Rz(−rz) · Ry(ry) · Rx(−rx) autour du pivot
   (c'est la rotation Rz(rz) · Ry(−ry) · Rx(−rx) de GeckoLib, vue à travers le retournement de X). Au repos, dans la
   convention de nos fichiers, `NeckJoint1` vaut Rz(+15°) autour de (−12, 26, 0) et `MainNeck1` Rz(−45°) autour de
   (−16,5 ; 26,5 ; 0) (voir `tools/caravanes_chevaux/squelette.py`).
7. **Éléments émissifs.** Tout élément dont le nom commence par `glow` (yeux, runes, cristaux, sabots, évents) se
   dessine en pleine lumière.
8. **Faces et transparence.** Une face dont `texture` vaut `null` n'est pas dessinée. Franges, runes, symboles
   lumineux et verres ont un canal alpha : rendu « cutout ».
9. **Vecteurs de test** (armure royale ; coins au repos après la chaîne de repos de l'os, repère brut) :

   | Élément (os) | from → to | rotation / origin | coins au repos (min → max) |
   |---|---|---|---|
   | `frontal` (`Skull`) | (−22,764 ; 42,048 ; −3,15) → (−21,964 ; 42,598 ; 3,15) | (0, 0, 28,5) / (−22,364 ; 42,323 ; 0) | (−26,715 ; 38,610 ; −3,15) → (−25,756 ; 39,559 ; 3,15) |
   | `crinet_g1` (`MainNeck1`) | (−23,335 ; 33,078 ; −3,7) → (−20,436 ; 36,328 ; −3,35) | 0 | (−19,107 ; 32,982 ; −3,7) → (−14,971 ; 37,247 ; −3,35) |
   | `caparacon_g` (`Middle`) | (−4,6 ; 17,7 ; −9,55) → (7,4 ; 32,85 ; −9,15) | 0 | identiques (os non tourné au repos) |

   Le `frontal` doit tomber en travers du front, juste devant les oreilles ; `crinet_g1` sur le côté gauche de
   l'encolure ; `caparacon_g` sur le flanc gauche.

## 2. Os porteurs

| Os (nom exact) | Pièces |
|---|---|
| `Skull` | têtière (frontal, montants, muserolle, mors, rosettes), chanfrein ou coiffe, lunettes, yeux lumineux, cornes, plumes, cristal du front |
| `MainNeck1` | crinet (plaques d'encolure), runes lumineuses, ornements et cristaux sur le dessus de l'encolure |
| `BaseFront` | sellette du collier au garrot |
| `FrontLeft`, `FrontRight` | bricole (poitrail en deux moitiés, une par épaule), médaillons, bossettes ou rouages, montants du collier, épaulières, pistons, chaîne, lierre |
| `Middle` | caparaçon des flancs, dessus et tapis, sangle, anneaux de trait, symboles lumineux, tuyaux, crête d'os |
| `Base` | croupière, médaillon de croupe, évents, runes, mousse, cristaux, crête d'os |
| `FrontLeftShin`, `FrontRightShin`, `Bone6`, `Bone13` | jambières (canons avant et arrière) |
| `HoofFrontLeft`, `HoofFrontRight`, `HoofBackLeft`, `HooftBackRight` | cerclage lumineux des sabots (archimage) — `HooftBackRight` est bien orthographié ainsi dans le cheval externe |

Autorisés par le squelette mais inutilisés pour l'instant : `Mane`, `Bone11` (`squelette.PORTEURS`). Le poitrail est
porté par les épaules et non par `BaseFront` : entre les épaules, la gorge descend quand la tête s'abaisse et les
épaules pivotent fortement au galop.

## 3. Les 10 armures

| id | cubes | dont `glow*` | robe externe | robe de secours | Accessoires de thème |
|---|---|---|---|---|---|
| `royale` | 80 | 0 | `5_v_brown` (bai) | `bai` | crinet bordé d'or, coiffe bleue à fleuron, lion sur les flancs, fleurs de lys |
| `guerrier` | 72 | 0 | `5_v_brown` (bai) | `bai_fonce` | frontal matelassé rouge à bossette d'or, épées croisées |
| `druide` | 84 | 0 | `1_v_white` (blanc) | `blanc` | frontal de lierre fleuri, nasal de bois, fleurs sur la crinière, lierre au collier, franges de feuilles, arbre |
| `arcanique` | 86 | 13 | `3_v_black` (noir) | `noir` | yeux violets lumineux, runes d'encolure, cristaux sur la crinière, gemme du chanfrein, symbole lumineux sur flancs et croupe |
| `ingenieur` | 110 | 0 | `4_v_chestnut` (alezan) | `alezan` | lunettes mécaniques de laiton, rouages aux épaules, tuyaux de cuivre et manomètre, jambières de laiton, poitrail de cuir |
| `industrielle` | 121 | 2 | `2_v_gray` (gris) | `gris` | plaques noires bordées d'or, crinet, rouages dorés, pistons, évents orange lumineux, jambières |
| `ruines` | 87 | 7 | `7_v_buckskin` (isabelle) | `isabelle` | masque de pierre à rune lumineuse, runes turquoise sur l'encolure et la croupe, plumes, perles, mousse, cristaux turquoise |
| `corsaire` | 123 | 0 | `3_v_black` (noir) | `noir` | crâne, épaulières noires bordées de rouge, chaîne d'or, jambières rouges et noires |
| `archimage` | 97 | 17 | `3_v_black` (noir) | `noir` | cristal violet lumineux sur le front, sabots lumineux, étoile lumineuse sur flancs et croupe, crinet or et violet |
| `chasseur_dragons` | 122 | 2 | `6_v_roan` (rouan) | `rouan` | crinet d'écailles rouges, masque et cornes d'os, crête d'os, jambières d'os, yeux légèrement incandescents |

Toutes partagent la même base (têtière, bricole, collier, caparaçon, croupière) ; les accessoires de thème sont des
pièces ajoutées (`armures.py`, fonctions `extra_<id>`).

## 4. Table des robes pour `caravanes/chevaux.json`

```json
"robes": {
  "royale": "autonomous_colored_horses:textures/entity/horse/coats/5_v_brown.png",
  "guerrier": "autonomous_colored_horses:textures/entity/horse/coats/5_v_brown.png",
  "druide": "autonomous_colored_horses:textures/entity/horse/coats/1_v_white.png",
  "arcanique": "autonomous_colored_horses:textures/entity/horse/coats/3_v_black.png",
  "ingenieur": "autonomous_colored_horses:textures/entity/horse/coats/4_v_chestnut.png",
  "industrielle": "autonomous_colored_horses:textures/entity/horse/coats/2_v_gray.png",
  "ruines": "autonomous_colored_horses:textures/entity/horse/coats/7_v_buckskin.png",
  "corsaire": "autonomous_colored_horses:textures/entity/horse/coats/3_v_black.png",
  "archimage": "autonomous_colored_horses:textures/entity/horse/coats/3_v_black.png",
  "chasseur_dragons": "autonomous_colored_horses:textures/entity/horse/coats/6_v_roan.png"
},
"robes_secours": {
  "royale": "medievalships:textures/entity/caravane_cheval_bai.png",
  "guerrier": "medievalships:textures/entity/caravane_cheval_bai_fonce.png",
  "druide": "medievalships:textures/entity/caravane_cheval_blanc.png",
  "arcanique": "medievalships:textures/entity/caravane_cheval_noir.png",
  "ingenieur": "medievalships:textures/entity/caravane_cheval_alezan.png",
  "industrielle": "medievalships:textures/entity/caravane_cheval_gris.png",
  "ruines": "medievalships:textures/entity/caravane_cheval_isabelle.png",
  "corsaire": "medievalships:textures/entity/caravane_cheval_noir.png",
  "archimage": "medievalships:textures/entity/caravane_cheval_noir.png",
  "chasseur_dragons": "medievalships:textures/entity/caravane_cheval_rouan.png"
}
```

Source unique : `tools/caravanes_chevaux/robes.json`. Le mod externe a deux robes inutilisées (`8_v_paint`,
`9_v_palomino`). Le cheval de référence 2 est bai foncé : la robe externe la plus proche est `5_v_brown`.

## 5. Cheval de secours

`models/entity/caravane_cheval.bbmodel` (+ copie `blockbench/`), 57 cubes, une texture 128 × 128 par robe :
`textures/entity/caravane_cheval_<robe>.png` pour `bai`, `bai_fonce`, `blanc`, `noir`, `alezan`, `gris`, `isabelle`,
`rouan` (même disposition UV ; le .bbmodel embarque `bai`). Modèle, proportions, robes et animations sont à nous
(`cheval_secours.py`) ; rien n'est repris du cheval externe.

- **Squelette** (`squelette.py`) : os `Main` (lacet −90°, comme le cheval externe) → `Body` → membres, encolure, tête,
  queue. Tous les os qui portent une armure ont le nom exact de l'os externe et un pivot proche, et l'encolure et la
  tête ont la même inclinaison de repos (`NeckJoint1` (0, 0, 15), `MainNeck1` (0, 0, −45)) : les armures lui vont
  sans modification. Ses volumes restent un peu en retrait de l'enveloppe que les armures contournent.
- **Robes** peintes en 3D : chaque texel prend la couleur de son point sur le cheval au repos (bas des jambes, balzanes,
  liste ou étoile, naseaux, pommelé du gris, raie de mulet de l'isabelle, rouannage), avec un léger modelé.
- **Animations** (rotations ajoutées aux angles des os, comme `BbModel.apply`) : `StandIdle` (4 s, boucle), `Walk`
  (1,2 s), `Trot` (0,66 s), `Canter` (0,6 s), `Gallop` (0,46 s), `WalkingBackwards` (1,4 s), `TurnLeftCycle` et
  `TurnRightCycle` (1,2 s), toutes en boucle ; `HeadShake` (1,6 s), `TailSwish` (1,4 s), `Sniff` (2,4 s), jouées une
  fois. Ce sont les noms que le moteur joue sur le cheval externe. Les membres tournent autour de Z (angle positif =
  membre vers l'arrière, le cheval regardant −X). L'aperçu d'animation de Blockbench peut montrer les rotations X/Y avec
  le signe opposé (convention Bedrock) : la référence est `BbModel.java`. Les longueurs de cycle sont à mettre à
  l'échelle de la vitesse réelle par le moteur.

## 6. Vérification de non-traversée

Faite en LOCAL par `rendu.py --verif` : le geo et les animations du cheval externe sont lus depuis un chemin donné en
argument (jamais copiés), convertis en mémoire ; chaque cube du cheval et de l'armure devient une boîte orientée posée
par la chaîne animée des os, et la profondeur d'interpénétration est mesurée (axes séparateurs) à 24 instants de chaque
animation (tolérance 0,05 px). Trois familles : **corps** (doit être nul), **crins** (crinière, toupet, queue : parties
souples, indiquées à part), **armure** (pièces de deux os différents entre elles).

Résultats (10 armures × 2 chevaux, détail dans `chevaux_verification.txt` à côté des planches) :

| Animations | Cheval externe | Cheval de secours |
|---|---|---|
| Repos (sans animation) | 0 traversée | 0 traversée |
| `StandIdle`, `Walk`, `Trot`, `Canter`, `Gallop` (50 cas) | **corps 0**, armure 0 ; crins ≤ 1,0 px | **corps 0**, armure 0, crins 0 |
| `WalkingBackwards`, `TailSwish`, `Sniff`, `TurnLeftCycle`, `TurnRightCycle` | corps 0, armure 0 ; crins ≤ 1,0 px | corps 0, armure 0 ; crins ≤ 0,22 px (un cas) |
| `HeadShake` | corps : l'œil lumineux effleure l'encolure au bout du mouvement (arcanique 0,13 px, chasseur de dragons 0,07 px) ; ailleurs 0 | corps 0, armure 0 |

Contacts « crins » restants sur le cheval externe (parties souples) : toupet sous le frontal ou le chanfrein
(0,4 à 0,7 px), mèches de la crinière contre le crinet droit et les cristaux de crinière au petit galop et en virage
(≈ 1 px), mèches contre les cornes (≤ 0,6 px), queue contre le galon arrière de croupière pendant `TailSwish`
(0,25 px).

## 7. Générateurs et commandes

Tout est reproductible depuis `tools/caravanes_chevaux/` (Python 3, numpy, Pillow) :

```sh
python3 tools/caravanes_chevaux/armures.py [id ...]      # armures + textures (+ copies blockbench/)
python3 tools/caravanes_chevaux/cheval_secours.py        # cheval de secours, 8 robes, 11 animations
python3 tools/caravanes_chevaux/rendu.py --out <dossier> --secours --verif --planches --nu \
        [--externe <dossier assets/autonomous_colored_horses>] [--references <dossier ref_<n>_*.png>]
```

- `chevlib.py` (atlas, peintres de textures, écriture .bbmodel), `motifs.py` (symboles 16 × 16), `squelette.py`,
  `armures.py`, `cheval_secours.py`, `robes.json`, `rig.py` (lecture geo/animations Bedrock et .bbmodel, poses, boîtes
  orientées), `rendu.py` (rendus par `tools/preview.py` et vérification).
- Sans `--externe`, seul le cheval de secours est utilisé (aucun fichier externe nécessaire). Le cheval externe n'est
  lu qu'en local, depuis le chemin donné : aucun de ses fichiers, morceaux ou conversions n'est dans le dépôt.
- Planches produites : `armure_<id>_externe.png` / `armure_<id>_secours.png` (repos et trot, 3/4 et profil),
  `chevaux_ensemble_*.png`, `chevaux_secours_nu.png` (8 robes), `chevaux_secours_animations*.png`,
  `chevaux_comparaison_*.png` (références 1 à 5), `chevaux_verification.txt`.

## 8. Ce qui n'est pas testé

- Aucun rendu en jeu : seuls les rendus locaux (`tools/preview.py`) et la mesure géométrique ont été faits ; le
  branchement (moteur de l'équipe B, retournement de X, pleine lumière des `glow*`) reste à vérifier en jeu.
- Les yeux lumineux sont posés à l'emplacement estimé de l'œil des robes externes (à ±0,3 px près).
- Les animations du cheval de secours n'ont été vues qu'en planches fixes, pas en mouvement ni avec les fondus.
- Les contacts « crins » sur le cheval externe (toupet sous le frontal, mèches contre le crinet droit au petit galop,
  queue contre le galon de croupière pendant `TailSwish`) sont des parties souples qui passent à travers de moins
  d'un pixel ; non corrigés.
