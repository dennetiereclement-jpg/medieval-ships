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
9. **Vecteurs de test** (armure royale ; coins au repos après la chaîne de repos de l'os, repère brut). Ils changent
   avec la refonte de l'armure : `frontal` n'existe plus et `caparacon_g` a d'autres cotes ; `crinet_g1` est inchangé.

   | Élément (os) | from → to | rotation / origin | coins au repos (min → max) |
   |---|---|---|---|
   | `chanfrein_front` (`Skull`) | (−25,139 ; 41,399 ; −3,2) → (−20,939 ; 42,799 ; 3,2) | (0, 0, 28,5) / (−23,039 ; 42,099 ; 0) | (−28,835 ; 36,740 ; −3,2) → (−24,825 ; 40,646 ; 3,2) |
   | `crinet_g1` (`MainNeck1`) | (−23,335 ; 33,078 ; −3,7) → (−20,436 ; 36,328 ; −3,35) | 0 | (−19,107 ; 32,982 ; −3,7) → (−14,971 ; 37,247 ; −3,35) |
   | `collier_oblique_g` (`FrontLeft`) | (−12,46 ; 28,15 ; −10,5) → (−3,64 ; 31,75 ; −9,8) | (0, 0, −127,278) / (−8,05 ; 29,95 ; −10,15) | (−12,153 ; 25,351 ; −10,5) → (−3,947 ; 34,549 ; −9,8) |
   | `caparacon_g` (`Middle`) | (−2 ; 16,4 ; −9) → (15,9 ; 31,33 ; −8,65) | 0 | identiques (os non tourné au repos) |

   La plaque `chanfrein_front` doit couvrir le front, juste devant les oreilles ; `crinet_g1` tombe sur le côté gauche
   de l'encolure ; `collier_oblique_g` descend du garrot à la pointe de l'épaule gauche (élément tourné sur un os non
   tourné) ; `caparacon_g` couvre le flanc gauche de la sangle à la croupe.

## 2. Os porteurs

| Os (nom exact) | Pièces |
|---|---|
| `Skull` | plaque de front et chanfrein (couleur du thème, bordure d'or) ou coiffe, coussin, masque de pierre ou d'os ; bandeau, montants, muserolle, mors, rosettes d'or à gemme sur les joues ; crête, lunettes, yeux lumineux, cornes, plumes, cristal du front |
| `MainNeck1` | crinet (trois plaques imbriquées de chaque côté), runes lumineuses, ornements et cristaux de crinière |
| `BaseFront` | arc du collier au garrot (deux coussins latéraux, pont central, boucle) |
| `FrontLeft`, `FrontRight` | une moitié du collier par épaule : bande oblique matelassée du garrot à la pointe de l'épaule, bande du poitrail, plaque de poitrail, grand médaillon octogonal à gemme, attelle d'or et sa boule, grosse bossette hexagonale (ou rouage), jupe festonnée ; pistons, chaîne, lierre, plaques d'os |
| `Middle` | caparaçon des flancs (partie avant sur les épaules, partie arrière jusqu'à la croupe), lambrequins, dessus, médaillon de flanc ; sellette à clefs (anneaux), sangle et boucle, traits et crochets, avaloire ; runes et symboles lumineux |
| `Base` | housse de croupe (côtés, dessus, lambrequins), croupière et médaillon ; tuyaux, manomètre, évents, runes, mousse, feuilles, cristaux, crête d'os |
| `FrontLeftShin`, `FrontRightShin`, `Bone6`, `Bone13` | jambières (canons avant et arrière) |
| `HoofFrontLeft`, `HoofFrontRight`, `HoofBackLeft`, `HooftBackRight` | cerclage lumineux des sabots (archimage) — `HooftBackRight` est bien orthographié ainsi dans le cheval externe |

Autorisés par le squelette mais inutilisés : `Mane`, `Bone11` (`squelette.PORTEURS`). Le collier est réparti sur trois
os : l'arc au garrot suit `BaseFront`, chaque moitié suit son épaule ; le milieu du poitrail reste libre parce que la
gorge y descend quand la tête s'abaisse et que les épaules pivotent fortement au galop.

**Superposition sans traversée.** Chaque couche est posée hors de l'espace que le corps balaie, pendant les allures,
dans le repère de l'os qui la porte, et deux couches portées par deux os différents sont écartées d'au moins leur
mouvement relatif : caparaçon sur `Middle` à |z| 8,95–9,25 sur les épaules et 8,65–9,0 en arrière (les cuisses
balaient jusqu'à 8,6) ; housse de croupe sur `Base` à 9,36–9,71 par-dessus, avec 2,7 px de recouvrement en hauteur
pour que rien ne s'ouvre ; moitiés du collier sur les épaules à 9,8–10,5, par-dessus l'avant du caparaçon ; sangle et
traits par-dessus le caparaçon, sur le même os. Le dessus du caparaçon (`Middle`, de x −3 à 3) passe sous la housse
(`Base`, à partir de x 2).

## 3. Les 10 armures

Toutes partagent la même silhouette, faite d'après les chevaux de référence :

- **Caparaçon** d'une pièce des épaules à la croupe, continu sur le dos, qui descend jusqu'au-dessus des genoux et des
  jarrets ; large galon d'or tressé en bas, lambrequins festonnés bordés d'or (ronds, pointus, en feuille ou carrés
  selon le thème), tissu saturé à plis, motif brodé répété, grand médaillon brodé sur le flanc, housse de croupe
  par-dessus ;
- **collier de trait** : bande matelassée et capitonnée autour de la base de l'encolure (arc au garrot, bandes sur les
  épaules, plaques de poitrail), attelles d'or à boule, grosse bossette hexagonale à gemme à la pointe de l'épaule,
  grand médaillon octogonal à gemme de chaque côté du poitrail, jupe festonnée ;
- **tête** : plaque de front et chanfrein bordés d'or (ou coiffe, coussin, masque selon le thème), bandeau, rosettes
  d'or à gemme sur les joues, crête ;
- **harnais** : sellette à deux clefs (anneaux), sangle à boucle, traits du collier le long des flancs, avaloire autour
  des fesses, croupière à médaillon.

| id | cubes | dont `glow*` | robe externe | robe de secours | Particularités du thème |
|---|---|---|---|---|---|
| `royale` | 111 | 0 | `5_v_brown` (bai) | `bai` | bleu roi et or, fleurs de lys, lion au médaillon, coiffe à crête d'or, gemmes rubis, crinet noir bordé d'or |
| `guerrier` | 106 | 0 | `5_v_brown` (bai) | `bai_fonce` | rouge et or, épées croisées, frontal matelassé à bossette |
| `druide` | 117 | 0 | `1_v_white` (blanc) | `blanc` | vert et or, feuilles, arbre, frontal de lierre fleuri, lierre au collier, feuilles et fleurs sur la croupe |
| `arcanique` | 122 | 16 | `3_v_black` (noir) | `noir` | violet et or, plaque violette à runes lumineuses, yeux violets, runes d'encolure et de caparaçon, cristaux, symbole lumineux |
| `ingenieur` | 139 | 0 | `4_v_chestnut` (alezan) | `alezan` | violet, cuir et laiton, grosses lunettes de laiton à verres, rouages aux épaules, tuyaux de cuivre et manomètre, jambières de laiton |
| `industrielle` | 144 | 2 | `2_v_gray` (gris) | `gris` | plaques mécaniques noires et or, rouages dorés, pistons, évents orange lumineux, jambières |
| `ruines` | 119 | 7 | `7_v_buckskin` (isabelle) | `isabelle` | tribal turquoise, masque de pierre à rune lumineuse, plumes, perles, mousse, cristaux et runes turquoise |
| `corsaire` | 154 | 0 | `3_v_black` (noir) | `noir` | bandes noires et rouges, crâne, chaîne d'or, collier rouge, jambières rouges et noires |
| `archimage` | 129 | 16 | `3_v_black` (noir) | `noir` | violet enchanté et or, grimoire, étoile lumineuse, cristal du front, sabots lumineux |
| `chasseur_dragons` | 159 | 2 | `6_v_roan` (rouan) | `rouan` | écailles rouges, masque et cornes d'os, plaques et crête d'os, jambières d'os, yeux incandescents |

Les accessoires de thème sont des pièces ajoutées (`armures.py`, fonctions `extra_<id>`). Textures peintes en
pixel-art (`chevlib.py`) : plis du tissu en trois tons, galons d'or tressés à reflets et liseré sombre, motifs brodés
cernés, cuir piqué, plaques à rivets, gemmes facettées, `glow*` saturés.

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

Résultats (10 armures × 2 chevaux, détail dans `chevaux_verification.txt` à côté des planches) :

| Animations | Cheval externe | Cheval de secours |
|---|---|---|
| Repos (sans animation) | 0 traversée | 0 traversée |
| `StandIdle`, `Walk`, `Trot`, `Canter`, `Gallop` (50 cas) | **corps 0**, **armure 0** ; crins ≤ 1,4 px (toupet) | **corps 0**, **armure 0** ; crins 0,25 px (toupet) |
| `WalkingBackwards`, `Sniff` | corps 0, armure 0 ; crins ≤ 1,3 px (toupet) | corps 0, armure 0 ; crins 0,25 px |
| `TailSwish` | corps 0, armure 0 ; la queue effleure le bord arrière du caparaçon (0,9 px) | corps 0, armure 0 ; crins 0,25 px |
| `HeadShake` | l'œil lumineux effleure l'encolure au bout du mouvement (arcanique, chasseur de dragons : 0,13 px) ; ailleurs 0 ; armure 0 | corps 0, armure 0 |
| `TurnLeftCycle`, `TurnRightCycle` | corps 0 ; armure : le dessus de la housse de croupe (`Base`) touche le haut du caparaçon droit (`Middle`) au milieu du virage (0,39 px) | corps 0, armure 0 |
| `HeadToss`, `SpeedUp`, `Pawning` | corps 0, armure 0 ; crins ≤ 1,3 px (toupet) | **corps 0**, **armure 0** ; crins 0,25 px |
| `SlowDown` | animation entière : le dos se plie, la housse de croupe (`Base`) entre dans le caparaçon (`Middle`) : ≤ 0,94 px contre le corps, ≤ 1,06 px entre pièces ; encolure et tête seules : 0 | **corps 0**, **armure 0** |
| `Rear` entier | animation entière : dos plié (caparaçon contre la croupe ≤ 1,40 px, entre pièces ≤ 0,82 px) ; encolure et tête seules : le crinet touche les joues (0,65 px, 5 armures) | **corps 0**, **armure 0** |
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

Contacts « crins » (parties souples) : le toupet du cheval externe est sous la plaque de front (jusqu'à 1,4 px au trot,
caché par la plaque), celui du cheval de secours de 0,25 px ; la queue du cheval externe passe sur le bord arrière du
caparaçon pendant `TailSwish`.

## 7. Générateurs et commandes

Tout est reproductible depuis `tools/caravanes_chevaux/` (Python 3, numpy, Pillow) :

```sh
python3 tools/caravanes_chevaux/armures.py [id ...]      # armures + textures (+ copies blockbench/)
python3 tools/caravanes_chevaux/cheval_secours.py        # cheval de secours, 8 robes, 19 animations
python3 tools/caravanes_chevaux/rendu.py --out <dossier> --secours --verif --planches --nu \
        [--externe <dossier assets/autonomous_colored_horses>] [--references <dossier ref_<n>_*.png>]
```

- `chevlib.py` (atlas, peintres de textures, écriture .bbmodel), `motifs.py` (symboles 16 × 16), `squelette.py`,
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

## 8. Ce qui n'est pas testé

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
