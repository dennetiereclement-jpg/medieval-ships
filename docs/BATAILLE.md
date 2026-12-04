# Décorations « Champ de bataille » (1.39.0, 1.40.0)

**Deux séries de trente objets**, 195 ids en tout, dans l'onglet créatif **« Décorations — Champ de bataille »**
(`medievalships:bataille`) : la série 1 (1.39.0, 90 objets, le champ de bataille après le combat) puis la **série 2
(1.40.0, 105 objets, le siège)** : trébuchets, baliste, tours de siège, bélier, grandes tentes, forge de campagne… dont
**des engins animés à la commande** (le trébuchet tire, la baliste se tend et tire, le bélier frappe, les tours roulent,
la passerelle s'abaisse) pour les scènes de quête et les blocs de commande. **1.41.0** : le trébuchet et la baliste sont
**utilisables par les joueurs** (tir, rechargement avec des munitions portées, visée) et pilotables par des événements de
bataille : voir [SIEGE.md](SIEGE.md). Voir [Série 2 : le siège](#série-2--le-siège-1400)
et [Animations déclenchées](#animations-déclenchées-1400).

Série 1 : trente objets sur le thème d'un **champ de bataille après le combat** : charrettes détruites et renversée, camps abandonnés,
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

## Série 1 : les trente objets (1.39.0)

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

## Série 2 : le siège (1.40.0)

Trente objets de plus (20 décorations, 10 éléments modulaires), dont quinze en six couleurs : **105 ids** (15 × 6 + 15).
La série 1 ne change pas (mêmes ids, même ordre, mêmes modèles). Les grandes pièces gardent leur **taille réelle** : un
trébuchet de 7 blocs de haut, des tours de 6,5 à 7 blocs. « Anim » : animations déclenchées par commande (voir plus bas).

| n° | Objet | Groupe | V | Anim | Taille prévue (l × h × p) | Id (`medievalships:` + …) |
|---|---|---|---|---|---|---|
| 1 | Trébuchet opérationnel (*Operational Trebuchet*) | f | V | `tir`, `retour` | 6 × 7 × 4 | `bataille_trebuchet_<couleur>` |
| 2 | Trébuchet endommagé (*Damaged Trebuchet*) | f | | | 6,5 × 4,5 × 4 | `bataille_trebuchet_endommage` |
| 3 | Trébuchet en construction (*Trebuchet Under Construction*) | f | | | 6 × 5 × 4 | `bataille_trebuchet_construction` |
| 4 | Baliste de siège (*Siege Ballista*) | g | | `tension`, `tir`, `rechargement` | 4 × 2,2 × 3,5 | `bataille_baliste` |
| 5 | Tour de siège roulante (*Rolling Siege Tower*) | h | V | `roues` | 4,5 × 6,5 × 4,5 | `bataille_tour_roulante_<couleur>` |
| 6 | Grande tour de siège mobile (*Great Mobile Siege Tower*) | h | V | `roues`, `passerelle_ouvre`, `passerelle_ferme` | 4,5 × 7 × 4,5 | `bataille_tour_mobile_<couleur>` |
| 7 | Bélier de siège (*Battering Ram*) | g | V | `frappe` | 5,5 × 3,5 × 3 | `bataille_belier_<couleur>` |
| 8 | Grand camp de siège (*Great Siege Camp*) | i | V | | 7 × 5 × 5 | `bataille_grand_camp_<couleur>` |
| 9 | Tente d'officier (*Officer's Tent*) | i | V | | 5 × 4,5 × 4,5 | `bataille_tente_officier_<couleur>` |
| 10 | Tente d'arsenal (*Armoury Tent*) | i | V | | 5,5 × 4 × 4 | `bataille_tente_arsenal_<couleur>` |
| 11 | Forge de campagne (*Field Forge*) | j | V | | 5 × 3,5 × 3,5 | `bataille_forge_campagne_<couleur>` |
| 12 | Atelier de réparation (*Siege Repair Workshop*) | j | V | | 5,5 × 3,5 × 3,5 | `bataille_atelier_reparation_<couleur>` |
| 13 | Stock de projectiles (*Ammunition Stockpile*) | k | V | | 5 × 2,8 × 3 | `bataille_stock_projectiles_<couleur>` |
| 14 | Obstacles de siège (*Siege Obstacles*) | k | | | 6 × 2 × 2 | `bataille_obstacles_siege` |
| 15 | Palissade de camp (*Camp Palisade*) | k | V | | 6 × 3,2 × 1,2 | `bataille_palissade_camp_<couleur>` |
| 16 | Échafaudage de ruine (*Ruin Scaffolding*) | l | | | 5,5 × 5 × 3 | `bataille_echafaudage_ruine` |
| 17 | Mur de siège brisé (*Broken Siege Wall*) | l | V | | 6 × 4 × 2,5 | `bataille_mur_siege_<couleur>` |
| 18 | Porte de forteresse détruite (*Destroyed Fortress Gate*) — on passe sous l'arche | l | V | | 6 × 4,8 × 2,5 | `bataille_porte_forteresse_<couleur>` |
| 19 | Drapeau de victoire (*Victory Flag*) | k | V | | 3,5 × 4,5 × 2 | `bataille_drapeau_victoire_<couleur>` |
| 20 | Campement avancé (*Forward Camp*) | j | V | | 5 × 3,5 × 3,5 | `bataille_campement_avance_<couleur>` |
| 21 | Roue d'engin de siège (*Siege Engine Wheel*) | g | | | 1,4 × 1,4 × 0,5 | `bataille_roue_engin` |
| 22 | Grand boulet en pierre (*Large Stone Ball*) | f | | | 0,9 × 0,9 × 0,9 | `bataille_grand_boulet` |
| 23 | Tas de boulets (*Pile of Stone Balls*) | k | | | 2 × 1,2 × 1,6 | `bataille_tas_boulets` |
| 24 | Grande flèche de baliste (*Large Ballista Bolt*) | g | | | 2,5 × 0,5 × 0,6 | `bataille_fleche_baliste` |
| 25 | Poutre renforcée (*Reinforced Beam*) | g | | | 3 × 0,6 × 0,8 | `bataille_poutre_renforcee` |
| 26 | Bobine de corde (*Rope Spool*) | f | | | 1 × 1 × 1 | `bataille_bobine_corde` |
| 27 | Contrepoids de trébuchet (*Trebuchet Counterweight*) | f | | | 1,3 × 1,4 × 1,3 | `bataille_contrepoids` |
| 28 | Échelle militaire (*Military Ladder*) | h | | | 1 × 3,2 × 1 | `bataille_echelle_militaire` |
| 29 | Panneau de palissade (*Palisade Panel*) | k | | | 2 × 2,6 × 0,6 | `bataille_panneau_palissade` |
| 30 | Pieu de défense (*Defensive Stake*) | k | | | 0,6 × 2 × 1 | `bataille_pieu_defense` |

Groupes de la série 2 : **f** trébuchets et leurs pièces ; **g** baliste, bélier et leurs pièces ; **h** tours de siège,
échelle ; **i** grandes tentes ; **j** forge, atelier, campement ; **k** stock, obstacles, palissade, drapeau et pièces ;
**l** échafaudage, mur, porte. Effets d'ambiance : forge (flammes, fumée, **étincelles `fx_spark`**, braises, lumière 13),
braseros du campement (flammes, braises, crépitement), lanternes, drapeaux et toiles qui ondulent.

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

- **Onglet créatif** « Décorations — Champ de bataille » : la série 1 puis la série 2, chacune ses 20 décorations puis ses
  10 éléments, chaque objet V suivi de ses couleurs (rouge, bleu, vert, beige, noir, blanc). Icône de l'onglet : la
  bannière rouge.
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
/bataille types                                            (les 195 ids et leurs noms)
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

## Animations déclenchées (1.40.0)

Les engins de siège ont des **animations jouées à la commande** (images clés du modèle `.bbmodel`, format Blockbench) :

| Engin | Animation | Mode | Durée | Ce qui se passe |
|---|---|---|---|---|
| Trébuchet | `tir` | une fois, pose finale gardée | ~3,5 s | le contrepoids tombe, le bras pivote, la fronde suit, le boulet vole en cloche vers l'avant (~14 blocs) puis disparaît ; bras levé à la fin |
| Trébuchet | `retour` | une fois, pose finale gardée | ~4 s | le bras redescend, le contrepoids remonte, un nouveau boulet réapparaît ; retour au repos |
| Baliste | `tension` | une fois, pose finale gardée | ~1,5 s | bras recourbés, corde tirée, treuil qui tourne |
| Baliste | `tir` | une fois, pose finale gardée | ~1 s | la corde claque, le carreau file vers l'avant (~16 blocs) puis disparaît |
| Baliste | `rechargement` | une fois, pose finale gardée | ~2,5 s | retour au repos, un nouveau carreau glisse en place |
| Bélier | `frappe` | une fois | ~2,2 s | la poutre recule, frappe vers l'avant et revient (rejouable en boucle avec `boucle`) |
| Tour roulante, grande tour | `roues` | en boucle | ~2 s | les quatre roues tournent |
| Grande tour | `passerelle_ouvre` / `passerelle_ferme` | une fois, pose finale gardée | ~2,5 s | la passerelle du sommet s'abaisse vers l'avant / se relève |

La liste exacte est celle du modèle : `/bataille anims <pos>` la donne.

### Commandes

Administrateurs, **blocs de commande** et scripts de quêtes (niveau de permission `adminPermissionLevel`, 2 par défaut,
celui des blocs de commande) :

```
/bataille anim <x y z> <nom>              lance l'animation (depuis le début, même si elle jouait déjà)
/bataille anim <x y z> <nom> boucle       la même en boucle (n'importe quelle animation)
/bataille anim <x y z> stop               arrête : retour au repos
/bataille anim nearest <nom> [boucle]     la décoration la plus proche qui a cette animation
/bataille anim nearest stop               la décoration animée la plus proche
/bataille anims <x y z>                   liste les animations du modèle (mode, durée, événements) et ce qu'il joue
/bataille anims nearest                   la même pour la décoration animée la plus proche
```

- `<x y z>` : le bloc d'ancrage de la décoration (là où on l'a posée) **ou n'importe quel bloc dans son emprise** ;
  coordonnées relatives acceptées (`~ ~ ~`).
- Réponses en français (vert) : « « Trébuchet opérationnel (rouge sombre) » en 100, -60, 20 : animation « tir » lancée
  (une fois, pose finale gardée, 3,5 s). » ; erreurs en rouge : « « Mur effondré » n'a aucune animation. »,
  « « Baliste de siège » n'a pas d'animation « feu » (animations : tension, tir, rechargement). », « Pas de décoration de
  champ de bataille en 1, 2, 3. ».
- Valeur de retour (pour `execute store` et les comparateurs) : 1 si l'animation est lancée ou arrêtée, 0 pour un `stop`
  sur une décoration déjà au repos (message vert « est déjà au repos »), le nombre d'animations pour `anims`.

### Exemples (quêtes, blocs de commande)

```
# un bloc de commande (impulsion) relié à un bouton : le trébuchet posé en 120 -60 40 tire
bataille anim 120 -60 40 tir

# puis, un second bouton : il se réarme
bataille anim 120 -60 40 retour

# la baliste la plus proche du bloc de commande tend, tire, se recharge (trois blocs en chaîne avec délai)
bataille anim nearest tension
bataille anim nearest tir
bataille anim nearest rechargement

# le bélier frappe la porte sans s'arrêter pendant l'assaut, puis s'arrête quand la quête avance
bataille anim 80 -60 12 frappe boucle
bataille anim 80 -60 12 stop

# la tour de siège avance (roues) et abaisse sa passerelle au sommet
bataille anim 60 -60 30 roues boucle
bataille anim 60 -60 30 passerelle_ouvre

# depuis un script / une fonction exécutée à la position d'un joueur
execute at @p run bataille anim nearest tir
```

### Ce que fait (et ne fait pas) une animation

- **Rien dans le monde** : aucun dégât, aucun bloc touché, aucune entité ; le boulet et le carreau ne sont que de la
  géométrie animée. Les collisions restent celles de la pose de repos.
- L'**entité de bloc** garde l'animation, l'instant de départ (temps de jeu) et la boucle ; elle est **sauvegardée** (une
  animation « pose finale gardée » le reste après un redémarrage) et **envoyée aux clients** (paquet de mise à jour) :
  tous les joueurs qui voient l'engin la voient au même moment ; un joueur qui arrive plus tard la voit où elle en est.
  Déplacer (`/bataille deplacer`) ou retirer l'engin oublie son animation.
- **Modes** : « une fois, pose finale gardée » (`hold`) garde la dernière pose jusqu'à une autre commande ou `stop` ;
  « une fois » (`once`) revient au repos à la fin ; « en boucle » (`loop`, ou toute animation lancée avec `boucle`)
  recommence sans fin. Aucun calcul serveur par tick : le serveur ne fait qu'écrire l'état ; ce sont les clients qui
  calculent la pose.
- **Rendu** : les os animés pivotent sur leur origine ; les os procéduraux (`wave_`, `sway_`… : drapeaux, chaînes) portés
  par un os animé suivent sa pose et continuent d'onduler. **Au-delà de la distance d'animation** (`animationDistance`,
  32 blocs) ou avec `siegeAnimations` désactivé, l'engin est dessiné **immobile sans calcul** : au repos, ou dans la pose
  finale d'une animation `hold` (le trébuchet reste bras levé après `tir`). Pendant une animation à projectile, la boîte de
  rendu est élargie (le boulet reste visible jusqu'à sa chute).
- **Sons et poussière** (côté client, déclarés dans le descripteur, champ `anims`) : grincement de bois (`creak`),
  déclenchement du mécanisme (`release` : distributeur, piston), corde de baliste (`twang` : arbalète), sifflement du
  projectile (`whoosh`), **impact** (`impact` : explosion douce sans dégât, choc de pierre et poussière du sol à l'endroit
  de la chute), poussière seule (`dust`), roulement de bois (`wheel`), chaîne (`chain`). Joués une fois (une fois par
  cycle en boucle), pour un joueur à moins de `animationDistance` ; sons avec `siegeSounds`, poussière avec `particles`
  (et le réglage de particules du jeu : réduite en « Réduites », aucune en « Minimales »).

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
    **seulement si le réglage `cartSmoke` est activé** (désactivé par défaut) ;
  - `fx_spark` (1.40.0) : étincelles du foyer de la forge de campagne, jaunes virant au rouge, projetées vers le haut, de
    temps en temps une étincelle plus lourde qui retombe en fumant.
  Et les points déjà connus : `fx_flame` (petite flamme), `fx_smoke` (fumée légère de feu de camp), `fx_mist` (brume
  basse), `fx_leaf`, `fx_insect` (mouches), `fx_glint` (reflet sur le métal), `fx_drip`, `fx_bubble`, `fx_rise` / `fx_soul`
  / `fx_spore` (cendres). **Au plus 3 particules par seconde** par décoration (réglage « Toutes »), multipliées par
  `particleChance` ; 40 % en « Réduites », aucune en « Minimales ».
- **Son** : près des décorations qui ont des flammes ou des braises (feu de camp, épave en feu, camp abandonné ; 1.40.0 :
  forge de campagne, campement avancé ; et tout modèle avec des points `fx_ember` / `fx_flame` / `fx_spark` ou des flammes
  `flicker_*`), le **crépitement du feu de camp vanilla**,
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
  "siegeAnimations": true,
  "siegeSounds": true,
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
| `siegeAnimations` | 1.40.0 : animations déclenchées des engins de siège ; `false` : engins immobiles (repos ou pose finale gardée), ni sons ni poussière d'animation | défaut `true` |
| `siegeSounds` | 1.40.0 : sons des animations des engins (grincements, déclenchement, corde, sifflement, impact, roues, chaînes) | défaut `true` |
| `renderDistance` | distance de dessin (blocs) | 8 – 512 |
| `detailDistance` | petits détails (os `detail`) | 0 – 256 |
| `animationDistance` | au-delà, immobile (les animations déclenchées aussi : pose figée, ni sons ni poussière) | 0 – 256 |
| `effectsDistance` | particules et sons | 0 – 64 |

Les distances sont celles de la jungle (mêmes champs, mêmes bornes). Un fichier sans cette section reçoit les valeurs par
défaut.

## Contrat des fichiers

- **Descripteur** : `assets/medievalships/bataille/bataille_<clé>.json` (sans couleur) ou `bataille_<clé>_<couleur>.json`
  (les six), au format des décorations : `model`, `texture`, `decor` (null), `extent`, `colliders`, `light`, `group`,
  `variant` (la couleur, pour les objets V), `ladders` (facultatif) ; 1.40.0 : `anims` (facultatif), les événements des
  animations déclenchées :
  `"anims": {"tir": {"length": 3.5, "events": [[0.0, "creak"], [0.35, "release"], [3.3, "impact", "fx_impact_0"]]}}`
  (temps en secondes, type parmi `creak`, `release`, `twang`, `whoosh`, `impact`, `dust`, `wheel`, `chain`, point nommé
  facultatif = un os vide `fx_impact_<n>` du modèle ; un événement mal formé est ignoré, jamais une erreur). Repère : blocs,
  origine au centre du bloc d'ancrage, y = 0 dessus du sol, +z vers le joueur qui pose, +x à droite vue de face ; les
  boîtes tournent avec l'objet.
- **Modèle** : `models/entity/bataille_<clé>.bbmodel` (un seul pour les six couleurs), atlas
  `textures/entity/bataille_<groupe>_<couleur>.png`, icône `textures/item/<id>.png` ; générateurs `tools/bataille/`.
  1.40.0 : animations Blockbench dans le champ `animations` du modèle (`name`, `loop` = `once` / `hold` / `loop`,
  `length` en secondes, images clés `rotation` / `position` / `scale`, interpolation `linear` / `catmullrom` / `step`) ;
  le serveur lit seulement leurs noms, modes et durées (pour les commandes), les clients les jouent.
- **Fichiers d'enregistrement** (états de bloc sur le modèle invisible `block/bataille`, définitions et modèles d'objet,
  noms fr_fr / en_us, tags d'immunité) : `python3 tools/bataille/write_bataille_registry.py` (idempotent ; garde les autres
  entrées des fichiers de langue et des tags).
- **Liste fixe** : `fr.medievalships.core.BatailleTypes` (60 noms : série 1 puis série 2, chacune dans l'ordre de sa
  planche ; 6 couleurs ; famille `TentType.BATAILLE`) ; animations : `fr.medievalships.core.SiegeAnimation`. Un descripteur absent ou illisible n'empêche jamais le démarrage : l'objet est enregistré avec une
  enveloppe par défaut (la taille prévue, sans collision) et refusé à la pose.

## Tests

- **JUnit** (`BatailleTest`) : 60 noms en deux séries, 27 en six couleurs, 195 ids dans l'ordre de l'onglet (les 90 de la
  série 1 d'abord, à leur place de 1.39.0), famille `bataille`, enregistrés après les épaves ; 1.40.0 : temps des
  animations (boucle, une fois, pose gardée, pose figée), événements (une fois, par cycle, mal formés ignorés), lecture des
  animations comme le modèle, messages d'erreur, pose des os procéduraux portés par un os animé, réglages
  `siegeAnimations` / `siegeSounds`, animations et événements des modèles présents conformes au contrat ; noms des six couleurs en français et en anglais ; même liste que l'outil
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
  1.40.0 : la série 2 sur sa propre planche (plus espacée) et ses autres couleurs, posées et vérifiées comme la série 1 ;
  **chaque animation de chaque modèle animé** lancée par `/bataille anim` (état de l'entité de bloc côté serveur, le même
  côté client, rendu échantillonné de près, événements joués et comptés), `boucle`, `/bataille anims`, message rouge pour
  une animation absente du modèle et pour un modèle sans animation, immobile avec `siegeAnimations` à `false` et au-delà
  de la distance d'animation, `anim nearest` depuis une position, `stop` (serveur et client), aucune entité créée ; une
  animation « pose gardée » retrouvée après le redémarrage ; captures `bataille_8_siege_planche_jour` / `_nuit` / `_pres`,
  `bataille_8_siege_couleurs`, `bataille_9_trebuchet_tir` (le trébuchet en plein tir) et `bataille_9_trebuchet_apres_tir`.

## Limites (honnêtes)

- Les modèles, atlas, descripteurs et icônes viennent des branches de modélisation ; tant qu'un objet n'a pas son
  descripteur, il est refusé à la pose et son icône peut manquer (texture violette et noire).
- Les collisions, le passage sous les arches et la lumière viennent des descripteurs : le code les lit tels quels.
- Les réglages sont **par client** (chacun lit son fichier) : un serveur ne peut pas imposer les distances ni couper les
  effets de ses joueurs.
- Particules et sons sont des effets vanilla : leur aspect exact dépend du jeu et des packs de ressources.
- Pas de recette : les objets s'obtiennent en créatif ou par commande.
- **Testé en jeu** (scénario `bataille` seul, quatre variantes, solo, redémarrage, serveur dédié) : sans aucun modèle
  (onglet, refus des 90 objets, aucun plantage), avec 30 descripteurs sur 90, puis avec les 90 : pose, orientation,
  collisions, client, aventure, flammes, braises, fumée noire et crépitement près de l'épave en feu, `cartSmoke`,
  animation, commandes, redémarrage — tout réussi. Détails dans [TESTS.md](TESTS.md).
- **1.40.0, testé en jeu** (scénario `bataille` seul, quatre variantes, solo, redémarrage, serveur dédié, 285 vérifications
  réussies par variante) avec la série 1 complète et un modèle de test temporaire de baliste : 195 objets dans l'onglet,
  refus des objets sans modèle, animations lancées, synchronisées, échantillonnées, événements comptés, `boucle`,
  `siegeAnimations`, distance, `nearest`, `stop`, animation gardée après le redémarrage.
- **Non testé** : la vapeur (`fx_steam`) n'est pas mesurée par le test en jeu ; l'aperçu de pose n'est pas vérifié (seulement
  la pose) ; le rendu n'a été regardé que sur les captures du test en jeu.
- **1.40.0, animations** : les sons sont des sons vanilla approchants (pas de sons propres au mod) ; les collisions ne
  suivent pas l'animation (une passerelle abaissée n'est pas praticable) ; l'état d'animation est oublié par
  `/bataille deplacer` ; un joueur qui charge l'engin plus de 1,5 s après le lancement ne réentend pas les événements déjà
  passés ; les modèles et leurs animations viennent des branches de modélisation : l'intégration Java a été testée en jeu
  avec un petit modèle de test temporaire (une baliste à trois animations, jamais livré), les vrais engins le sont à la
  réunion des branches.
