# Décorations nécromantiques (1.36.0)

Vingt décorations sombres — cristaux, ossements, nature corrompue et ruines — chacune en **quatre variantes** :
**80 objets** `medievalships:necro_<nom>_<variante>`, tous dans l'onglet créatif **Décorations nécromantiques**.
Comme les [décorations de rue](DECORATIONS.md) et les [tentes](TENTES.md), **chaque décoration est UN seul bloc** :
on pose le bloc d'ancrage, la décoration entière (jusqu'à 7 blocs de large) est dessinée à partir de lui, tournée vers
le joueur qui la pose. Elles sont **légèrement animées** (cristaux qui lévitent, lueurs qui pulsent) et ont des
**effets discrets** (particules aux couleurs de la variante, sons d'ambiance très espacés), tout côté client.

**Aucune génération naturelle** : elles n'existent que là où un joueur ou un administrateur les pose.

## Les quatre variantes

| suffixe | variante | couleurs | particules |
|---|---|---|---|
| `_necrotique` | nécrotique | violet lumineux, runes, énergie | violettes et noires, portail inversé, larmes d'obsidienne |
| `_sang` | sang | rouge sang, racines noires et rouges, coulures | rouges, gouttes de sang, spores pourpres |
| `_impie` | impie | vert toxique, corruption verdâtre, poison | vertes, fumée verte, spores, gouttes de poison |
| `_spectral` | spectral | bleu turquoise, énergie spirituelle | turquoise, flammes et fragments d'âme, spores bleues |

Les quatre variantes d'une décoration ont **la même géométrie** (un seul modèle, chargé une seule fois) et chacune
son atlas de texture (celui de son groupe de modélisation dans ses couleurs). Un modèle peut contenir des os propres
à une variante (`only_<variante>_<nom>`, par exemple `only_impie_mousse`) : ils ne sont dessinés que pour cette
variante.

## Les vingt décorations et les 80 identifiants

| n° | Décoration | Groupe | Emprise (l × h × p, blocs) | Lumière | Les quatre objets (`medievalships:` + …) |
|---|---|---|---|---|---|
| 1 | Cristal géant (*Giant Crystal*) | A | 2,8 × 3,5 × 1,9 | 8 | `necro_cristal_geant_necrotique`<br>`necro_cristal_geant_sang`<br>`necro_cristal_geant_impie`<br>`necro_cristal_geant_spectral` |
| 2 | Amas de cristaux (*Crystal Cluster*) | A | 2,5 × 2,0 × 1,7 | 6 | `necro_amas_cristaux_necrotique`<br>`necro_amas_cristaux_sang`<br>`necro_amas_cristaux_impie`<br>`necro_amas_cristaux_spectral` |
| 3 | Cristaux flottants (*Floating Crystals*) | A | 2,4 × 3,6 × 1,9 | 6 | `necro_cristaux_flottants_necrotique`<br>`necro_cristaux_flottants_sang`<br>`necro_cristaux_flottants_impie`<br>`necro_cristaux_flottants_spectral` |
| 4 | Obélisque (*Obelisk*) | A | 2,0 × 4,5 × 2,0 | 5 | `necro_obelisque_necrotique`<br>`necro_obelisque_sang`<br>`necro_obelisque_impie`<br>`necro_obelisque_spectral` |
| 5 | Fissure lumineuse (*Glowing Rift*) | A | 4,2 × 0,6 × 4,0 | 6 | `necro_fissure_necrotique`<br>`necro_fissure_sang`<br>`necro_fissure_impie`<br>`necro_fissure_spectral` |
| 6 | Racines tordues (*Twisted Roots*) | C | 3,0 × 2,9 × 2,4 | 6 | `necro_racines_necrotique`<br>`necro_racines_sang`<br>`necro_racines_impie`<br>`necro_racines_spectral` |
| 7 | Crâne géant (*Giant Skull*) | B | 5,5 × 3,5 × 4,7 | 9 | `necro_crane_geant_necrotique`<br>`necro_crane_geant_sang`<br>`necro_crane_geant_impie`<br>`necro_crane_geant_spectral` |
| 8 | Crâne de dragon (*Dragon Skull*) | B | 7,2 × 3,5 × 3,7 | 8 | `necro_crane_dragon_necrotique`<br>`necro_crane_dragon_sang`<br>`necro_crane_dragon_impie`<br>`necro_crane_dragon_spectral` |
| 9 | Cage thoracique (*Ribcage*) | B | 6,8 × 4,6 × 4,6 | 8 | `necro_cage_thoracique_necrotique`<br>`necro_cage_thoracique_sang`<br>`necro_cage_thoracique_impie`<br>`necro_cage_thoracique_spectral` |
| 10 | Main squelettique (*Skeletal Hand*) | B | 5,1 × 3,2 × 3,2 | 7 | `necro_main_squelettique_necrotique`<br>`necro_main_squelettique_sang`<br>`necro_main_squelettique_impie`<br>`necro_main_squelettique_spectral` |
| 11 | Monticule d'ossements (*Bone Pile*) | B | 5,2 × 2,7 × 3,3 | 6 | `necro_monticule_ossements_necrotique`<br>`necro_monticule_ossements_sang`<br>`necro_monticule_ossements_impie`<br>`necro_monticule_ossements_spectral` |
| 12 | Colonne vertébrale (*Giant Spine*) | B | 6,8 × 3,2 × 2,3 | 5 | `necro_colonne_vertebrale_necrotique`<br>`necro_colonne_vertebrale_sang`<br>`necro_colonne_vertebrale_impie`<br>`necro_colonne_vertebrale_spectral` |
| 13 | Arbre mort (*Dead Tree*) | C | 5,3 × 3,8 × 3,0 | 7 | `necro_arbre_mort_necrotique`<br>`necro_arbre_mort_sang`<br>`necro_arbre_mort_impie`<br>`necro_arbre_mort_spectral` |
| 14 | Champignons lumineux (*Glowing Mushrooms*) | A | 2,7 × 2,8 × 2,4 | 6 | `necro_champignons_necrotique`<br>`necro_champignons_sang`<br>`necro_champignons_impie`<br>`necro_champignons_spectral` |
| 15 | Plante griffue (*Clawed Plant*) | A | 2,5 × 3,1 × 1,5 | 5 | `necro_plante_necrotique`<br>`necro_plante_sang`<br>`necro_plante_impie`<br>`necro_plante_spectral` |
| 16 | Œufs de corruption (*Corruption Eggs*) | A | 2,5 × 1,8 × 2,4 | 6 | `necro_oeufs_necrotique`<br>`necro_oeufs_sang`<br>`necro_oeufs_impie`<br>`necro_oeufs_spectral` |
| 17 | Statue encapuchonnée (*Hooded Statue*) | C | 1,7 × 2,8 × 1,5 | 3 | `necro_statue_necrotique`<br>`necro_statue_sang`<br>`necro_statue_impie`<br>`necro_statue_spectral` |
| 18 | Sarcophage ouvert (*Open Sarcophagus*) | C | 2,9 × 1,5 × 1,7 | 12 | `necro_sarcophage_necrotique`<br>`necro_sarcophage_sang`<br>`necro_sarcophage_impie`<br>`necro_sarcophage_spectral` |
| 19 | Puits maudit (*Cursed Well*) | C | 2,5 × 2,7 × 2,2 | 10 | `necro_puits_necrotique`<br>`necro_puits_sang`<br>`necro_puits_impie`<br>`necro_puits_spectral` |
| 20 | Arche en ruine (*Ruined Arch*) | C | 4,4 × 4,7 × 2,1 | 7 | `necro_arche_necrotique`<br>`necro_arche_sang`<br>`necro_arche_impie`<br>`necro_arche_spectral` |

Groupes de modélisation : **A** cristaux et magie, **B** ossements, **C** nature corrompue et ruines. Emprise :
celle du descripteur de la variante nécrotique (les quatre variantes ont la même).

Noms affichés : « Crâne géant (sang) », « Fissure lumineuse (impie) », « Arche en ruine (spectral) »… en français,
« Giant Skull (Blood) »… en anglais.

## Obtenir

- **Onglet créatif** « Décorations nécromantiques » : les 80 objets, dans l'ordre du tableau (chaque décoration dans
  ses quatre variantes : nécrotique, sang, impie, spectral).
- **Commande vanilla** : `/give @p medievalships:necro_crane_geant_sang` (`/give @p medievalships:necro_arche_spectral 4`…).
- **Commande du mod** (administrateurs) : `/necro give necro_crane_geant_sang [joueurs]`.

## Poser

- **À la main** : clic droit avec l'objet sur le sol. La décoration fait face au joueur (son avant vers lui). Il faut
  la place de toute son emprise (air, plantes, neige : recouvertes, jamais détruites) et un sol plein dessous ; sinon
  un message rouge dit ce qui gêne (« Pas assez de place pour la décoration (6 x 5 blocs, 4 de haut) : Pierre en … »)
  et rien n'est posé.
- **Par commande** (administrateurs) :

```
/necro place necro_obelisque_impie                       (à sa position, tournée selon son regard)
/necro place necro_cage_thoracique_sang ~ ~ ~6 north     (position et orientation : north, south, east, west)
/necro list                                              (les décorations nécromantiques chargées, les plus proches d'abord)
/necro types                                             (les 80 ids et leurs noms)
```

- **Collisions** : celles du descripteur (boîtes simplifiées : socle, crâne, arceaux, piliers…), tournées avec la
  décoration ; les particules, coulures et petits éléments ne bloquent pas. Côté client elles sont prédites comme pour
  les tentes (pas d'à-coups).
- **Lumière** : le bloc d'ancrage éclaire selon le champ `light` du descripteur (3 à 12), par le moteur de lumière
  vanilla ; les cubes lumineux du modèle (`glow*`) sont dessinés en pleine lumière.
- **Persistance** : c'est un bloc (type et orientation dans son état) : la décoration reste après un redémarrage,
  ses collisions reviennent avec son tronçon.

## Retirer, déplacer

- **Casser** le bloc d'ancrage (au pied, au centre de l'emprise) : en créatif il disparaît, en survie il rend l'objet
  (comme les décorations de rue).
- **Mode aventure** : impossible à casser (règle vanilla de l'aventure, rien à configurer).
- **Retrait administrateur** : `/tent remove x y z` ou `/tent remove nearest` (toutes les décorations, tentes,
  charrettes…), ou `/necro remove x y z` / `/necro remove nearest` (seulement les nécromantiques). Rien ne reste :
  ni bloc, ni collision, ni lumière, ni objet lâché.
- **Déplacer** (administrateurs) : `/necro deplacer <x y z de départ> <x y z d'arrivée> [north|south|east|west]`
  (alias `/necro move`). Sans orientation, elle garde la sienne. La nouvelle place est vérifiée comme une pose ; si
  elle n'est pas libre, la décoration **reste où elle était** et le message dit ce qui gêne. Autre moyen : la casser
  en créatif et la reposer avec son objet.

## Animation et effets (côté client)

- **Animation** (sans entité, comme la Forge divine) : les os `float_*` lévitent lentement (± 0,16 bloc en 4,5 s) en
  tournant lentement sur eux-mêmes (un tour en 30 s) — les cristaux flottants ; les os `spin_*` tournent lentement (un
  tour en 20 s) ; les cubes lumineux des os `pulse_*` pulsent lentement en luminosité (période 3,2 s, de 45 % à 100 %)
  — cristaux, runes, orbites, veines, œufs, cœur de la plante. Chaque décoration a sa propre phase (tirée de sa
  position) et chaque os la sienne : deux décorations voisines ne bougent jamais ensemble.
- **Particules** aux points `fx_*` des modèles, aux couleurs de la variante : `fx_rise` (particules qui montent :
  obélisque, puits, cristaux), `fx_smoke` (fumée ou énergie : fissure, sarcophage, crânes), `fx_drip` (gouttes qui
  tombent : arbre mort, racines), `fx_spore` (spores : champignons), `fx_soul` (fragments d'âme : orbites, œufs,
  plante). **Au plus 3 particules par seconde** par décoration (réglage « Toutes »), 40 % de cela en « Réduites »,
  aucune en « Minimales ».
- **Sons d'ambiance** très espacés (25 à 75 s par décoration) et discrets, dans le volume « Ambiance » : craquement
  d'os (ossements), bourdonnement grave (cristaux, obélisque, fissure, sarcophage, puits), pulsation (œufs, plante,
  champignons), murmures (racines, arbre, statue, arche), carillon spectral pour la variante spectrale. Sons vanilla.
- **Seulement près du joueur** : effets à moins de 24 blocs, animation à moins de 32 blocs (au-delà la décoration
  est dessinée immobile, d'un seul bloc de données), petits détails (`detail`) à moins de 24 blocs, rien au-delà de
  64 blocs ni hors du champ de vision. **Rien n'est calculé par tick côté serveur** (aucun ticker serveur, aucune
  donnée sauvegardée en plus du bloc).

## Configuration

Section `necro` de la partie `server` de `config/medievalships.json` (lue par **chaque client** dans son propre
fichier au démarrage du jeu, comme `tentRenderDistance` ; en solo, `/ship reload` la recharge) :

```json
"necro": {
  "renderDistance": 64.0,
  "detailDistance": 24.0,
  "animationDistance": 32.0,
  "effectsDistance": 24.0,
  "particles": true,
  "sounds": true
}
```

| réglage | effet | bornes |
|---|---|---|
| `renderDistance` | distance de dessin (blocs) | 8 – 512 |
| `detailDistance` | petits détails (os `detail`) | 0 – 256 |
| `animationDistance` | lévitation, rotation, pulsation ; au-delà, immobile | 0 – 256 (0 : jamais animées) |
| `effectsDistance` | particules et sons | 0 – 64 |
| `particles` | particules des décorations nécromantiques (suit aussi le réglage de particules du jeu) | |
| `sounds` | sons d'ambiance des décorations nécromantiques | |

Un fichier sans cette section reçoit les valeurs par défaut (et la section est ajoutée au prochain enregistrement).

## Contrat des fichiers (pour modifier ou ajouter un modèle)

- **Descripteur** (un par objet) : `assets/medievalships/necro/necro_<nom>_<variante>.json`, au format des
  décorations : `model`, `texture`, `decor` (null), `extent` (emprise, repère des tentes : origine au centre du bloc
  d'ancrage, y = 0 dessus du sol, +z vers le joueur), `colliders`, `light`, `variant`, `group`.
- **Modèle** (un par décoration, partagé par les quatre variantes) : `models/entity/necro_<nom>.bbmodel`, généré par
  `tools/necro/generate_necro_*.py` (bibliothèques `necrolib_a/b/c.py`). Atlas : `textures/entity/necro_<a|b|c>_<variante>.png`.
  Icônes : `textures/item/necro_<nom>_<variante>.png`.
- **Os reconnus par le rendu** : `float_<n>`, `spin_<n>`, `pulse_<n>` (animés autour de leur pivot), cubes `glow*`
  (pleine lumière ; ceux des os `pulse_*` pulsent), `detail*` (masqués au loin), os vides
  `fx_<rise|smoke|drip|spore|soul>_<n>` (points d'émission : leur pivot), `only_<variante>_<nom>` (dessinés pour cette
  variante seulement ; les points `fx_*` qu'ils contiennent n'émettent que pour elle). Les cubes à rotation libre
  (cristaux, runes, y compris dans les os `float_*`) et les facettes `cut_*` / `glow_cut_*` (une seule face texturée,
  texels transparents autour du triangle) passent par le chargeur commun : une face sans face opposée est dessinée des
  deux côtés (jamais supprimée comme face arrière), en couche découpée (`entityCutoutNoCull`).
- **Fichiers d'enregistrement** (états de bloc, définitions et modèles d'objet, noms fr_fr / en_us) :
  `python3 tools/necro/write_necro_registry.py` (idempotent).
- **Liste fixe** : `fr.medievalships.core.NecroTypes` (20 noms × 4 variantes, dans l'ordre de la planche). Un
  descripteur absent ou illisible n'empêche jamais le démarrage : l'objet est enregistré quand même avec une enveloppe
  par défaut (la taille prévue, sans collision) et le serveur écrit un avertissement
  (« Necromantic decoration without a valid descriptor… »).

## Performances

- Un modèle par décoration, **lu une seule fois** pour ses quatre variantes (`TentModels` met les modèles en cache
  par chemin : 20 fichiers pour 80 objets) ; sa partie statique est **cuite une fois** et partagée (les os d'une autre
  variante sont simplement sautés).
- Par image et par décoration visible : un envoi pour la partie statique, plus un par os animé (1 à 4 selon le
  modèle) seulement à moins de 32 blocs ; culling de la vue sur l'emprise (agrandie de la hauteur de lévitation).
- Effets : un test de distance par tick et par décoration chargée côté client, rien d'autre au-delà de 24 blocs.
- Aucun ticker serveur, aucune entité, aucune donnée de bloc en plus.

## Tests

- **JUnit** (`src/test/java/fr/medievalships/core/NecroTest.java`) : 80 ids dans l'ordre fixe, famille `necro`, hors
  de la liste des anciens accessoires ; chaque descripteur présent est lu tel quel (modèle, atlas, emprise, collisions
  dans l'emprise, lumière, variante et groupe), un descripteur absent donne l'enveloppe par défaut et figure parmi
  les manquants ; les quatre variantes partagent un modèle (20 modèles pour 80 objets) et ont quatre atlas ; noms et
  accords français, fichiers d'enregistrement et noms dans les deux langues ; couleurs des particules de chaque
  variante ; os `only_<variante>_*` (un modèle cuit une fois, dessiné pour chaque variante sans les os des autres) ;
  animation lente et petite, déphasée ; au plus 3 particules par seconde ; réglages bornés ; modèles présents
  conformes au contrat des os.
- **En jeu** (`src/gametest/java/fr/medievalships/test/NecroGameTest.java`, branché dans `ShipClientGameTest`, solo
  et serveur dédié, `-PgametestOnly=necro` pour le jouer seul) : onglet avec 80 objets ; 80 modèles chargés, partagés
  par variante ; pose à l'objet des 20 décorations (variante tournante) face au joueur avec bloc, entité de bloc,
  collisions (serveur et client) et lumière ; refus faute de place ; orientation (joueur regardant l'est : décoration
  tournée vers l'ouest) ; collisions des grandes (crâne géant, cage thoracique, arche) ; aventure : impossible à
  casser ; particules comptées près des décorations ; retrait par `/tent remove` et `/necro remove` sans reste ;
  `/necro place` ; `/necro deplacer` et son refus ; persistance après redémarrage (solo) ; captures (les vingt en
  variantes tournantes, les vingt nécrotiques de jour et de nuit, les quatre variantes du crâne géant de jour et de
  nuit, après redémarrage).

## Limites (honnêtes)

- **Survie** : comme les décorations de rue, une décoration se casse en survie (elle rend son objet) et une explosion
  peut la détruire ; seule l'aventure l'empêche. Le mod n'ajoute pas de protection de zone.
- `/necro deplacer` ne garde que le bloc et l'orientation (les décorations nécromantiques n'ont pas d'autres données).
- Les réglages sont **par client** (chacun lit son fichier) : un serveur ne peut pas imposer les distances ni couper
  les effets de ses joueurs.
- Les particules et les sons sont des effets vanilla : leur aspect exact dépend du jeu (et des packs de ressources).
- Pas de recette : les objets s'obtiennent en créatif ou par commande.
- Le rendu des décorations n'a pas été regardé à l'œil par l'auteur de cette page : voir les captures du test en jeu
  (`docs/TESTS.md`) pour l'état vérifié.

## Résistance (1.36.1)

Les décorations nécromantiques résistent aux explosions (creepers, TNT, charges de vent, boules de feu, Wither) et ne sont pas poussées par les pistons ; ni le Wither ni le dragon ne les détruisent (tags `minecraft:wither_immune` et `minecraft:dragon_immune`). Elles se cassent toujours à la main en survie et en créatif (le mode aventure ne casse aucun bloc), et se retirent par `/necro remove` ou `/tent remove`.
