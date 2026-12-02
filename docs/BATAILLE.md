# Décorations « Champ de bataille » (1.39.0)

Trente objets sur le thème d'un **champ de bataille après le combat** : charrettes détruites et renversée, camps abandonnés,
tentes de campagne déchirées, camp de soins, palissade et tour de guet effondrées, ruines, stock de ravitaillement, feu de
camp militaire, poste de commandement, obstacle anti-cavalerie, râtelier d'armes, bannière, tombes, épave en feu, engin de
siège… **20 décorations** et **10 éléments modulaires** (roue cassée, pieux, poutre carbonisée, gravats, toile déchirée,
bouclier, épée plantée, casque, caisses détruites) pour composer ses propres scènes. Douze d'entre eux existent en **six
couleurs de tissu** : **90 objets** au total (12 × 6 + 18), tous dans l'onglet créatif **« Décorations — Champ de
bataille »** (`medievalships:bataille`).

Comme les [décorations de jungle](JUNGLE.md) et les [décorations nécromantiques](NECRO.md), **chaque décoration est UN seul
bloc** : on pose le bloc d'ancrage, l'objet entier (jusqu'à 5,5 blocs de large) est dessiné à partir de lui, tourné vers le
joueur qui le pose. Même bloc, même entité de bloc et même rendu animé que les décorations de jungle : toiles et bannières
qui ondulent, lanternes qui se balancent, flammes animées, braises, fumée — tout côté client.

**Aucune génération naturelle** : elles n'existent que là où un joueur ou un administrateur les pose. Les flammes sont
**décoratives** : aucun feu réel, rien ne brûle, rien ne se propage.

## Les trente objets

« V » : l'objet existe dans les six couleurs (id suivi de `_<couleur>`), sinon un seul aspect (id sans suffixe).

| n° | Objet | Groupe | V | Taille prévue (l × h × p, blocs) | Id (`medievalships:` + …) |
|---|---|---|---|---|---|
| 1 | Charrette détruite (*Destroyed Cart*) | b | V | 4 × 3 × 2,5 | `bataille_charrette_detruite_<couleur>` |
| 2 | Charrette renversée (*Overturned Cart*) | b | | 4,5 × 2,2 × 3 | `bataille_charrette_renversee` |
| 3 | Camp abandonné (*Abandoned Camp*) | a | V | 4,5 × 3,5 × 3,5 | `bataille_camp_abandonne_<couleur>` |
| 4 | Tente de campagne déchirée (*Torn Field Tent*) | a | V | 5 × 3,2 × 4 | `bataille_tente_dechiree_<couleur>` |
| 5 | Camp de soins détruit (*Destroyed Medical Camp*) | a | V | 5 × 3,5 × 4 | `bataille_camp_soins_<couleur>` |
| 6 | Piquets brisés (*Broken Stakes*) | e | V | 5 × 2,8 × 1,2 | `bataille_piquets_brises_<couleur>` |
| 7 | Tour de guet effondrée (*Collapsed Watchtower*) | e | | 3,5 × 5,5 × 3,5 | `bataille_tour_guet` |
| 8 | Ruine de bâtiment (*Building Ruin*) — on passe sous l'arche | c | | 5,5 × 4,5 × 2,5 | `bataille_ruine_batiment` |
| 9 | Entrée en ruine (*Ruined Gateway*) — on passe dessous | c | V | 5,5 × 4,5 × 2,5 | `bataille_entree_ruine_<couleur>` |
| 10 | Mur effondré (*Collapsed Wall*) | c | | 5 × 4 × 2,5 | `bataille_mur_effondre` |
| 11 | Stock de ravitaillement (*Supply Cache*) | c | V | 4,5 × 3,5 × 2,5 | `bataille_stock_ravitaillement_<couleur>` |
| 12 | Feu de camp militaire (*Military Campfire*) | d | | 4 × 3 × 2,5 | `bataille_feu_camp` |
| 13 | Poste de commandement (*Command Post*) | a | V | 5,5 × 3,8 × 4 | `bataille_poste_commandement_<couleur>` |
| 14 | Obstacle anti-cavalerie (*Anti-Cavalry Barricade*) | e | | 5 × 2,5 × 2 | `bataille_obstacle_anticavalerie` |
| 15 | Râtelier d'armes abandonné (*Abandoned Weapon Rack*) | c | V | 4 × 3,5 × 1,8 | `bataille_ratelier_armes_<couleur>` |
| 16 | Bannière de bataille (*Battle Banner*) | a | V | 3 × 4 × 2 | `bataille_banniere_bataille_<couleur>` |
| 17 | Tombe de soldat (*Soldier's Grave*) | d | | 3 × 2,5 × 2,5 | `bataille_tombe_soldat` |
| 18 | Fosse commune (*Mass Grave*) | d | | 4,5 × 2,2 × 3 | `bataille_fosse_commune` |
| 19 | Épave en feu (*Burning Wreckage*) | d | | 4 × 2 × 3 | `bataille_epave_feu` |
| 20 | Engin de siège détruit (*Destroyed Siege Engine*) | b | | 5 × 3,5 × 3 | `bataille_engin_siege` |
| 21 | Roue de charrette cassée (*Broken Cart Wheel*) | b | | 1,3 × 1,3 × 0,4 | `bataille_roue_cassee` |
| 22 | Pieu en bois incliné (*Leaning Wooden Stake*) | e | | 0,6 × 2,6 × 1,2 | `bataille_pieu_incline` |
| 23 | Pieu brisé (*Broken Stake*) | e | | 0,6 × 1,4 × 0,6 | `bataille_pieu_brise` |
| 24 | Poutre carbonisée (*Charred Beam*) | d | | 2,5 × 0,8 × 1 | `bataille_poutre_carbonisee` |
| 25 | Tas de gravats (*Rubble Pile*) | c | | 2 × 0,9 × 1,6 | `bataille_tas_gravats` |
| 26 | Toile militaire déchirée (*Torn Military Canvas*) | a | V | 2,5 × 2,2 × 0,6 | `bataille_toile_dechiree_<couleur>` |
| 27 | Bouclier abandonné (*Abandoned Shield*) | d | V | 1 × 1,1 × 0,6 | `bataille_bouclier_<couleur>` |
| 28 | Épée plantée dans le sol (*Sword in the Ground*) | d | | 0,4 × 1,6 × 0,3 | `bataille_epee_plantee` |
| 29 | Casque abandonné (*Abandoned Helmet*) | d | | 0,6 × 0,5 × 0,6 | `bataille_casque` |
| 30 | Petit tas de caisses détruites (*Pile of Broken Crates*) | b | | 1,8 × 1,2 × 1,4 | `bataille_caisses_detruites` |

Groupes de modélisation (un atlas par groupe et par couleur, `textures/entity/bataille_<groupe>_<couleur>.png`) : **a**
tentes, toiles, bannière ; **b** charrettes, engin de siège, roue, caisses ; **c** pierre, ruines, stock, râtelier,
gravats ; **d** feux, tombes, armes, poutre ; **e** palissade, tour, obstacle, pieux. Les objets d'un seul aspect utilisent
l'atlas rouge de leur groupe. La taille réelle est l'emprise (`extent`) du descripteur ; celle du tableau n'est utilisée
que si le descripteur manque.

## Les six couleurs

| Suffixe | Nom affiché (FR) | Nom affiché (EN) | Teinte du tissu |
|---|---|---|---|
| `rouge` | rouge sombre | Dark Red | `#7a1c1c` |
| `bleu` | bleu sombre | Dark Blue | `#22345e` |
| `vert` | vert militaire | Military Green | `#4b5a2c` |
| `beige` | beige | Beige | `#b9a37b` |
| `noir` | noir | Black | `#232020` |
| `blanc` | blanc sale | Dirty White | `#d2c9b2` |

Seuls les **tissus** changent (toiles, bannières, rubans, bâche de charrette, peinture du bouclier, nappe de carte) ; le
bois, le fer, la pierre, les cordes et les flammes sont les mêmes. Les six couleurs d'un objet partagent **un seul modèle**
(chargé une fois) et chacune dessine son atlas.

Noms affichés : « Tente de campagne déchirée (rouge sombre) », « Torn Field Tent (Dark Red) » ; objet d'un seul aspect :
« Tour de guet effondrée », « Collapsed Watchtower ». La charrette renversée du champ de bataille
(`bataille_charrette_renversee`) et celle de la jungle (`jungle_charrette_renversee`) sont deux objets différents, comme
les trois camps abandonnés (jungle, nécromantique, champ de bataille).

## Obtenir

- **Onglet créatif** « Décorations — Champ de bataille » : les 20 décorations puis les 10 éléments, chaque objet V suivi
  de ses couleurs (rouge, bleu, vert, beige, noir, blanc). Icône de l'onglet : la bannière rouge.
- **Commande vanilla** : `/give @p medievalships:bataille_feu_camp`, `/give @p medievalships:bataille_tente_dechiree_bleu 4`…
- **Commande du mod** (administrateurs) : `/bataille give bataille_tente_dechiree_vert [joueurs]`.

## Poser

- **À la main** : clic droit avec l'objet sur le sol. Un **aperçu translucide** montre où il sera posé (vert s'il tient,
  rouge sinon, avec la raison dans la barre d'action). L'objet fait face au joueur (son avant vers lui, 4 orientations). Il
  faut la place de toute son emprise (air, plantes, neige : recouvertes, jamais détruites) et un sol plein dessous ; sinon
  un message rouge dit ce qui gêne et rien n'est posé. En survie l'objet est consommé.
- **Par commande** (administrateurs) :

```
/bataille place bataille_feu_camp                          (à sa position, tourné selon son regard)
/bataille place bataille_tente_dechiree_noir ~ ~ ~6 north  (position et orientation : north, south, east, west)
/bataille list                                             (les décorations de champ de bataille chargées, les plus proches d'abord)
/bataille types                                            (les 90 ids et leurs noms)
/bataille nearest                                          (la plus proche : nom, position, orientation, distance ; alias proche)
```

- **Modèle pas encore disponible** : si le descripteur d'un objet manque (son modèle n'est pas dans cette version du mod),
  l'objet existe quand même (onglet, `/give`, `/bataille give`) mais **refuse d'être posé**, à la main comme par commande,
  avec un message rouge : « Impossible de poser « Tour de guet effondrée » : son modèle n'est pas encore disponible dans
  cette version du mod (descripteur absent). » Jamais de plantage ; le serveur note au démarrage combien d'objets sont
  dans ce cas.
- **Lumière** : le bloc d'ancrage éclaire selon le champ `light` du descripteur (feu de camp et épave en feu 13, lanternes
  allumées 10 à 12), par le moteur de lumière vanilla.
- **Persistance** : c'est un bloc (type et orientation dans son état) : l'objet reste après un redémarrage, ses
  collisions reviennent avec son tronçon.
- **Résistance** : comme les décorations de jungle, elles résistent aux explosions et aux pistons, ni le Wither ni le
  dragon ne les détruisent (tags `minecraft:wither_immune` et `minecraft:dragon_immune`) ; elles se cassent à la main en
  survie (elles rendent leur objet) et en créatif ; **en aventure, impossible de les casser**.

## Collisions

Celles du descripteur (`colliders`, boîtes simplifiées), tournées avec l'objet : poteaux, roues, caisses, murs… Rien pour
la fumée, l'herbe, les tissus et les petits objets ; on entre sous les tentes ; sous l'arche de la ruine et sous l'entrée en
ruine, le passage reste libre (au moins 2,1 blocs de haut et 1 bloc de large). Côté client elles sont prédites comme pour
les tentes (pas d'à-coups).

## Retirer, déplacer

- **Casser** le bloc d'ancrage (au pied, au centre de l'emprise) : en créatif il disparaît, en survie il rend l'objet.
- **Retrait administrateur** : `/bataille remove x y z` ou `/bataille remove nearest` (seulement les décorations de champ
  de bataille), ou `/tent remove x y z` / `/tent remove nearest` (toutes les décorations, tentes, charrettes…). Rien ne
  reste : ni bloc, ni collision, ni lumière, ni objet lâché. `/tent list` les liste aussi.
- **Déplacer** : `/bataille deplacer <x y z de départ> <x y z d'arrivée> [north|south|east|west]` (alias
  `/bataille move`). Sans orientation, l'objet garde la sienne ; si la nouvelle place n'est pas libre, il **reste où il
  était** et le message dit ce qui gêne.

## Animation et effets (côté client)

- **Animation** (sans entité, mêmes os que la jungle) : `wave_*` / `wavez_*` (toiles, tentes, bannières qui ondulent),
  `sway_*` (lanternes suspendues, marmite au-dessus du feu), `flicker_*` et `flip_<nom>_f<k>` (flammes), `pulse_*`
  (braises), `bob_*`, os `detail*` masqués au loin, cubes `glow*` en pleine lumière. Chaque objet a sa propre phase.
  Contrat des os : [NECRO.md](NECRO.md#contrat-des-fichiers-pour-modifier-ou-ajouter-un-modèle).
- **Particules** aux points `fx_*` des modèles, couleurs naturelles. Points propres au champ de bataille :
  - `fx_ember` : braises et étincelles orange qui montent, de temps en temps une petite flamme ;
  - `fx_blacksmoke` : fumée noire épaisse (épave en feu) ;
  - `fx_steam` : vapeur légère (marmite au-dessus du feu de camp) ;
  - `fx_cartsmoke` : fumée légère d'une charrette brûlée (charrette détruite, charrette renversée, engin de siège),
    **seulement si le réglage `cartSmoke` est activé** (désactivé par défaut).
  Et les points déjà connus : `fx_flame` (petite flamme), `fx_smoke` (fumée légère de feu de camp), `fx_mist` (brume
  basse), `fx_leaf`, `fx_insect` (mouches), `fx_glint` (reflet sur le métal), `fx_drip`, `fx_bubble`, `fx_rise` / `fx_soul`
  / `fx_spore` (cendres). **Au plus 3 particules par seconde** par décoration (réglage « Toutes »), multipliées par
  `particleChance` ; 40 % en « Réduites », aucune en « Minimales ».
- **Son** : près des décorations qui ont des flammes ou des braises (feu de camp, épave en feu, camp abandonné, et tout
  modèle avec des points `fx_ember` / `fx_flame` ou des flammes `flicker_*`), le **crépitement du feu de camp vanilla**,
  rare et doux (toutes les 8 à 20 s, volume faible). Les autres objets sont silencieux.
- **Seulement près du joueur** : effets à moins de 24 blocs, animation à moins de 32 blocs (au-delà l'objet est dessiné
  immobile), petits détails à moins de 24 blocs, rien au-delà de 64 blocs ni hors du champ de vision. **Rien n'est
  calculé par tick côté serveur** (pas de ticker serveur, pas d'entité).

## Configuration

Section `bataille` de la partie `server` de `config/medievalships.json` (lue par **chaque client** dans son propre
fichier, comme la section `jungle` ; en solo, `/ship reload` la recharge) :

```json
"bataille": {
  "animation": true,
  "particleChance": 1.0,
  "cartSmoke": false,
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
| `particles` | particules des décorations de champ de bataille (suit aussi le réglage de particules du jeu) | |
| `sounds` | crépitement des feux | |
| `animation` | ondulations, balancements, flammes ; `false` : tout immobile | |
| `particleChance` | densité des particules : 1 par défaut, 0 aucune, jusqu'à 3 fois plus | 0 – 3 |
| `cartSmoke` | fumée légère des charrettes brûlées et de l'engin de siège (points `fx_cartsmoke`) | défaut `false` |
| `renderDistance` | distance de dessin (blocs) | 8 – 512 |
| `detailDistance` | petits détails (os `detail`) | 0 – 256 |
| `animationDistance` | au-delà, immobile | 0 – 256 |
| `effectsDistance` | particules et sons | 0 – 64 |

Les distances sont celles de la jungle (mêmes champs, mêmes bornes). Un fichier sans cette section reçoit les valeurs par
défaut.

## Contrat des fichiers

- **Descripteur** : `assets/medievalships/bataille/bataille_<clé>.json` (sans couleur) ou `bataille_<clé>_<couleur>.json`
  (les six), au format des décorations : `model`, `texture`, `decor` (null), `extent`, `colliders`, `light`, `group`,
  `variant` (la couleur, pour les objets V), `ladders` (facultatif). Repère : blocs, origine au centre du bloc d'ancrage,
  y = 0 dessus du sol, +z vers le joueur qui pose, +x à droite vue de face ; les boîtes tournent avec l'objet.
- **Modèle** : `models/entity/bataille_<clé>.bbmodel` (un seul pour les six couleurs), atlas
  `textures/entity/bataille_<groupe>_<couleur>.png`, icône `textures/item/<id>.png` ; générateurs `tools/bataille/`.
- **Fichiers d'enregistrement** (états de bloc sur le modèle invisible `block/bataille`, définitions et modèles d'objet,
  noms fr_fr / en_us, tags d'immunité) : `python3 tools/bataille/write_bataille_registry.py` (idempotent ; garde les autres
  entrées des fichiers de langue et des tags).
- **Liste fixe** : `fr.medievalships.core.BatailleTypes` (30 noms dans l'ordre de la planche, 6 couleurs ; famille
  `TentType.BATAILLE`). Un descripteur absent ou illisible n'empêche jamais le démarrage : l'objet est enregistré avec une
  enveloppe par défaut (la taille prévue, sans collision) et refusé à la pose.

## Tests

- **JUnit** (`BatailleTest`) : 30 noms, 12 en six couleurs, 90 ids dans l'ordre de l'onglet, famille `bataille`,
  enregistrés après les épaves ; noms des six couleurs en français et en anglais ; même liste que l'outil
  d'enregistrement ; noms, états de bloc, objets, modèles d'objet et tags d'immunité des 90 ; descripteurs lus quand
  présents (sinon enveloppe par défaut, liste des manquants et message de refus) ; section de configuration (`cartSmoke`
  désactivé par défaut, bornes) ; contrat des os des modèles présents (dont les nouveaux points `fx_*`).
- **En jeu** (`BatailleGameTest`, branché dans `ShipClientGameTest` dans le scénario complet, `-PgametestOnly=bataille`
  pour le jouer seul ; solo, après redémarrage et serveur dédié). Il couvre **les objets dont le descripteur est présent**
  et passe avec n'importe quel sous-ensemble (aucun compris) : onglet et ses 90 objets dans l'ordre ; objets sans
  descripteur refusés par `/bataille place` (message vérifié) et par leur objet (rien posé, objet gardé) ; modèles chargés
  côté client ; un objet posé par le clic droit d'un joueur en survie, un autre orienté vers l'ouest (collisions tournées),
  les autres par commande (bloc, orientation, entité de bloc, collisions qui répondent, lumière) ; connus du client ;
  aventure : impossible à casser ; particules et crépitement près d'un feu ; `cartSmoke` (rien par défaut, de la fumée
  quand il est activé) ; animation de près, immobile avec `animation` à `false` ; `/bataille list|types|nearest|deplacer|remove`
  et `/tent remove` (rien ne reste) ; jusqu'à quatre objets retrouvés après le redémarrage ; captures
  `bataille_1_planche_jour` et `bataille_2_planche_nuit` (les 30 modèles en planche de cinq rangées de six, vue d'ensemble
  dessinée jusqu'à 128 blocs le temps des captures), `bataille_3_feu_pres`, `bataille_4_planche_gauche_pres`,
  `bataille_5_planche_droite_pres`, `bataille_6_couleurs_a` et `_b` (les autres couleurs), `bataille_7_apres_redemarrage`.

## Limites (honnêtes)

- Les modèles, atlas, descripteurs et icônes viennent des branches de modélisation ; tant qu'un objet n'a pas son
  descripteur, il est refusé à la pose et son icône peut manquer (texture violette et noire).
- Les collisions, le passage sous les arches et la lumière viennent des descripteurs : le code les lit tels quels.
- Les réglages sont **par client** (chacun lit son fichier) : un serveur ne peut pas imposer les distances ni couper les
  effets de ses joueurs.
- Particules et sons sont des effets vanilla : leur aspect exact dépend du jeu et des packs de ressources.
- Pas de recette : les objets s'obtiennent en créatif ou par commande.
- **Testé en jeu** (scénario `bataille` seul, quatre variantes, solo, redémarrage, serveur dédié) : sans aucun modèle
  (onglet, refus des 90 objets, aucun plantage) et avec les 30 descripteurs (10 modèles) disponibles pendant
  l'intégration : pose, orientation, collisions, client, aventure, particules et crépitement près du camp abandonné,
  animation, commandes, redémarrage — tout réussi. Détails dans [TESTS.md](TESTS.md).
- **Non testé** : les modèles livrés après l'intégration (chaque nouveau modèle est couvert automatiquement par le test
  en jeu dès que son descripteur est là) ; en particulier la fumée noire (`fx_blacksmoke`), la vapeur (`fx_steam`) et la
  fumée des charrettes avec `cartSmoke` n'ont pas encore été vues en jeu (aucun modèle avec ces points au moment de
  l'intégration) ; l'aperçu de pose n'est pas vérifié par le test en jeu (seulement la pose) ; le rendu n'a été regardé
  que sur les captures du test en jeu.
