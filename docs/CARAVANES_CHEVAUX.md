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
9. **Vecteurs de test** (barde royale de la 1.49.2, troisième passe ; coins au repos après la chaîne de repos de l'os,
   repère brut ; `CaravanModelTest`, mêmes valeurs à 0,001 px près avec `tools/caravanes_chevaux/rig.py`) : un élément
   tourné sur un os tourné (`chanfrein_front`), un élément de l'encolure tournée au repos (`cou_g1`, deuxième tranche
   gauche du couvre-crinière), un élément tourné sur un os non tourné (`epaule_biseau_g`, le biseau de l'épaule
   gauche), un élément simple (`caparacon_g`) ; `pan_g3` est le quatrième pan gauche.

   | Élément (os) | from → to | rotation / origin | coins au repos (min → max) |
   |---|---|---|---|
   | `chanfrein_front` (`Skull`) | (−27,437 ; 40,913 ; −3,35) → (−21,187 ; 41,163 ; 3,35) | (0, 0, 28,5) / (−24,312 ; 41,038 ; 0) | (−30,138 ; 35,097 ; −3,35) → (−25,432 ; 39,581 ; 3,35) |
   | `cou_g1` (`MainNeck1`) | (−25,136 ; 31,478 ; −5,25) → (−24,136 ; 37,078 ; −4,95) | 0 | (−21,466 ; 33,447 ; −5,25) → (−17,8 ; 38,796 ; −4,95) |
   | `epaule_biseau_g` (`FrontLeft`) | (−15,3 ; 30,355 ; −8,932) → (−5,2 ; 30,555 ; −6,91) | (−117,072, 0, −180) / (−10,25 ; 30,455 ; −7,921) | (−15,3 ; 29,509 ; −8,47) → (−5,2 ; 31,4 ; −7,372) |
   | `caparacon_g` (`Middle`) | (−17,6 ; 20,2 ; −9,27) → (3,2 ; 29,9 ; −9,03) | 0 | identiques (os non tourné au repos) |
   | `pan_g3` (`Middle`, pan) | (−12,72 ; 12,061 ; −9,59) → (−11 ; 21 ; −9,47) | (13,186, 0, 0) / (−11,86 ; 21 ; −9,53) | (−12,72 ; 12,283 ; −11,628) → (−11 ; 21,014 ; −9,472) (1.49.4 : la cloche, au repos) |

   La plaque `chanfrein_front` couvre le front de la testière, juste devant les oreilles ; `cou_g1` tombe sur le côté
   gauche de l'encolure ; `epaule_biseau_g` descend en biais du dessus de l'épaule gauche vers le haut du flanc
   (élément tourné sur un os non tourné) ; `caparacon_g` couvre le flanc gauche du poitrail à la selle ; `pan_g3` pend
   sous lui, devant l'épaule, son bas écarté du corps (la cloche de la 1.49.4, point 10).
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
    les pose à (0, −14), (0, 26), (32, −14), (32, 0), (32, 26) sur toutes les animations). Les 20 pans d'un flanc
    (1.49.2 : x −17,6 à 15,2, accrochés en y 21) sont en deux couches alternées (|z| 9,33–9,45 et 9,47–9,59), deux
    voisins se recouvrant de 0,08 px, pour ne pas se toucher en flottant. Un moteur qui ne connaît pas la convention les dessine pendants : ils
    restent à leur place.

    **Cloche (1.49.4).** Un pan de côté peut porter sa propre rotation d'élément (−s·i, 0, 0) autour de son `origin` :
    son inclinaison i, vers l'extérieur, de 8 à 20° (les 10 bardes : 11° sous le ventre, jusqu'à 17° devant le genou
    et 16° devant le jarret). Rien ne dépasse au-dessus du pivot (moins de 0,05 px), le milieu en x ne bouge pas, et
    sa longueur est choisie pour que son bas tombe à la hauteur voulue (L = hauteur ÷ cos i). Le moteur ajoute le
    flottement par-dessus, autour du même pivot : rotation finale Rz(t)·Rx(−s·f)·Rx(−s·i), soit (−s·(f + i), 0, t) ;
    `rendu.py --verif --pans` pose les pans de la même façon. Le bas des pans est plus bas devant (au genou) et
    derrière (au jarret) que sous le ventre (`pan_bottom`). Depuis la 1.49.4 aussi, au pas et au galop, un pan
    devant un membre s'ouvre de 0,5° et s'incline de 0,35° (devant ; 0,175° derrière) par degré dont ce membre avance
    (`ArmorCloth.LEG_OPEN`, `LEG_LEAN`, pans devant x −5 vers les antérieurs, derrière x 6 vers les postérieurs ;
    `HorseRig.legSwing1494`), dans les mêmes bornes (f ≤ 32°, 17,6° aux épaules ; t de −14° à +26°).

## 2. Os porteurs

Troisième passe (1.49.2) :

| Os (nom exact) | Pièces |
|---|---|
| `Skull` | testière de drap (plaque du front et du nez, biseaux, joues percées pour les yeux, côtés du nez) ou chanfrein (acier, os ; cuir pour l'ingénieur : plaque, ailes rabattues, garde-joues), garde-oreilles, mors ; ornement frontal du thème (fleuron à gemme, pointe, bois de cerf, cristal, lunettes, évent lumineux, plumes, boussole, cornes) ; yeux lumineux |
| `MainNeck1` | couvre-crinière : 13 tranches de chaque côté, de la nuque au garrot, à \|z\| 4,95–5,25, profondes au milieu de l'encolure, et crête (2 plaques par côté) au-dessus des crins ; drap, lames d'acier (guerrier, caravane industrielle) ou écailles (chasseur de dragons) |
| `FrontLeft`, `FrontRight` | une moitié du devant par épaule : poitrail en 3 colonnes (une bricole en travers au-dessus des antérieurs, puis plein jusqu'en bas sur le côté), coin, dessus et biseau de l'épaule jusqu'à x −5,2 ; glands aux coins (thèmes de drap) ou bossettes (acier) |
| `Middle` | caparaçon : un drap par flanc du poitrail à la selle (x −17,6 à 3,2), prolongé sous le dôme jusqu'à x 15,2 (`caparacon_arriere`), et **20 pans `pan_*`** par flanc ; flançois (guerrier) ; tapis de selle ; selle de guerre (jupe, siège, arçon et ses ailes, pommeau, troussequin enveloppant, étrivières, étriers, sangle et boucles) ; décalque lumineux du grand motif (thèmes lumineux) |
| `Base` | dôme de croupe : dessus, fente pour la queue, 4 marches de côté, 2 marches vers l'arrière ; panneau arrière en 5 colonnes de chaque côté de la fente (évasée en haut), côté de la croupe ; glands ; runes ou évents lumineux |
| `HoofFrontLeft`, `HoofFrontRight`, `HoofBackLeft`, `HooftBackRight` | cerclage lumineux des sabots (archimage) — `HooftBackRight` est bien orthographié ainsi dans le cheval externe |

Autorisés par le squelette mais inutilisés : `Mane`, `BaseFront`, `Bone11`, les canons (`squelette.PORTEURS`). Le
garrot reste nu sous la selle et son tapis : les épaules montent au galop et l'encolure y revient. Le milieu du
poitrail reste ouvert (|z| < 5,05 : la gorge y descend quand la tête s'abaisse ; sous y 24 entre les antérieurs, qui
avancent jusqu'en x −18 à |z| < 6,4). Entre le tapis et le dôme (x 3,2 à 5,8), le haut du flanc passe sous le dôme :
`Base` bouge par rapport à `Middle` (x −2,4 / +1,6, y −0,85 / +2,2, |z| ±0,3 sur le cheval externe).

**Superposition sans traversée.** Chaque couche est posée hors de l'espace que le corps balaie, pendant tout ce que le
moteur joue, dans le repère de l'os qui la porte, et deux couches portées par deux os différents sont écartées d'au
moins leur mouvement relatif :

- flanc du caparaçon sur `Middle` à |z| 9,03–9,27, de x −17,6 à 15,2 et de y 20,2 à 29,9 (28,6 derrière la selle, sous
  le dôme) ; les épaules balaient jusqu'à |z| 9,0 devant x 15,2 ; pans par-dessus son bas (accrochés en y 21, |z|
  9,33–9,59, bas du thème de y 11,2 à 16,2, remonté devant et derrière) ;
- poitrail à x −15,3..−15,05 : bricole à |z| 5,05–6,4 (y 24–25,5), plein à |z| 6,4–8 jusqu'en y 20,7 (à |z| ≥ 6,4 la
  jambe ne dépasse pas x −13,75 ; |z| 8 au plus : l'épaule s'écarte de près d'un pixel vers le flanc dans les
  virages) ; dessus de l'épaule à y 31,4–31,65, |z| 6,6–7,8, en arrière de x −13 (l'encolure descend devant) sauf un
  coin à |z| ≥ 7 ; biseau de |z| 6,9 à 8,9 ;
- couvre-crinière sur `MainNeck1`, son bas remonté vers le garrot (l'épaule, puis le poitrail quand la tête baisse au
  bivouac ou pour regarder) et vers la nuque (les joues de la testière) ;
- dôme sur `Base` de x 5,8 à 17,65, jusqu'à |z| 10,2 (son côté descend jusqu'en y 26,6) ; marches vers l'arrière au-dessus de la
  croupe (y 31,5 puis 30,6) ; panneau arrière à x 17,4–17,65, derrière la croupe (x 17,25), son milieu arrêté en y 23,5
  au-dessus des jarrets, ses coins (|z| 7,5–9,2, hors des jambes) jusqu'en y 17 ; côté de la croupe (|z| 9,85–10,1)
  arrêté en x 16,6 (la queue fouette le coin) ;
- fente de la queue : |z| < 2,0, évasée à |z| < 2,85 au-dessus de y 29,4 (le tronçon de queue du cheval de secours y
  passe dans `TailSwish`). Le tronçon du cheval externe (`Bone11`, 10 px) part presque en travers dans `TailSwish` et
  traverserait le panneau arrière (jusqu'à 1,26 px) : bardé, ce cheval ne joue plus `TailSwish` à l'arrêt
  (`HorseGait.tailSwish1492`, §6). Hors `TailSwish`, ce tronçon reste dans la fente.

## 3. Les 10 bardes (1.48.0, refaites en 1.49.2, quatrième passe en 1.49.4)

Troisième passe (1.49.2) : chaque armure est une **barde de tournoi qui habille tout le cheval** (générateur
`armures.py`, peintres `bardes.py`, motifs `motifs.py`). Les deux passes de la 1.48.0 avaient été refusées : un
caparaçon plat posé sur les flancs, l'avant et l'arrière nus.

- **caparaçon coupé à la selle** : devant, le **poitrail** (plein sur les côtés, ouvert entre les antérieurs, une
  bricole en travers, glands aux coins) et les **épaules** (dessus, coin, biseau) ; derrière, un **dôme de croupe** en
  marches douces qui descend en deux marches vers un **panneau arrière**, fente bordée pour la queue ; les flancs
  tombent en **20 pans** par côté (`pan_*`), bas découpé sous une bordure du thème (§1.10) ;
- **couvre-crinière** profond des deux côtés avec sa crête : drap, lames d'acier ou écailles ;
- **tête** : testière de drap percée pour les yeux (avec ses joues et les côtés du nez), ou chanfrein à garde-joues
  (acier, os ; cuir pour l'ingénieur) ; garde-oreilles ; ornement frontal (plumet permis, aucun fanion) ;
- **selle de guerre** sur un tapis qui cache la coupe : jupe, siège, arçon haut et ses ailes, pommeau, troussequin
  enveloppant, étrivières, étriers, sangle et boucles ;
- **textures** 256 × 256 : plis, semis de petits motifs, champs partis, hermine, bordures brodées, métal à reflets et
  rivets, écailles, lamelles, usure ; un grand motif de thème par flanc et sur la croupe. Aucun nom de faction, aucun
  écusson de bannière.

| id | cubes | dont `glow*` | robe externe | robe de secours | Barde |
|---|---|---|---|---|---|
| `royale` | 182 | 0 | `5_v_brown` (bai) | `bai` | bleu roi semé de lys d'or, bordure d'hermine, bas arrondi, glands ; testière, fleuron à gemme ; selle et tapis rouges |
| `guerrier` | 180 | 0 | `5_v_brown` (bai) | `bai_fonce` | rouge sang, grande croix pattée ; poitrail, épaules et croupe d'acier riveté, flançois ; crinet de lames ; chanfrein d'acier, pointe ; jupe courte en pointes |
| `druide` | 187 | 0 | `1_v_white` (blanc) | `blanc` | vert mousse semé de feuilles de chêne, arbre d'or ; poitrail d'écorce ; testière, bois de cerf ; bas en feuilles, bordure de lierre, glands |
| `arcanique` | 187 | 12 | `3_v_black` (noir) | `noir` | violet semé d'étincelles, roue lumineuse ; testière, cristal, yeux lumineux ; runes lumineuses sur la croupe ; bas en pointes |
| `ingenieur` | 176 | 0 | `4_v_chestnut` (alezan) | `alezan` | brun, tapis bleu canard, engrenage ; tête de cuir, lunettes ; sangles et rivets ; bas carré, bordure de clous |
| `industrielle` | 182 | 7 | `2_v_gray` (gris) | `gris` | anthracite et orange, roue enflammée ; chanfrein et évent lumineux ; crinet de lames ; poitrail et épaules d'acier ; croupe et pans en lamelles, évents lumineux |
| `ruines` | 185 | 5 | `7_v_buckskin` (isabelle) | `isabelle` | ocre et turquoise, drap usé, spirale lumineuse ; testière, plumes ; bas déchiré |
| `corsaire` | 182 | 0 | `3_v_black` (noir) | `noir` | parti noir et rouge, rose des vents d'or ; testière, boussole ; bas en pointes, bordure de clous, glands |
| `archimage` | 197 | 18 | `3_v_black` (noir) | `noir` | violet profond semé d'étoiles et de lunes ; testière, cristal, sabots lumineux ; bas en vagues, glands |
| `chasseur_dragons` | 180 | 2 | `6_v_roan` (rouan) | `rouan` | rouge sombre, tête de dragon ; écailles (encolure, poitrail, épaules, croupe) ; chanfrein d'os, cornes, yeux incandescents ; bas en crocs |

Les ornements de thème sont des pièces ajoutées (`armures.py`, fonctions `frontal_*`, `yeux_glow`, `sabots_glow` ;
1.49.4 : `cimier`, `bride`, croupière dans `croupe`, médaillon et clochettes du poitrail dans `epaules`). Nombres de
cubes de la 1.49.4 (bride, cimier, croupière, médaillons et clochettes compris) ; détail de la quatrième passe au §9.
Textures peintes par le générateur (pixel-art maison, aucune image téléchargée, rien du cheval externe).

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

Résultats des bardes 1.48.0, seconde passe (10 armures × 2 chevaux, détail dans `chevaux_verification.txt` à côté des
planches ; entre parenthèses, la première livraison quand elle diffère) :

| Animations | Cheval externe | Cheval de secours |
|---|---|---|
| Repos (sans animation) | 0 traversée | 0 traversée |
| `StandIdle`, `Walk`, `Trot`, `Canter`, `Gallop` (50 cas) | **corps 0**, **armure 0** ; crins ≤ 1,1 px (la crinière sur le couvre-cou) | **corps 0**, **armure 0** ; crins 0,25 px (toupet) |
| `WalkingBackwards`, `Sniff` | corps 0, armure 0 ; crins ≤ 0,41 px | corps 0, armure 0 ; crins 0,25 px |
| `TailSwish` | corps 0, armure 0 (l'arrière de la croupe est ouvert : le tronçon de queue passe derrière le caparaçon) ; la queue effleure le bord arrière du caparaçon (1,16 px, partie souple) | corps 0, armure 0 ; crins 0,25 px |
| `HeadShake` | l'œil lumineux effleure l'encolure au bout du mouvement (arcanique : 0,13 px ; chasseur de dragons : 0,07 px) ; ailleurs 0 ; armure 0 | corps 0, armure 0 |
| `TurnLeftCycle`, `TurnRightCycle` | **corps 0**, **armure 0** (0,22 px) | corps 0, armure 0 |
| `HeadToss`, `SpeedUp`, `Pawning` | corps 0 ; armure ≤ 0,16 px (le biseau de la croupière sur le haut du caparaçon, `SpeedUp`) | **corps 0**, **armure 0** ; crins 0,25 px |
| `SlowDown` | animation entière : le dos se plie, la croupière (`Base`) entre dans le caparaçon (`Middle`) : ≤ 0,44 px contre le corps (0,58), ≤ 0,47 px entre pièces (0,82 ; le motif lumineux des bardes qui en ont un compris : 0,26 px) ; encolure et tête seules : 0 | **corps 0**, **armure 0** |
| `Rear` entier | animation entière : dos plié (le dos du caparaçon contre la croupe ≤ 1,33 px ; 1,40), armure 0 (0,15 px) ; encolure et tête seules : le bas du couvre-cou touche les joues (≤ 0,51 px ; 0,63) | **corps 0**, **armure 0** |
| `Rear` à 30 % (comme le moteur) | corps 0, armure 0 ; crins ≤ 0,9 px | **corps 0**, **armure 0** |
| `EatingHalfHeight` (1.46.0) | la sienne : corps 0, armure 0 ; crins ≤ 0,24 px | la nôtre : **corps 0**, **armure 0** ; crins 0,25 px |
| `EatingHalfHeight` à 80 % (comme le moteur) | corps 0, armure 0 ; crins ≤ 0,21 px | **corps 0**, **armure 0** ; crins 0,25 px |
| `Petted`, `Spook` (1.46.0) | absentes (gestes procéduraux) | **corps 0**, **armure 0** ; crins 0,25 px |

Réactions : `rendu.py --verif` les mesure aussi ; `Rear@0.3` est `Rear` à 30 % d'amplitude (rotations, translations et
écart d'échelle de chaque os multipliés par 0,3). Le moteur ne mélange à l'allure que l'encolure, la tête, les oreilles
et la queue (`HorseGait.MIX_NECK` : ces os prennent, au poids de la réaction, sa pose à la place de celle de
l'allure). Seconde passe : mesuré de même en local (script hors dépôt, même méthode) sur les 10 armures, cheval
externe : chaque allure requise × `HeadToss`, `SpeedUp`, `SlowDown` (poids 0,6 au petit galop et au galop), `Rear`
(0,3) et `HeadShake`, dans la fenêtre que le moteur en joue, deux calages de phase (quatre pour royale et chasseur de
dragons) : **corps 0**, **armure 0**. Deux corrections en sont venues : le bas du couvre-cou descendait au galop dans
le haut du poitrail quand la tête secoue (0,47 px ; crinet 0,54), d'où les parties intérieures du poitrail arrêtées à
y 27,4 ; le tronçon de queue, relevé par un `SpeedUp` au petit galop, entrait dans le dessus de la housse de croupe
(1,1 px), d'où ce dessus arrêté à x 14,0. Cheval de secours (royale, guerrier, chasseur de dragons) : 0 traversée.

Gestes du compagnon (1.46.0) : `rendu.py --verif` mesure `EatingHalfHeight`, `EatingHalfHeight@0.8` (à 80 %, comme le
moteur), `Petted` et `Spook` sur les 10 armures. Les 60 cas (20 par animation du repas, 10 pour chacune des deux
autres) donnent **corps 0** et **armure 0**. L'`EatingLoop` du cheval externe n'est pas mesurée : le moteur ne la joue
jamais. Planche `chevaux_secours_compagnon_royale.png` (avec `--nu`) : repas, repas à 80 %, caresse, peur, en armure
royale.

Contacts « crins » (parties souples) : la crinière du cheval externe passe sur le couvre-cou (jusqu'à 1,1 px au petit
galop, cachée par le tissu), son toupet sous le chanfrein (≤ 0,41 px) ; le toupet du cheval de secours touche le
chanfrein de 0,25 px ; la queue du cheval externe passe sur le bord arrière du caparaçon pendant `TailSwish`.

Pans de tissu (1.48.0, `--pans`) : chaque pan est posé à ses angles extrêmes (évasement 0 ou 32°, 17,6° pour ceux des
épaules ; traîne −14°, 0 ou +26°) sur toutes les animations. Cheval de secours : **0** partout (aussi en JUnit,
`HorseArmorClothTest`, 336 poses × 5 angles). Cheval externe : **corps 0**, **armure 0** (seconde passe : le pan de
l'épaule ne touche plus le poitrail, 0,13 px en première livraison) ; crins : en traîne de +26° pendant `TailSwish`, la
queue passe sur le dernier pan (1,37 px, partie souple ; 1,7).

**Troisième passe (1.49.2).** `rendu.py --verif --pans` sur les 10 bardes et les deux chevaux (détail dans
`chevaux_verification.txt`), complété par trois mesures locales (scripts hors dépôt, mêmes boîtes orientées) : les
poses que le moteur compose (allures × réactions à leur poids, regard ±14° de l'encolure, broutage du bivouac) pour les
pièces de deux os entre elles et contre les crins ; le volume que chaque os du corps balaie dans le repère de l'os
porteur (pas de 0,25 px) ; la parure contre les pièces des bardes.

| Animations | Cheval externe | Cheval de secours |
|---|---|---|
| Repos, allures (`StandIdle`, `Walk`, `Trot`, `Canter`, `Gallop`), `WalkingBackwards`, virages, `Sniff`, `HeadShake`, `HeadToss`, `SpeedUp`, `Pawning`, repas | **corps 0**, **armure 0** ; crins ≤ 1,26 px (la crinière sous le couvre-crinière au petit galop ; le toupet sous les pièces du front ≤ 0,57 px, cristal arcanique) | **corps 0**, **armure 0**, crins 0 |
| `Rear` à 30 % (comme le moteur) | corps 0, armure 0 ; crins ≤ 1,04 px | **corps 0**, **armure 0** |
| `TailSwish` | le tronçon de queue (`Bone11`, 10 px) traverse le panneau arrière jusqu'à 1,26 px, ses crins jusqu'à 1,36 px : **bardé, ce cheval ne joue plus `TailSwish`** (`HorseGait.tailSwish1492`, ci-dessous) | **corps 0**, armure 0 ; le gros crin de queue contre le bord de la fente (≤ 0,71 px) |
| `SlowDown` entier | le dos se plie : le dôme effleure le flanc (0,07 px) ; le moteur n'en joue que l'encolure, la tête et la queue | **corps 0**, **armure 0** |
| `Rear` entier | dos plié : panneau arrière contre la cuisse (≤ 0,42 px), troussequin contre le dessus du dôme (≤ 0,81 px) ; jamais joué ainsi | **corps 0**, **armure 0** |
| Pans aux angles extrêmes | corps 0, armure 0 ; crins : la queue sur le dernier pan pendant `TailSwish` (≤ 1,41 px) | **0** partout |

Poses composées par le moteur (1176 poses du cheval externe, 1428 du cheval de secours, pans à leurs angles extrêmes) :
**armure 0** sur les 10 bardes. Volume balayé : **corps 0** sur les 10 bardes, hors la queue du cheval externe (crins
et tronçon, voir `TailSwish`). JUnit (`HorseArmorClothTest`) : aucune pièce n'entre dans le cheval de secours,
21 animations × 16 instants, pans à 5 angles extrêmes.

Corrections venues de ces mesures : le poitrail recule sur la poitrine (x −15,3) et n'est plein que sur les côtés (le
couvre-crinière balaie le devant de la poitrine quand la tête baisse) ; la bande d'épaule ôtée (le flanc la cachait et
l'épaule la poussait dedans dans les virages) ; le bas des colonnes arrière ramené sous les pans ; la fente évasée en
haut (tronçon du cheval de secours) ; les bossettes rentrées à |z| 7,35 (elles touchaient le caparaçon en virage,
0,14 px) ; bois de cerf, cornes et yeux sortis de la tête ; grelots de la parure rentrés (|z| ≤ 8,05 : ils touchaient
les pans en virage, 0,27 px).

**Quatrième passe (1.49.4).** Mêmes mesures sur les 10 bardes et les deux chevaux, les pans inclinés en cloche et
posés comme le moteur les pose (inclinaison écrite + flottement, §1.10) :

| Mesure | Cheval externe | Cheval de secours |
|---|---|---|
| `rendu.py --verif --pans` (21 animations × 24 instants, pans à 5 angles extrêmes) | **corps 0**, **armure 0** sur tout ce que le moteur joue ; restent les trois cas de la 1.49.2, identiques : `TailSwish` (plus joué bardé), `SlowDown` et `Rear` entiers (jamais joués ainsi) ; crins : le cimier contre le toupet (≤ 0,09 px par animation) | **corps 0**, **armure 0** partout ; crins : le gros crin de queue contre la fente pendant `TailSwish` (0,71 px, comme avant) |
| Pièces nouvelles (bride, muserolle, cimier, médaillons, clochettes, croupière) contre le corps, poses composées du moteur | **0** (1176 poses) | **0** (1428 poses) |
| Les mêmes contre les pièces des autres os (pans à leurs angles extrêmes compris) | **0** | **0** |
| Les mêmes contre les crins | le toupet dans la douille et le plan de profil du cimier au petit galop (≤ 0,46 px, partie souple) | **0** |
| JUnit `HorseArmorClothTest` (21 animations entières × 16 instants, pans à 5 angles extrêmes) | — | **0** |

Le cimier a été réglé sur ces mesures : penché de 25°, ou avec un plan de face de 2 px, il touchait les oreilles
quand la tête se cabre (`Rear`) ou se jette en arrière (`HeadToss`), jusqu'à 0,39 px ; avancé sur le chanfrein, il
entrait plus dans le toupet du cheval externe. Retenus : a 1,05, 12° de pente, plan de face de 1,2 px.

Le tronçon de queue du cheval externe part presque en travers dans `TailSwish` : aucun panneau arrière n'y échappe (il
balaie l'arrière de la croupe jusqu'en y 22 sur toute la largeur). C'est ce qui avait fait laisser l'arrière ouvert en
1.48.0. En 1.49.2, l'arrière est habillé et, quand ce cheval porte une barde, l'extra `TailSwish` du repos cède la
place à `Sniff` (`HorseGait.tailSwish1492(false)`, posé par `CaravanRenderer` chaque image). Hors `TailSwish`, le
tronçon reste dans la fente (|z| < 2). Le cheval de secours garde son geste.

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
sont devant le poitrail (x −16,9, y 23,0 ; le poitrail de tissu de la seconde passe est à x −15,5). Mesuré (scripts
hors dépôt, même méthode qu'au §6) : aucun plan de la parure n'entre dans une pièce des 10 bardes, au repos et sur les
allures, `HeadShake`, `Rear`, le repas et les virages, sur les deux chevaux ; contre le corps, la parure fait aussi
bien ou mieux qu'en 1.47.0 (fleurs ≤ 0,62 px au lieu de 2,49 dans les gestes du cheval externe hors caravane ; plumet
planté dans le crâne, exprès).

Seconde passe : grelots avancés devant le poitrail de tissu, troisième fleur remontée de 0,4 px (elle effleurait le
haut du poitrail de tissu au galop du cheval externe, 0,22 px). Contre le corps, c'est aussi bien ou mieux qu'à la
première livraison : fleurs ≤ 0,62 px au lieu de 0,82 ; grelots ≤ 0,25 px au lieu de 0,30 contre le garrot aux allures
du cheval de secours, ≤ 2,45 px au lieu de 2,93 sur le cheval externe, dans le coucher qu'une caravane ne joue pas.

1.49.2 (troisième passe des bardes) : les fleurs de gauche passent à |z| 5,85, hors du couvre-crinière profond (comme
celles de droite) ; un seul grelot par épaule (au lieu de deux), plus petit (1,6 px), devant le côté plein du poitrail
(x −16,2, y 21, |z| 7,8 : les antérieurs avancent sous y 25 à |z| < 6,4 et le couvre-crinière balaie le devant de la
poitrine quand la tête baisse). 12 plans au lieu de 16. Mesuré contre le corps et le balayage du couvre-crinière ; les
captures `caravanes_148_parure_*` le montrent en jeu.

## 8. Ce qui n'est pas testé

- 1.49.4 (quatrième passe) :
  - vue en jeu sur le cheval de secours seulement (captures `caravanes_1494_*`) ; sur le cheval externe, en rendu
    local et en mesure seulement ;
  - le flottement est lu côté client en jeu (3,27 à 3,28° au galop, sur les quatre variantes), mais pas vu : depuis
    le banc, la caravane cache le cheval. L'ouverture des pans devant les membres, le pas, les virages et les
    freinages ne sont vérifiés qu'en JUnit et par les bornes ;
  - la barde allégée au loin n'est vue qu'en mesure (JUnit, coût) : aucune capture ne la montre de près ;
  - depuis la vraie vue de pilotage, la caravane royale cache presque tout le cheval (captures
    `caravanes_1494_pilote*`) : le dessus soigné de la barde n'est vu en jeu qu'à pied ;
  - la patine de la barde n'est vue qu'à l'arrêt, avec des niveaux posés par le test (boue, poussière, puis neige),
    pas sur une vraie route ni sous une vraie chute de neige ;
  - le coût est mesuré en local, hors jeu (pose du cheval, pans et faces dans un puits vide) ; la couche de patine
    de la barde n'y est pas comptée ;
  - le cimier touche le toupet du cheval externe au petit galop (partie souple, ≤ 0,46 px, comme les pièces du front
    en 1.49.2 : ≤ 0,57 px) ;
  - textures restées en 256 × 256 : le 512 × 512 n'a pas été essayé.

- 1.49.2 (troisième passe) : vue en jeu sur le cheval de secours seulement (captures `caravanes_1492_*` et
  `caravanes_148_*`) ; sur le cheval externe, en rendu local et en mesure seulement. Le geste `TailSwish` coupé quand ce
  cheval est bardé n'est vérifié qu'en JUnit (`HorseGait`), pas vu en jeu. Restent, sur des parties souples : la
  crinière du cheval externe sous le couvre-crinière (≤ 1,26 px au petit galop, cachée par le tissu) et le gros crin de
  queue du cheval de secours contre le bord de la fente pendant `TailSwish` (≤ 0,71 px). Joués en entier (le moteur ne
  le fait jamais), `Rear` et `SlowDown` plient le dos du cheval externe : le panneau arrière touche la cuisse
  (≤ 0,42 px), le troussequin le dessus du dôme (≤ 0,81 px). L'écart entre le tapis de selle et le dôme (x 3,2 à 5,8)
  laisse voir le haut du flanc du caparaçon : `Base` bouge trop par rapport à `Middle` pour le fermer.

- 1.48.0 : les bardes n'ont été vues en jeu que sur le cheval de secours (le cheval externe n'est pas dans la CI) ; sur
  le cheval externe, seulement en rendu local et en mesure. Les pans flottants n'ont été vus en jeu qu'au trot et au
  galop en ligne droite (une capture) ; virages et freinages ne sont mesurés que par les bornes des angles.

- Aucun rendu en jeu de notre côté : seuls les rendus locaux (`tools/preview.py`) et la mesure géométrique ont été
  faits. L'équipe B a validé le contrat sur la version précédente (trois vecteurs de test à 0,001 px près sur les deux
  chevaux, `glow*` en pleine lumière) ; cette version (nouvelles pièces, nouveaux vecteurs) reste à revoir dans son
  moteur et en jeu.
- Les yeux lumineux sont posés à l'emplacement estimé de l'œil des robes externes (à ±0,3 px près).
- Les animations du cheval de secours n'ont été vues qu'en planches fixes, pas en mouvement ni avec les fondus.
- Réactions (`HeadToss`, `SpeedUp`, `SlowDown`, `Rear`, `Pawning`) : la superposition par le moteur n'a pas été vue en
  mouvement ; elle est mesurée en local comme le moteur la fait (§6, seconde passe : os de l'encolure, de la tête, des
  oreilles et de la queue, poids, fenêtres jouées), sans `Pawning` (au repos seulement, l'antérieur gauche en plus).
  Joués en entier sur le cheval externe, `SlowDown` et `Rear` plient le dos et font entrer la housse de croupe dans le
  caparaçon (≤ 1,33 px) : le moteur ne les joue jamais ainsi.
- Les contacts restants hors allures requises (biseau de la housse contre le caparaçon en `SpeedUp` et `SlowDown`
  entiers, œil lumineux contre l'encolure au bout de `HeadShake`, crinière sous le couvre-cou, queue sur le caparaçon
  pendant `TailSwish`) ne sont pas corrigés : ils restent sous 1,4 px et concernent des pièces cachées ou des parties
  souples.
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

Les 10 armures sont des caparaçons de tournoi de thème (§3). Première livraison : des bardes de plaques (chanfrein de
briques, crinet, poitrail à écus, flançois, croupière, caparaçon et 16 pans), jugées lourdes et bruyantes ; seconde
passe : un caparaçon de tissu qui suit la silhouette, 19 pans fins par flanc, un grand motif par flanc, un
couvre-crinière, un chanfrein fin, une selle basse, 2 ou 3 couleurs par thème et un métal. `armures.py` (pièces,
régions de l'atlas, thèmes), `bardes.py` (peintres : grand motif cerné et ombré, galons, ourlets découpés ou à
franges, plis, plaques à reflets peints, spirale et rose des vents), `motifs.py` (fleur de lys, croix pattée…). Le
contrat (§1) ne change pas. Rien du cheval externe : ni texture ni géométrie ; les bardes se posent sur ses os à
l'exécution.

Mesures (avant = première livraison, après = seconde passe ; quads = faces dessinées, textures non vides) :

| id | éléments avant | après | quads avant | après | pans | `glow*` | texture avant | après |
|---|---|---|---|---|---|---|---|---|
| `royale` | 106 | 107 | 504 | 473 | 38 | 0 | 256 × 256 (73 Ko) | 256 × 256 (15 Ko) |
| `guerrier` | 109 | 109 | 522 | 470 | 38 | 0 | 256 × 256 (84 Ko) | 256 × 256 (14 Ko) |
| `druide` | 117 | 109 | 570 | 490 | 38 | 0 | 512 × 256 (91 Ko) | 256 × 256 (19 Ko) |
| `arcanique` | 118 | 112 | 536 | 488 | 38 | 5 | 512 × 256 (75 Ko) | 256 × 256 (17 Ko) |
| `ingenieur` | 136 | 108 | 684 | 484 | 38 | 0 | 512 × 256 (74 Ko) | 256 × 256 (15 Ko) |
| `industrielle` | 141 | 109 | 689 | 475 | 38 | 3 | 256 × 256 (75 Ko) | 256 × 256 (14 Ko) |
| `ruines` | 116 | 112 | 544 | 498 | 38 | 2 | 512 × 256 (87 Ko) | 256 × 256 (18 Ko) |
| `corsaire` | 129 | 108 | 634 | 479 | 38 | 0 | 512 × 256 (83 Ko) | 256 × 256 (12 Ko) |
| `archimage` | 120 | 122 | 578 | 558 | 38 | 15 | 512 × 256 (76 Ko) | 256 × 256 (16 Ko) |
| `chasseur_dragons` | 146 | 113 | 734 | 484 | 38 | 2 | 512 × 256 (96 Ko) | 256 × 256 (21 Ko) |
| **total** | 1238 | 1109 | 5995 | 4899 | 380 | | 4,25 Mio | 2,5 Mio (RVBA) |

Moins de quads à dessiner (−18 %) et moins de mémoire de texture (toutes en 256 × 256), plus de pans (38 au lieu
de 16 : chacun est un os de plus à poser, 2 angles par image).

**Troisième passe (1.49.2).** La seconde passe a été refusée à son tour : un caparaçon plat sur les flancs, l'avant et
l'arrière du cheval nus. La troisième habille tout le cheval (§2, §3) : poitrail et épaules, dôme de croupe et panneau
arrière fendu pour la queue, couvre-crinière profond, testière ou chanfrein à garde-joues, selle de guerre, une forme par
thème. Nouveaux peintres dans `bardes.py` et `armures.py` (semis, champs partis, hermine, bordures brodées, écailles,
lamelles, usure, panneau arrière, bricole), nouveaux motifs dans `motifs.py`. Contrat (§1) inchangé, vecteurs du §1.9
renouvelés.

Mesures (avant = 1.49.1, après = 1.49.2 ; PNG après `tools/pngopt.py`) :

| id | éléments avant | après | quads avant | après | pans | `glow*` | PNG avant | après |
|---|---|---|---|---|---|---|---|---|
| `royale` | 107 | 163 | 473 | 788 | 40 | 0 | 13 Ko | 32 Ko |
| `guerrier` | 109 | 170 | 470 | 810 | 40 | 0 | 12 Ko | 25 Ko |
| `druide` | 109 | 169 | 490 | 828 | 40 | 0 | 15 Ko | 30 Ko |
| `arcanique` | 112 | 165 | 488 | 778 | 40 | 7 | 14 Ko | 30 Ko |
| `ingenieur` | 108 | 160 | 484 | 773 | 40 | 0 | 13 Ko | 24 Ko |
| `industrielle` | 109 | 170 | 475 | 803 | 40 | 5 | 12 Ko | 30 Ko |
| `ruines` | 112 | 163 | 498 | 773 | 40 | 2 | 15 Ko | 38 Ko |
| `corsaire` | 108 | 163 | 479 | 787 | 40 | 0 | 10 Ko | 22 Ko |
| `archimage` | 122 | 175 | 558 | 864 | 40 | 13 | 14 Ko | 29 Ko |
| `chasseur_dragons` | 113 | 164 | 484 | 792 | 40 | 2 | 17 Ko | 26 Ko |
| **total** | 1109 | 1662 | 4899 | 7996 | 400 | | 135 Ko | 286 Ko |

Toutes les textures restent en 256 × 256 (même mémoire une fois chargées). Coût mesuré en local (JVM, cheval de
secours au galop, pans posés, toutes les parties dessinées dans un puits vide ; meilleur de 5 × 6000 images) :
489 → 799 quads par cheval et par image en moyenne (+63 %), 23,3 → 31,5 µs par cheval et par image, pose du cheval
comprise (+35 %). Le code qui dessine les armures n'a pas changé : rien de plus n'est alloué par image ; au-delà de la distance des
détails, les pans pendent comme avant.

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

- JUnit : `HorseArmorClothTest` (les 10 bardes : 40 pans conformes à la convention, 20 par flanc depuis la 1.49.2 ; bardé, le
  cheval externe ne joue plus `TailSwish` à l'arrêt mais garde ses autres extras ; un pan s'évase vers
  l'extérieur et traîne dans son plan ; balancement nul au repos, croissant avec l'allure, borné ; aucune pièce
  n'entre dans le cheval de secours, pans aux angles extrêmes compris, 21 animations × 16 instants),
  `HorseArmorStyleTest` (mots tapés, texte sauvegardé et armure portée par chaque caravane, noms dans les deux
  langues), `CaravanModelTest` (vecteurs du §1.9).
- En jeu (`CaravanArmorGameTest`, scénario `caravanes`) : les 10 bardes lues avec leurs 40 pans ; `/caravane armure`
  (liste, mot inconnu refusé, `guerrier` sauvegardé et lu par le client sur la caravane royale, `aucune`, `auto`,
  réglage coupé) ; la caravane royale à pleine vitesse (évasement et traîne lus côté client, pans posés à chaque
  image) ; parure 1.47 + barde royale, puis + barde du chasseur de dragons ; les 10 caravanes en rang. Captures :
  `caravanes_148_choix_guerrier`, `caravanes_148_choix_aucune`, `caravanes_148_galop`, `caravanes_148_parure_royale`,
  `caravanes_148_parure_armure`, `caravanes_148_<id>_face`, `_profil`, `_arriere` (10 × 3), `caravanes_148_rang`.
  1.49.2 : la barde royale attelée à l'arrêt (`caravanes_1492_arret`, `caravanes_1492_arret_arriere`), la croupe au
  galop de trois quarts arrière (`caravanes_1492_galop_arriere`), le cheval dételé au bivouac au bout de sa longe
  (`caravanes_1492_bivouac`, `caravanes_1492_bivouac_2` ; seulement journalisé, le bivouac a son propre test).

### Quatrième passe (1.49.4)

Les bardes gardent la coupe de la 1.49.2. La passe porte sur le tombé du drap, le dessus vu depuis le banc et le
harnais. Générateur `armures.py` (blocs « 1.49.4 ») ; peintres nouveaux dans `bardes.py` : `galon2`, `galon2_v`,
`creases`, `rot_left`.

**Drap en cloche** (contrat au §1.10) :
- chaque pan de côté est écrit incliné vers l'extérieur autour de son point d'attache (`pan_tilt`) : 11° sous le
  ventre, jusqu'à 17° devant (genou) et 16° derrière (jarret) ;
- son bas suit `pan_bottom` : le bas du thème sous le ventre, plus bas devant et derrière (`chute`, en px) ;
- le caparaçon, au-dessus, reste près du corps ; la sangle et le bas de la jupe de selle sont recalés.

| Thème | bas sous le ventre (y) | chute devant | chute derrière |
|---|---|---|---|
| `royale` | 13,6 | 1,7 | 1,4 |
| `guerrier` | 16,2 | 1,4 | 1,0 |
| `druide` | 14,2 | 2,0 | 1,5 |
| `arcanique` | 13,4 | 2,0 | 1,6 |
| `ingenieur` | 14,8 | 1,6 | 1,2 |
| `industrielle` | 15,2 | 1,4 | 1,0 |
| `ruines` | 13,2 | 1,8 | 1,4 |
| `corsaire` | 14,0 | 2,0 | 1,5 |
| `archimage` | 13,4 | 2,0 | 1,6 |
| `chasseur_dragons` | 14,2 | 1,8 | 1,4 |

**Mouvement** (`ArmorCloth`, client, rien d'alloué par image) :
- jambes : `HorseRig.legSwing1494(pose, jambe)` lit de combien chaque membre avance, en degrés : la rotation de l'os
  du haut du membre (`FrontLeft`… `BackRight`) sur l'axe qui porte son sabot vers l'avant. L'axe (X ou Z) et le sens
  sont trouvés au chargement, sur chacun des deux chevaux. Les pans devant x −5 suivent l'antérieur de leur côté,
  ceux derrière x 6 le postérieur, à plein devant x −13 et derrière x 13 (`legWeight`) ;
- le battement des foulées est en retard de 8 % d'un cycle sur le corps (`BEAT_LAG`) ;
- au galop, le drap flotte : jusqu'à 3,5° (`MAX_FLUTTER`), 0,85 oscillation par seconde, onde le long du flanc,
  amorti par le ressort du `Swing` ;
- toutes les sommes restent dans les bornes vérifiées (§1.10).

**Dessus et tête** :
- croupière : courroie le long de l'épine du dôme (x 5,75 à 14,05, y 32,95, os `Base`), médaillon, boucle ; gemme
  lumineuse pour les thèmes magiques. Elle reste sur le dôme : dans l'écart entre la selle et le dôme, `Base` et
  `Middle` bougent trop l'un par rapport à l'autre (x 3,46–7,30, y 32,17–34,23 balayés) ;
- branches de croupière et motif de hanche peints sur le dessus du dôme (`croupe_dessus`, aussi sur les croupes
  d'acier) : lys (royale), étoile (archimage) ;
- cimier (`cimier`) : deux plans croisés sur une douille dorée au milieu de la testière (a 1,05 du repère de la face,
  0,7 avec les lunettes). Penché de 12° en arrière. Plan de profil de la largeur de la forme, plan de face de 1,2 px
  au plus (`W_CIMIER_FACE`) : plus large, il touchait les oreilles quand la tête se cabre (`Rear`) ou se jette en
  arrière (`HeadToss`). Il est relevé le long de la normale de la face jusqu'à ce qu'aucun coin ne descende à moins de
  0,4 px du chanfrein (`B_CIMIER`). Formes peintes en 16 × 32 sur fond transparent ; le cristal et l'étoile sont
  `glow*` ;
- caravane industrielle : une cheminée (fût, col, feu lumineux) au lieu d'un cimier ;
- bride (`bride`) : montants sur les joues, muserolle (côtés et dessus) sur les testières, montant de nez sur les
  chanfreins (|z| 3,86–3,96), en cuir de la couleur du thème ;
- garrot : il reste nu, sans pièce. L'encolure monte jusqu'en y 34,75 au-dessus du garrot (corps en y 32,5–33) ;
  une pièce posée là serait traversée.

**Poitrail** (poitrails de drap ; pas sur les poitrails d'acier, qui ont leurs rivets) : médaillon (`medaillon_pt`,
lumineux pour les thèmes magiques), attache et clochette de chaque côté.

**Rênes** : `ArmorTrim.reinColor(id, défaut)`, la couleur de cuir de la bride du thème (`bride` dans `armures.py`),
lue par `CaravanRenderer` ; cheval sans barde : la couleur d'avant.

**Peinture** :
- plis : creux sombres et arêtes claires (`creases`), plus marqués vers le bas ;
- galon brodé en deux tons à chevrons (`galon2_v`) à la coupe et sur la crête ;
- franges peintes au bas des pans (royale, ingénieur, corsaire ; `FRANGE_L` 0,7 px) ;
- textures des pièces nouvelles : médaillons, clochettes, cimiers. Toujours en 256 × 256.

**Lumière la nuit** : pièces `glow*` (pleine lumière, la couche émissive des armures depuis la 1.48.0) :
- arcanique : 12 (dont cimier cristal, médaillons, gemme de croupière) ;
- archimage : 18 (dont cimier étoile, médaillons, gemme) ;
- ruines : 5 (dont médaillons et gemme) ;
- caravane industrielle : 7 (dont feu de la cheminée et gemme).

**Patine** (`CaravanPatinaView.ArmorPass`, `PatinaEmitter.armor`) : après la barde, une couche de boue et de
poussière, puis une de neige, dans la distance des détails. Le cheval est reposé, les pans tournés comme la barde
de cette image. Les hauteurs sont lues dans le repère de la barde :
- boue et poussière pleines sous y 12,5 px, montant jusqu'à 14 + 6 × boue et 15 + 8 × poussière ;
- neige sur les faces tournées vers le haut au-dessus de y 27,5, pleine dès 30,5 (croupe, selle, cimier) ;
- les pièces lumineuses n'en prennent pas ;
- mêmes niveaux que la caravane (sa météo), aucune donnée suivie nouvelle ; compteur `CaravanPatinaView.armors`.

**Niveau de détail** (`ArmorTrim.lod`, `CaravanModels.Armor.lod`, `at(details)`) : au-delà de la distance des
détails, la barde est dessinée sans les petites pièces. Sont retirées :
- par nom (`ArmorTrim.LOD_DROP`) : bride, muserolle, mors, bride des lunettes, clochettes, médaillons, boucle,
  médaillon et gemme de croupière, glands, boucles de sangle, étriers, pied et gemme du fleuron, douille du cimier,
  garde-oreilles, ailes d'arçon et de troussequin, pommeau, bossettes ;
- par taille : toute pièce dont la plus grande dimension est sous 0,5 px.

Les pans y sont figés tels qu'écrits (pas d'os de pan). Le cimier reste. La parure 1.47 ne pose plus sa plume
quand la barde a un cimier (`CaravanModels.Armor.crest`).

Mesures (avant = 1.49.2, après = 1.49.4 ; PNG après `tools/pngopt.py`) :

| id | éléments avant | après | quads avant | après | quads au loin | `glow*` | PNG avant | après |
|---|---|---|---|---|---|---|---|---|
| `royale` | 163 | 182 | 788 | 886 | 693 | 0 | 32 Ko | 37 Ko |
| `guerrier` | 170 | 180 | 810 | 857 | 699 | 0 | 25 Ko | 29 Ko |
| `druide` | 169 | 187 | 828 | 920 | 745 | 0 | 30 Ko | 35 Ko |
| `arcanique` | 165 | 187 | 778 | 883 | 715 | 12 | 30 Ko | 34 Ko |
| `ingenieur` | 160 | 176 | 773 | 854 | 704 | 0 | 24 Ko | 29 Ko |
| `industrielle` | 170 | 182 | 803 | 864 | 701 | 7 | 30 Ko | 32 Ko |
| `ruines` | 163 | 185 | 773 | 878 | 709 | 5 | 38 Ko | 42 Ko |
| `corsaire` | 163 | 182 | 787 | 885 | 704 | 0 | 22 Ko | 27 Ko |
| `archimage` | 175 | 197 | 864 | 969 | 781 | 18 | 29 Ko | 34 Ko |
| `chasseur_dragons` | 164 | 180 | 792 | 873 | 729 | 2 | 26 Ko | 29 Ko |
| **total** | 1662 | 1838 | 7996 | 8869 | 7180 | | 286 Ko | 328 Ko |

Coût par cheval et par image, mesuré en local (JVM, cheval de secours au galop, pans posés, toutes les parties
dessinées dans un puits vide ; meilleur de 5 × 6000 images ; avant et après dans la même séance) :
- 1.49.2 : 799 quads, 38,2 µs ;
- 1.49.4 dans la distance des détails : 886 quads, 41,9 µs (+10 %) ;
- 1.49.4 au loin : 718 quads, 28,9 µs.

Pose du cheval comprise. La pose 1.49.4 du drap (jambes, flottement), mesurée seule sur les mêmes bardes, ne coûte
rien de visible : l'écart d'une série à l'autre est de ±1 µs. Cette machine est plus lente que celle de la 1.49.2
(31,5 µs publiés pour les bardes 1.49.2) : à cette échelle, environ 35 µs. Rien de nouveau n'est alloué par image :
tableaux des jambes et des angles réutilisés, passes de patine gardées par caravane. Seuls les petits tableaux de
`HorseRig.armorTransform` sont alloués, comme dans la passe de la barde depuis la 1.48.0. La couche de patine de la
barde n'est pas dans la mesure : avec boue ou neige, elle redessine les faces concernées de la barde.

Tests :
- JUnit `HorseArmor1494Test` :
  - les rênes prennent le cuir de la barde ;
  - les pans tombent en cloche, plus bas et plus inclinés près des membres ;
  - les pans près d'un membre s'ouvrent quand il avance, dans leurs bornes ;
  - le drap flotte au galop, pas au repos ;
  - le cheval externe dit de combien chaque membre avance (repos, galop) ;
  - chaque barde a un cimier et un niveau de détail allégé (40 pans gardés en entier, aucun os de pan au loin,
    moins de 92 % des quads).
- JUnit `HorseArmorClothTest` suit l'inclinaison des pans : rotation (rx, 0, 0) vers l'extérieur, au plus 20°, rien
  au-dessus du pivot.
- En jeu (`CaravanArmorGameTest`, bloc 1.49.4) : voir docs/CARAVANES.md « Armures, quatrième passe (1.49.4) ».
