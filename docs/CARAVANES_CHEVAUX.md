# Chevaux des caravanes (1.42.0) : armures et cheval de secours

## 1. Contrat des armures (à lire en premier)

Ce contrat lie les fichiers d'armure (équipe E) au moteur qui les dessine sur le cheval (équipe B), que ce cheval soit
le cheval externe (modèle Bedrock/GeckoLib lu à l'exécution depuis l'autre mod, jamais copié) ou notre cheval de secours
(`caravane_cheval.bbmodel`).

1. **Fichiers.** `assets/medievalships/models/entity/caravane_armure_<id>.bbmodel` (Blockbench, format « free », une
   seule texture, embarquée et aussi rangée en `textures/entity/caravane_armure_<id>.png`, **au plus 512 × 512** :
   256 × 256 jusqu'à la 1.47.0, 256 × 256 ou 512 × 256 depuis les bardes de la 1.48.0). Copies d'édition dans
   `blockbench/`.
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
9. **Vecteurs de test** (barde royale de la 1.48.0 ; coins au repos après la chaîne de repos de l'os, repère brut ;
   `CaravanModelTest`). `chanfrein_front` est inchangé ; `crinet_g1` est la deuxième des cinq lames ; `bricole_g`
   remplace `collier_oblique_g` (le collier est devenu poitrail et bricole) ; `caparacon_g` est raccourci (les pans
   pendent dessous) ; `pan_g3` est le premier pan arrière gauche.

   | Élément (os) | from → to | rotation / origin | coins au repos (min → max) |
   |---|---|---|---|
   | `chanfrein_front` (`Skull`) | (−25,139 ; 41,399 ; −3,2) → (−20,939 ; 42,799 ; 3,2) | (0, 0, 28,5) / (−23,039 ; 42,099 ; 0) | (−28,835 ; 36,740 ; −3,2) → (−24,825 ; 40,646 ; 3,2) |
   | `crinet_g1` (`MainNeck1`) | (−23,956 ; 34,078 ; −3,66) → (−22,356 ; 36,328 ; −3,31) | 0 | (−19,144 ; 34,808 ; −3,66) → (−16,633 ; 37,557 ; −3,31) |
   | `bricole_g` (`FrontLeft`) | (−9,360 ; 30,55 ; −10,15) → (−4,640 ; 31,65 ; −9,8) | (0, 0, 53,616) / (−7,0 ; 31,1 ; −9,975) | (−8,843 ; 28,874 ; −10,15) → (−5,157 ; 33,326 ; −9,8) |
   | `caparacon_g` (`Middle`) | (−2 ; 20,6 ; −9) → (15,9 ; 31,33 ; −8,65) | 0 | identiques (os non tourné au repos) |
   | `pan_g3` (`Middle`, pan) | (−1,925 ; 14,0 ; −9,27) → (1,505 ; 21,2 ; −9,145) | 0 / (−0,21 ; 21,2 ; −9,208) | identiques au repos (pan pendant) |

   La plaque `chanfrein_front` doit couvrir le front, juste devant les oreilles ; `crinet_g1` tombe sur le côté gauche
   de l'encolure ; `bricole_g` monte de l'aile du poitrail gauche vers le garrot (élément tourné sur un os non
   tourné) ; `caparacon_g` couvre le flanc gauche de l'épaule à la croupe ; `pan_g3` pend sous lui, sous la sangle.
10. **Pans de tissu flottants (1.48.0).** Un élément dont le nom commence par `pan_` est un pan de tissu qui flotte avec
    l'allure. Il est rangé, comme les autres, directement dans le groupe de son os (pas de sous-groupe). Il pend **au
    repos** (dessiné tel quel quand rien ne bouge) et tourne autour de son **`origin`**, qui est son point
    d'attache : le milieu de son bord haut. Le moteur (`BbModel(json, …, true)`, `ArmorCloth.java`) en fait un os
    enfant de l'os du groupe, pivot = `origin`, et lui ajoute à chaque image une rotation (rx, 0, rz) en degrés, dans
    la convention du point 5 :
    - pan de côté (plus mince en z qu'en x) : côté s = −1 à gauche (z < 0), +1 à droite ; **évasement** rx = −s·f, f de 0 à
      32° (`MAX_FLARE`), toujours vers l'extérieur ; **traîne** rz de −14° (`MIN_TRAIL`, bas vers l'avant) à +26°
      (`MAX_TRAIL`, bas vers l'arrière) dans son plan ; un pan dont l'`origin` est devant x −5 (`FRONT_X`, sur les
      épaules) s'évase de 0,55 × (`FRONT_FLARE`), soit 17,6° au plus ;
    - pan de devant ou de derrière (plus mince en x) : vers l'extérieur autour de Z seulement, jamais vers le cheval
      (aucune des 10 bardes n'en a).

    Une armure doit donc laisser ses pans libres de toute pièce et du corps dans ce cône (`rendu.py --verif --pans`
    les pose à (0, −14), (0, 26), (32, −14), (32, 0), (32, 26) sur toutes les animations). Les pans d'un côté sont
    en deux couches alternées (|z| 9,145–9,27 et 9,02–9,145 en arrière, 9,27–9,395 et 9,395–9,52 sur les épaules),
    espacés de 0,15 px, pour ne pas se toucher en flottant. Un moteur qui ne connaît pas la convention les dessine pendants : ils
    restent à leur place.

## 2. Os porteurs

| Os (nom exact) | Pièces |
|---|---|
| `Skull` | chanfrein (plaque de front, plaque du nez à arête, bout du nez, bords rabattus), oeillères (sourcil et garde avant), gardes de joue festonnées ; bride de cuir (montants, muserolle, anneaux de mors) ; ornement frontal du thème (fleuron à gemme, pointe, rameau fleuri, cristal serti, lunettes, évent lumineux, plumes et pierre, crâne, cornes et crête d'os) ; yeux lumineux, runes du chanfrein |
| `MainNeck1` | crinet : cinq lames articulées de chaque côté (imbriquées, à gauche contre l'encolure, à droite hors des crins) ; ornements et cristaux de crinière |
| `BaseFront` | courroie de la bricole au garrot et sa boucle |
| `FrontLeft`, `FrontRight` | une moitié du poitrail par épaule : plaque de poitrail, partie intérieure relevée, lèvre du haut, aile festonnée sur l'épaule ; bricole (courroie de l'aile au garrot) ; bossette d'épaule du thème (rosette, pointe, feuilles, cristal, rouage, pierre, chaîne, étoile, griffe) ; pistons, chaîne, lierre, plaques d'os, rouages du poitrail |
| `Middle` | caparaçon (partie avant sur les épaules, partie arrière jusqu'à la croupe, dessus) ; **16 pans `pan_*`** (3 + 5 de chaque côté) ; flançois (plaque de flanc à motif repoussé) ; sellette à clefs, traits et crochets, avaloire ; runes et symboles lumineux |
| `Base` | croupière de plaques : côtés festonnés, biseaux, dessus à arête, ornement de croupe du thème (fleuron, pointes, feuillage, cristaux, tuyaux et manomètre, évents et cheminée, mousse, crâne, cristal, crête d'os) |
| `FrontLeftShin`, `FrontRightShin`, `Bone6`, `Bone13` | jambières (canons avant et arrière) |
| `HoofFrontLeft`, `HoofFrontRight`, `HoofBackLeft`, `HooftBackRight` | cerclage lumineux des sabots (archimage) — `HooftBackRight` est bien orthographié ainsi dans le cheval externe |

Autorisés par le squelette mais inutilisés : `Mane`, `Bone11` (`squelette.PORTEURS`). Le poitrail est réparti sur
trois os : la courroie au garrot suit `BaseFront`, chaque moitié suit son épaule ; le milieu du poitrail reste libre
parce que la gorge y descend quand la tête s'abaisse et que les épaules pivotent fortement au galop. La croupière
s'arrête à x 16,2 : l'arrière de la croupe (jusqu'à x 17,06 sur le cheval externe) est balayé par le tronçon de queue
du cheval externe (`Bone11`, 10 px, presque en travers en fouettant, relevé en cabrant), qu'aucune plaque ne peut
éviter.

**Superposition sans traversée.** Chaque couche est posée hors de l'espace que le corps balaie, pendant les allures,
dans le repère de l'os qui la porte, et deux couches portées par deux os différents sont écartées d'au moins leur
mouvement relatif : caparaçon sur `Middle` à |z| 8,95–9,25 sur les épaules et 8,65–9,0 en arrière (les cuisses
balaient jusqu'à 8,6), de y 20,6 au dos ; pans sous lui (y 14,0–21,2), à 9,02–9,27 en arrière et 9,27–9,52 sur les
épaules ; flançois à 9,56–9,88 ; croupière sur `Base` à 9,36–9,71 par-dessus, à partir de x 3,4 (2,4 px derrière le
flançois, pour le mouvement relatif `Middle`/`Base`) ; poitrail sur les épaules à 9,8–10,5, ses ailes par-dessus
l'avant du caparaçon et au-dessus des pans de devant (bas des ailes y 23,4) ; traits par-dessus le caparaçon, sur le
même os. Le dessus du caparaçon (`Middle`, de x −3 à 3) passe sous la croupière.

## 3. Les 10 bardes (1.48.0)

Depuis la 1.48.0, chaque armure est une barde médiévale de thème, faite des pièces de la barde de guerre
(générateur `armures.py`, peintres `bardes.py`) :

- **chanfrein** de plaque sur la tête : plaque de front et plaque du nez à arête, rivets, bords rabattus, oeillères,
  gardes de joue festonnées, bride de cuir à anneaux, ornement frontal du thème ;
- **crinet** : cinq lames articulées de chaque côté de l'encolure, chacune un peu plus en dehors que la précédente ;
- **poitrail** : plaque devant chaque épaule (le milieu reste libre pour la gorge), aile festonnée sur l'épaule,
  bricole de cuir jusqu'au garrot, bossette d'épaule du thème ;
- **flançois** : plaque de flanc à motif repoussé (emblème du thème : jamais un nom de faction, jamais un écusson de
  bannière) ;
- **croupière** de plaques : côtés festonnés, biseaux, dessus à arête, ornement de croupe ;
- **caparaçon** de tissu sous les plaques, galon et liseré, et sous lui **16 pans** (`pan_*`) bordés, à motif brodé,
  bas découpé selon le thème, doublure, franges ou festons, qui flottent avec l'allure (§1, point 10) ;
- **harnais** : sellette à clefs, traits et crochets, avaloire, sangles et boucles ; jambières et sabots pour certains
  thèmes.

Métal (acier, fer noirci, cuir bouilli, émail, laiton, bronze, or, os) et tissu sont peints à part : plaques à
dégradé bombé, arête, rivets à reflet, bords d'une autre matière, usure ; tissu à plis, galon, motif brodé cerné.

| id | cubes | dont `glow*` | robe externe | robe de secours | Barde |
|---|---|---|---|---|---|
| `royale` | 106 | 0 | `5_v_brown` (bai) | `bai` | acier poli bordé d'or, rivets d'or ; pans bleu roi et ivoire à fleurs de lys, bas arrondi, franges d'or ; lion repoussé ; fleuron à gemme rubis au front et sur la croupe, rosettes aux épaules |
| `guerrier` | 109 | 0 | `5_v_brown` (bai) | `bai_fonce` | fer noirci, gros rivets de laiton ; pans rouge sang et noir à croix, bas pointu ; épées croisées repoussées ; pointes au front, aux épaules et sur la croupe |
| `druide` | 117 | 0 | `1_v_white` (blanc) | `blanc` | cuir bouilli bordé de bronze ; pans vert mousse et brun en feuille, franges vertes ; arbre repoussé ; rameau fleuri au front, feuilles aux épaules, feuillage et fleur sur la croupe |
| `arcanique` | 118 | 16 | `3_v_black` (noir) | `noir` | émail violet bordé d'acier ; pans violets à étincelles, bas pointu ; étoile repoussée ; cristal serti au front, yeux, runes du chanfrein, des flançois et de la croupe, cristaux des épaules, de la crinière et de la croupe, lumineux |
| `ingenieur` | 136 | 0 | `4_v_chestnut` (alezan) | `alezan` | laiton bordé de cuivre ; pans prune et brun à rouages ; engrenage repoussé ; grosses lunettes à verres, rouages aux épaules et au poitrail, tuyaux de cuivre et manomètre sur la croupe, jambières |
| `industrielle` | 141 | 5 | `2_v_gray` (gris) | `gris` | plaques noires bordées d'or, gros rivets ; pans noirs carrés à bandes d'or ; roue enflammée repoussée ; évent lumineux au front, rouages dorés, pistons, roue enflammée lumineuse des flançois, évents lumineux et cheminée sur la croupe, jambières |
| `ruines` | 116 | 6 | `7_v_buckskin` (isabelle) | `isabelle` | bronze vert-de-gris bordé de pierre ; pans ocre et turquoise à spirales, franges d'os ; visage repoussé ; plumes et pierre au front, runes turquoise lumineuses des flançois et de la croupe, mousse et cristaux lumineux sur la croupe |
| `corsaire` | 129 | 0 | `3_v_black` (noir) | `noir` | fer noir bordé d'or ; pans noirs et rouges à losanges, franges d'or ; crâne repoussé ; crâne au front et sur la croupe, chaîne d'or au poitrail, jambières rouges |
| `archimage` | 120 | 18 | `3_v_black` (noir) | `noir` | or bordé d'émail violet ; pans violets et or à étincelles, bas en vague ; étoile repoussée ; cristal du front, étoiles des épaules, symboles des flançois, cristal de croupe et sabots, lumineux |
| `chasseur_dragons` | 146 | 2 | `6_v_roan` (rouan) | `rouan` | plaques d'os bordées de cuir rouge ; pans rouges et sombres à écailles, bas en crocs ; dragon repoussé ; cornes et crête d'os au front, griffes aux épaules, plaques d'os sur la bricole, crête d'os sur la croupe, yeux incandescents, jambières d'os |

Les accessoires de thème sont des pièces ajoutées (`armures.py`, fonctions `frontal_*`, `bosse_*`, `epaule_*`,
`croupe_*`, `extra_*`). Textures peintes par le générateur (pixel-art maison, aucune image téléchargée, rien du cheval externe).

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

Source unique : `tools/caravanes_chevaux/robes.json`. Le mod externe a deux robes inutilisées par défaut (`8_v_paint`,
`9_v_palomino` : proposées au choix depuis la 1.44.0). Le cheval de référence 2 est bai foncé : la robe externe la plus
proche est `5_v_brown`.

### 4 bis. Robe choisie par le propriétaire (1.44.0)

`/caravane robe <robe> [marques]` (ou `CaravanApi.setCoat`) remplace la robe de la table ci-dessus pour les caravanes de
ce joueur. Les chemins sont dans `chevaux.json` → `robes_au_choix` :

- `externe` : les dix robes `<n>_v_<robe>` du cheval externe, **référencées** (lues à l'exécution dans le mod de chevaux,
  jamais copiées ; absentes : la robe propre de la caravane) ;
- `secours` : nos dix robes du cheval de secours `caravane_cheval_<robe>.png` ; `pie` et `palomino` sont nouvelles
  (générées par `tools/caravanes_chevaux/robes_144.py`, qui réutilise le peintre de `cheval_secours.py` et vérifie les
  UV du modèle livré) ;
- `marques_secours` : nos calques de marques `caravane_cheval_marques_{balzanes,plages,neige,mouchete}.png` (128 × 128,
  transparents hors des marques, même patron UV), dessinés par-dessus la robe (couche translucide, même pose).

Le cheval provisoire intégré (UV vanilla) prend la robe vanilla la plus proche (`horse_<couleur>`) et les calques
vanilla `horse_markings_<white|whitefield|whitedots|blackdots>` (référencés). Le cheval externe n'a pas de marques.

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
- **Réactions aux changements d'allure** (1.42.0 ; mêmes noms que sur le cheval externe, jouées une fois, superposées
  à l'allure par le moteur) :
  - `HeadToss` (1 s) : l'encolure se relève d'un coup, la tête est lancée en l'air puis rabattue, oreilles en arrière,
    petit coup de queue ;
  - `SpeedUp` (1,04 s) : élan vers l'avant : le corps se porte en avant sur ses membres (sabots en place), l'encolure
    s'allonge, le nez se tend, la queue se relève ;
  - `SlowDown` (1,2 s) : encolure et tête qui se relèvent, poids reporté vers l'arrière, antérieurs arc-boutés ;
  - `Rear` (2,5 s) : cabrage (corps relevé jusqu'à 39°), les antérieurs battent l'air en alternance, retour au sol
    amorti. Le moteur le joue à 30 % d'amplitude (les antérieurs quittent alors le sol de quelques pixels) ;
  - `Pawning` (1,125 s) : l'antérieur gauche gratte le sol (levé, frappe vers l'avant, raclement vers l'arrière),
    encolure basse.

  Le corps tourne autour de l'appui des postérieurs, qui restent au sol (écart ≤ 0,26 px) ; aucun sabot posé ne
  s'enfonce de plus de 0,25 px et les membres ne se touchent pas. La tête ne fléchit pas de plus de 5° sur l'encolure
  (avec les 3° du galop, on reste sous les 8,5° au-delà desquels le crinet des armures entre dans la tête) : elle se
  rabat surtout par l'encolure. Au cabrage, les épaules ne passent pas 22° vers l'avant (au-delà, le médaillon
  d'épaule touche le crinet). Le minutage et l'esprit
  s'inspirent des animations du cheval externe, regardées en local ; les poses et les clés sont les nôtres
  (`cheval_secours.py`, fonctions `_headtoss` … `_pawning`).
- **Sens des allures** (corrigé en 1.42.0 après mesure de l'équipe B, qui voyait le cheval reculer) : sabot posé, le
  membre recule sous le corps ; sabot levé (genou ou jarret plié), il revient vers l'avant. Mesure locale du sabot dans
  le repère du corps (`x` brut, vers l'arrière positif), vitesse naturelle = vitesse moyenne des sabots posés :
  `Walk` +0,082, `Trot` +0,110, `Canter` +0,223, `Gallop` +0,367 bloc/tick (en avant), `WalkingBackwards` −0,054
  (en arrière). Pour chaque membre de chaque allure, le sabot posé recule et le sabot levé avance. Les phases du galop
  ont aussi été recalées pour que les sabots avant et arrière d'un même côté ne se croisent plus (écart minimal
  1,9 px), celles du petit galop pour que le postérieur droit revienne lui aussi vers l'avant pendant qu'il est levé.
- **Gestes du cheval compagnon** (1.46.0 ; docs/CARAVANES.md, « Le cheval compagnon ») :
  - `EatingHalfHeight` (1,6 s, en boucle) : il mange dans la main. L'encolure baisse à mi-hauteur (30°, comme
    `Sniff`), la tête mâche par petits hochements, les oreilles sont détendues, un coup de queue.
  - `Petted` (1,8 s, une fois) : flatté. Oreilles en avant (12°), deux hochements de tête contents, la queue balance
    doucement.
  - `Spook` (1,2 s, une fois) : peur. L'encolure se relève d'un coup (−13°), le nez se lève, les oreilles se couchent
    en arrière (−26°), la queue se serre, puis tout revient.

  Fonctions `_eating`, `_petted` et `_spook` de `cheval_secours.py`. Seuls l'encolure, la tête, les oreilles et la
  queue bougent ; la tête ne fléchit pas de plus de 5° sur l'encolure.
- **Ce que joue le moteur** (`HorseGait.care`, `HorseRig`) :
  - Le repas : l'animation `EatingHalfHeight` du modèle, tenue à 80 % de son amplitude.
    - Sur le cheval externe, c'est la sienne : tête à mi-hauteur.
    - Jamais `EatingLoop` : la tête irait au sol, entre les brancards.
  - La caresse et la peur : `Petted` et `Spook` si le modèle les a.
  - Le salut : `HeadToss` à 50 %.
  - Sans ces animations (le cheval externe n'a ni `Petted` ni `Spook`), des gestes procéduraux :
    - `~eat` : encolure basse, mâchoire, oreilles un peu en arrière ;
    - `~pet` : deux hochements, oreilles en avant ;
    - `~spook` : tête haute, oreilles couchées.
  - Le regard vers un monstre, une explosion ou le propriétaire (`~look`) se pose par-dessus : encolure ±14°, tête
    ±5° en lacet.
  - Les rotations en lacet ne sont pas inversées sur le cheval Bedrock : mesuré, un lacet positif tourne le nez vers
    la gauche sur les deux chevaux.
  - Rien n'est copié du cheval externe : ses animations sont lues à l'exécution, s'il est installé.

## 6. Vérification de non-traversée

Faite en LOCAL par `rendu.py --verif` : le geo et les animations du cheval externe sont lus depuis un chemin donné en
argument (jamais copiés), convertis en mémoire ; chaque cube du cheval et de l'armure devient une boîte orientée posée
par la chaîne animée des os, et la profondeur d'interpénétration est mesurée (axes séparateurs) à 24 instants de chaque
animation (tolérance 0,05 px). Trois familles : **corps** (doit être nul), **crins** (crinière, toupet, queue : parties
souples, indiquées à part), **armure** (pièces de deux os différents entre elles).

Résultats des bardes 1.48.0 (10 armures × 2 chevaux, détail dans `chevaux_verification.txt` à côté des planches ;
les écarts avec la 1.46.0 sont dits dans la cellule) :

| Animations | Cheval externe | Cheval de secours |
|---|---|---|
| Repos (sans animation) | 0 traversée | 0 traversée |
| `StandIdle`, `Walk`, `Trot`, `Canter`, `Gallop` (50 cas) | **corps 0**, **armure 0** ; crins ≤ 1,2 px (toupet) | **corps 0**, **armure 0** ; crins 0,25 px (toupet) |
| `WalkingBackwards`, `Sniff` | corps 0, armure 0 ; crins ≤ 1,1 px (toupet) | corps 0, armure 0 ; crins 0,25 px |
| `TailSwish` | corps 0, armure 0 (croupière arrêtée à x 16,2 : le tronçon de queue passe derrière) ; la queue effleure le bord arrière du caparaçon (0,9 px) | corps 0, armure 0 ; crins 0,25 px |
| `HeadShake` | l'œil lumineux effleure l'encolure au bout du mouvement (arcanique, chasseur de dragons : 0,13 px) ; ailleurs 0 ; armure 0 | corps 0, armure 0 |
| `TurnLeftCycle`, `TurnRightCycle` | corps 0 ; armure : le biseau de la croupière (`Base`) touche le haut du caparaçon droit (`Middle`) au milieu du virage (0,22 px ; 0,39 px en 1.46.0) | corps 0, armure 0 |
| `HeadToss`, `SpeedUp`, `Pawning` | corps 0, armure ≤ 0,08 px (biseau de croupière, `SpeedUp`) ; crins ≤ 1,1 px (toupet) | **corps 0**, **armure 0** ; crins 0,25 px |
| `SlowDown` | animation entière : le dos se plie, la croupière (`Base`) entre dans le caparaçon (`Middle`) : ≤ 0,58 px contre le corps (0,94 en 1.46.0), ≤ 0,82 px entre pièces (1,06) ; encolure et tête seules : 0 | **corps 0**, **armure 0** |
| `Rear` entier | animation entière : dos plié (caparaçon contre la croupe ≤ 1,40 px, entre pièces ≤ 0,15 px ; 0,82 en 1.46.0) ; encolure et tête seules : les lames basses du crinet touchent les joues (≤ 0,63 px, comme en 1.46.0) | **corps 0**, **armure 0** |
| `Rear` à 30 % (comme le moteur) | corps 0, armure 0 ; crins ≤ 1,1 px | **corps 0**, **armure 0** |
| `EatingHalfHeight` (1.46.0) | la sienne : corps 0, armure 0 ; crins ≤ 0,62 px (toupet) | la nôtre : **corps 0**, **armure 0** ; crins 0,25 px |
| `EatingHalfHeight` à 80 % (comme le moteur) | corps 0, armure 0 ; crins ≤ 0,75 px | **corps 0**, **armure 0** ; crins 0,25 px |
| `Petted`, `Spook` (1.46.0) | absentes (gestes procéduraux) | **corps 0**, **armure 0** ; crins 0,25 px |

Réactions : `rendu.py --verif` les mesure aussi ; `Rear@0.3` est `Rear` à 30 % d'amplitude (rotations, translations et
écart d'échelle de chaque os multipliés par 0,3). Le moteur ne superposant que l'encolure et la tête (mélangées à
l'allure), deux mesures locales de plus ont été faites (scripts hors dépôt, même méthode) : réactions limitées au
sous-arbre de l'encolure, et chaque allure requise + chaque réaction (encolure et tête, ajoutées, deux calages de
phase), soit 50 combinaisons par armure. Cheval de secours : 0 traversée partout.

Gestes du compagnon (1.46.0) : `rendu.py --verif` mesure `EatingHalfHeight`, `EatingHalfHeight@0.8` (à 80 %, comme le
moteur), `Petted` et `Spook` sur les 10 armures. Les 60 cas (20 par animation du repas, 10 pour chacune des deux
autres) donnent **corps 0** et **armure 0**. L'`EatingLoop` du cheval externe n'est pas mesurée : le moteur ne la joue
jamais. Planche `chevaux_secours_compagnon_royale.png` (avec `--nu`) : repas, repas à 80 %, caresse, peur, en armure
royale.

Contacts « crins » (parties souples) : le toupet du cheval externe est sous la plaque de front (jusqu'à 1,2 px au trot,
caché par la plaque), celui du cheval de secours de 0,25 px ; la queue du cheval externe passe sur le bord arrière du
caparaçon pendant `TailSwish`.

Pans de tissu (1.48.0, `--pans`) : chaque pan est posé à ses angles extrêmes (évasement 0 ou 32°, 17,6° pour ceux des
épaules ; traîne −14°, 0 ou +26°) sur toutes les animations. Cheval de secours : **0** partout (aussi en JUnit,
`HorseArmorClothTest`, 336 poses × 5 angles). Cheval externe : corps 0 ; armure : en `SlowDown` entier, le premier pan
de l'épaule évasé et ramené en avant effleure l'aile du poitrail (0,13 px ; le moteur ne joue `SlowDown` qu'à 60 % au
plus) ; crins : en traîne de +26° pendant `TailSwish`, la queue passe sur le dernier pan (1,7 px, partie souple).

## 7. Générateurs et commandes

Tout est reproductible depuis `tools/caravanes_chevaux/` (Python 3, numpy, Pillow) :

```sh
python3 tools/caravanes_chevaux/armures.py [id ...]      # armures + textures (+ copies blockbench/)
python3 tools/caravanes_chevaux/cheval_secours.py        # cheval de secours, 8 robes, 19 animations
python3 tools/caravanes_chevaux/rendu.py --out <dossier> --secours --verif --pans --planches --nu \
        [--externe <dossier assets/autonomous_colored_horses>] [--references <dossier ref_<n>_*.png>] \
        [--armures royale,guerrier,...] [--vues 3q_g,profil_g,face,arriere]
python3 tools/caravanes_chevaux/parure.py                # parure 1.47.0 (plumet, fleurs, grelots)
```

- `chevlib.py` (atlas, peintres de textures, écriture .bbmodel), `bardes.py` (1.48.0 : peintres des bardes, plaques,
  lames, boucles, pans, sangles), `motifs.py` (symboles 16 × 16), `squelette.py`,
  `armures.py`, `cheval_secours.py`, `robes.json`, `rig.py` (lecture geo/animations Bedrock et .bbmodel, poses, boîtes
  orientées), `rendu.py` (rendus par `tools/preview.py` et vérification).
- Sans `--externe`, seul le cheval de secours est utilisé (aucun fichier externe nécessaire). Le cheval externe n'est
  lu qu'en local, depuis le chemin donné : aucun de ses fichiers, morceaux ou conversions n'est dans le dépôt.
- Planches produites : `armure_<id>_externe.png` / `armure_<id>_secours.png` (repos, trot et galop, en 3/4 et de
  profil, cadrage serré), `chevaux_ensemble_*.png` (repos et galop des 10 armures), `chevaux_secours_nu.png`
  (8 robes), `chevaux_secours_animations*.png`, `chevaux_secours_reactions*.png` (réactions, nu et en armure royale),
  `chevaux_comparaison_references_1_5.png` (références 1 à 5 à côté du rendu, même cadrage),
  `chevaux_verification.txt`.

## 7 bis. Parure (1.47.0)

`models/entity/caravane_parure.bbmodel`, généré par `python3 tools/caravanes_chevaux/parure.py`, suit le contrat des
armures (§1) : groupes `Skull` (plumet, deux plans croisés derrière le haut du front), `MainNeck1` (trois fleurs de
chaque côté de l'encolure : à gauche contre l'encolure, à droite sur les crins), `FrontLeft` / `FrontRight` (deux
grelots devant chaque épaule, sous la bande du poitrail). Une texture par pièce (0 plumet, 1 à 3 fleurs, 4 grelots) :
le fichier n'embarque que des silhouettes dessinées par le générateur (aperçu Blockbench) ; le jeu dessine chaque
pièce avec une texture vanilla lue à l'exécution (`item/feather`, la texture de la fleur, `item/bell`). Cotes choisies
hors de l'espace balayé par l'encolure et les épaules ; aperçu local : le cheval de secours au repos, au galop et
en train de manger.

1.48.0 : la parure laisse la place aux bardes et inversement. Les fleurs sont à |z| 4,0 (gauche) et 5,85 (droite),
hors des lames du crinet, rapprochées et remontées sur l'encolure (la dernière au-dessus du poitrail) ; les grelots
sont sous la plaque de poitrail (y 23,0). Mesuré (scripts hors dépôt, même méthode qu'au §6) : aucun plan de la
parure n'entre dans une pièce des 10 bardes, au repos et sur les allures, `HeadShake`, `Rear`, le repas et les
virages, sur les deux chevaux ; contre le corps, la parure fait aussi bien ou mieux qu'en 1.47.0 (fleurs ≤ 0,82 px au
lieu de 2,49 dans les gestes du cheval externe hors caravane ; plumet planté dans le crâne, exprès).

## 8. Ce qui n'est pas testé

- 1.48.0 : les bardes n'ont été vues en jeu que sur le cheval de secours (le cheval externe n'est pas dans la CI) ; sur
  le cheval externe, seulement en rendu local et en mesure. Les pans flottants n'ont été vus en jeu qu'au trot et au
  galop en ligne droite (une capture) ; virages et freinages ne sont mesurés que par les bornes des angles.

- Aucun rendu en jeu de notre côté : seuls les rendus locaux (`tools/preview.py`) et la mesure géométrique ont été
  faits. L'équipe B a validé le contrat sur la version précédente (trois vecteurs de test à 0,001 px près sur les deux
  chevaux, `glow*` en pleine lumière) ; cette version (nouvelles pièces, nouveaux vecteurs) reste à revoir dans son
  moteur et en jeu.
- Les yeux lumineux sont posés à l'emplacement estimé de l'œil des robes externes (à ±0,3 px près).
- Les animations du cheval de secours n'ont été vues qu'en planches fixes, pas en mouvement ni avec les fondus.
- Réactions (`HeadToss`, `SpeedUp`, `SlowDown`, `Rear`, `Pawning`) : la superposition par le moteur (os retenus, poids
  du mélange, `Rear` raccourci) n'a pas été vue ; la somme allure + réaction n'a été mesurée qu'en ajoutant les
  rotations de l'encolure et de la tête. Joués en entier sur le cheval externe, `SlowDown` et `Rear` plient le dos et
  font entrer la housse de croupe dans le caparaçon (≤ 1,4 px) : à ne pas jouer en entier sur ce cheval (encolure et
  tête seules, ou `Rear` à 30 %, sont propres sauf `Rear` entier, crinet contre les joues 0,65 px). Sur ce cheval,
  ajouter les rotations de l'encolure et de la tête de la réaction à celles de l'allure fait passer les oreilles (qui
  bougent dans les deux animations) dans la plaque de front (≤ 1,4 px), et `SlowDown` au galop pousse le crinet contre
  le médaillon d'épaule (0,43 px) : mieux vaut y remplacer les oreilles par celles de la réaction, ou mélanger par
  poids plutôt qu'additionner. Le cheval de secours n'a pas ce défaut (0 traversée en addition).
- Les contacts restants hors allures requises (housse contre caparaçon en virage sur place, œil lumineux contre
  l'encolure au bout de `HeadShake`, toupet sous la plaque de front, queue sur le caparaçon pendant `TailSwish`) ne
  sont pas corrigés : ils restent sous 1,4 px et concernent des pièces cachées ou des parties souples.
- Les nouvelles cotes (caparaçon plein, collier sur trois os, grosses lunettes) n'ont été mesurées que sur le cheval
  externe et le cheval de secours tels qu'ils sont lus ici ; une autre version du cheval externe peut demander de
  reprendre les écarts.
- Le sens des allures du cheval de secours a été mesuré sur les positions des sabots (planches fixes et calcul), pas
  vu en mouvement en jeu.
- Gestes du compagnon (1.46.0) :
  - en jeu, seul le repas du cheval de secours est capturé (`caravanes_146_cheval_mange`) ;
  - la caresse, la peur et le regard ne sont vérifiés que par les noms joués côté client et par JUnit
    (`HorseCareAnimTest`) ;
  - sur le cheval externe, les gestes n'ont été vus qu'en rendu local.

## 9. Bardes, pans de tissu et choix de l'armure (1.48.0)

### Les bardes

Les 10 armures sont refaites en bardes médiévales de thème (§3) : `armures.py` (pièces) et `bardes.py` (peintres :
plaques bombées à arête, rivets, lames, bords d'une autre matière, usure, boucles, sangles, pans brodés à franges ou
festons). Le contrat (§1) ne change pas, sauf la taille de texture (au plus 512 × 512) et les pans (§1.10). Rien du
cheval externe : ni texture ni géométrie ; les bardes se posent sur ses os à l'exécution.

Mesures (avant = 1.47.0, après = 1.48.0 ; quads = faces dessinées, textures non vides) :

| id | éléments avant | après | quads avant | après | pans | `glow*` | texture avant | après |
|---|---|---|---|---|---|---|---|---|
| `royale` | 111 | 106 | 608 | 504 | 16 | 0 | 256 × 256 (39 Ko) | 256 × 256 (73 Ko) |
| `guerrier` | 106 | 109 | 578 | 522 | 16 | 0 | 256 × 256 (38 Ko) | 256 × 256 (84 Ko) |
| `druide` | 117 | 117 | 644 | 570 | 16 | 0 | 256 × 256 (43 Ko) | 512 × 256 (91 Ko) |
| `arcanique` | 122 | 118 | 614 | 536 | 16 | 16 | 256 × 256 (42 Ko) | 512 × 256 (75 Ko) |
| `ingenieur` | 139 | 136 | 772 | 684 | 16 | 0 | 256 × 256 (41 Ko) | 512 × 256 (74 Ko) |
| `industrielle` | 144 | 141 | 806 | 689 | 16 | 5 | 256 × 256 (34 Ko) | 256 × 256 (75 Ko) |
| `ruines` | 119 | 116 | 631 | 544 | 16 | 6 | 256 × 256 (43 Ko) | 512 × 256 (87 Ko) |
| `corsaire` | 154 | 129 | 866 | 634 | 16 | 0 | 256 × 256 (37 Ko) | 512 × 256 (83 Ko) |
| `archimage` | 129 | 120 | 701 | 578 | 16 | 18 | 256 × 256 (42 Ko) | 512 × 256 (76 Ko) |
| `chasseur_dragons` | 159 | 146 | 886 | 734 | 16 | 2 | 256 × 256 (48 Ko) | 512 × 256 (96 Ko) |
| **total** | 1300 | 1238 | 7106 | 5995 | 160 | | 2,5 Mio | 4,25 Mio (RVBA) |

Moins de quads à dessiner (−16 %) ; plus de mémoire de texture (7 textures sur 10 en 512 × 256), sous la limite.

### Les pans de tissu

Convention au §1.10. Moteur : `ArmorCloth.java` (client).

- Lecture : `BbModel(json, null, null, true)` fait de chaque `pan_*` un os enfant de son groupe (pivot = `origin`) ;
  `HorseRig.Armor.pans` garde la liste (côté, devant ou derrière, rang le long du flanc) une fois pour toutes.
- Un `ArmorCloth.Swing` par caravane (`CaravanAnim.cloth148`), avancé à chaque image animée : ressort amorti
  (1,1 oscillation par seconde, amortissement 0,42, pas fixe de 1/120 s) vers l'évasement 20° × v^1,6 (v = vitesse /
  0,26, au plus 1,2), la traîne 12° × v + l'accélération (bornée), le virage (le côté extérieur s'évase plus, ±10°) et
  le battement des foulées (3° au pas, 7° au trot, 9° au galop, onde qui court le long du flanc) ; bornes : évasement
  0–32° (17,6° pour les pans des épaules), traîne −14° à +26°.
- Rendu : les angles de chaque pan sont ajoutés à la pose de l'armure (pose de travail réutilisée, tableau de 2
  doubles réutilisé : rien n'est alloué par image). Seulement dans la distance des détails, quand le cheval est animé
  et hors mode « 1.44 » (`CaravanPerf.legacy`) ; sinon, et avec `armorCloth` à `false`, les pans pendent.

### Le choix de l'armure

`/caravane armure [<style> | auto | aucune]` (tout joueur, docs/CARAVANES.md « Armure du cheval (1.48.0) ») :
sauvegardé par propriétaire dans `CaravanData` (`armors` : UUID → `royale`… ou `aucune` ; `auto` efface l'entrée),
appliqué aux 10 caravanes, montré tout de suite sur celles qui sont dehors (`CaravanArmors`) ; synchronisé par une
donnée suivie de l'entité, `ARMOR_148C` (texte), enregistrée **la dernière**, après `CARGO` (1.47.0 B). Noms des
styles en français dans `fr_fr` et `en_us` (« Barde royale »…). Réglages `armorChoice` (serveur et client, `true` :
choix permis ; `false` : chacun la sienne, choix gardés) et `armorCloth` (client).

### Tests

- JUnit : `HorseArmorClothTest` (les 10 bardes : 16 pans conformes à la convention ; un pan s'évase vers
  l'extérieur et traîne dans son plan ; balancement nul au repos, croissant avec l'allure, borné ; aucune pièce
  n'entre dans le cheval de secours, pans aux angles extrêmes compris, 21 animations × 16 instants),
  `HorseArmorStyleTest` (mots tapés, texte sauvegardé et armure portée par chaque caravane, noms dans les deux
  langues), `CaravanModelTest` (vecteurs du §1.9).
- En jeu (`CaravanArmorGameTest`, scénario `caravanes`) : les 10 bardes lues avec leurs 16 pans ; `/caravane armure`
  (liste, mot inconnu refusé, `guerrier` sauvegardé et lu par le client sur la caravane royale, `aucune`, `auto`,
  réglage coupé) ; la caravane royale à pleine vitesse (évasement et traîne lus côté client, pans posés à chaque
  image) ; parure 1.47 + barde royale, puis + barde du chasseur de dragons ; les 10 caravanes en rang. Captures :
  `caravanes_148_choix_guerrier`, `caravanes_148_choix_aucune`, `caravanes_148_galop`, `caravanes_148_parure_royale`,
  `caravanes_148_parure_armure`, `caravanes_148_<id>_face`, `_profil`, `_arriere` (10 × 3), `caravanes_148_rang`.
