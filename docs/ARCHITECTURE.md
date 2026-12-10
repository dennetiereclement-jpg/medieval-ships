# Architecture technique

## Vue d'ensemble

```
fr.medievalships
├── core/            Java pur, sans Minecraft, testé unitairement
│   ├── Ships            les types de navires : GALLEY, GALLEON (forme, plan, sièges, réglages)
│   ├── ShipType         identifiant, nom, géométrie et réglages par défaut d'un navire
│   ├── HullShape        forme paramétrique de coque (identique aux générateurs des modèles 3D)
│   ├── HullProfile      ancienne façade de la forme de la galère (conservée)
│   ├── ShipGeometry     une instance par type : coque, ponts, superstructures en boîtes de
│   │                    collision, sièges, sondes, visée, sabords
│   ├── ShipPhysics      accélération, inertie, barre, inertie de rotation
│   ├── ShipMover        déplacement avec collisions (terrain, quais, autres coques)
│   ├── Autopilot        pilote PNJ : points, escales, évitement, déblocage
│   └── Route, Waypoint, Gait, ShipConfig (par navire), ServerSettings (communs)
├── entity/          ShipEntity (commune) + GalleyEntity, GalleonEntity (une ligne chacune)
├── mixin/           EntityCollisionMixin (le pont devient solide)
├── command/         /ship
├── data/            config JSON + PersistentState (itinéraires, ferries, joueurs)
├── network/         paquet d'interaction client → serveur
└── client/          rendu (lecteur .bbmodel), visée précise, transport du joueur local
```

Aucune dépendance en dehors de Fabric API : **ni GeckoLib, ni Valkyrien Skies, ni Eureka**.
Le modèle et ses animations sont lus directement depuis le fichier Blockbench par un petit
lecteur intégré (`BbModel`), ce qui évite une dépendance supplémentaire à maintenir à chaque
version de Minecraft tout en gardant le modèle éditable dans Blockbench.

Chargement des modèles (1.49.0, équipe O1) :

* Les `.bbmodel` du dépôt restent complets, ouvrables dans Blockbench. **Ceux du jar sont allégés au
  `processResources`** (`core/ModelMinifier`, appelé par `build.gradle`) :
  * les champs que seul l'éditeur lit sont retirés (listes `ELEMENT_DROP`, `GROUP_DROP`, `TEXTURE_DROP`,
    `KEYFRAME_DROP`) ;
  * les uuid sont raccourcis, le même identifiant pour le même uuid partout où il sert ;
  * les espaces sont retirés.

  Lire un nouveau champ du fichier impose de le retirer de ces listes. Le garde de `ModelMinifierTest` échoue si
  une source du mod nomme un champ retiré. Le même test vérifie, modèle par modèle, que le modèle lu du fichier allégé
  est identique. Le `.bbmodel` d'un pack de ressources n'est pas allégé et se lit comme avant.
* Les rechargeurs (`ShipModels`, `TentModels`, `DoorModels`, `CaravanModels`) listent ce qu'ils vont lire dans leur
  `preload(Jobs)`.
  * `client/render/ModelPreload` le lit d'avance, hors du fil principal, pendant que le jeu prépare ses propres
    ressources.
  * Chaque rechargeur prend le modèle déjà lu (`ModelPreload.model` / `json`), ou le lit lui-même comme avant.
  * Un modèle oublié dans `preload` est donc lu sur le fil principal, sans rien de faux.

## Plusieurs navires, un seul code

Chaque navire est décrit par un `ShipType` (`core/Ships.java`) : une forme de coque
paramétrique (`HullShape`), un plan (`ShipGeometry.Spec` : sièges, barre, mâts, volumes
solides comme les châteaux, la cabine ou le balcon, sabords) et ses réglages par défaut.
Tout le reste est commun : `ShipEntity` (navigation, flottaison, passagers, transport sur le
pont, pilote automatique, persistance), les collisions, les commandes, le rendu
(`ShipRenderer` + un `ShipModels.Visual` par navire). Les sous-classes `GalleyEntity` et
`GalleonEntity` (et les autres) ne font que dire quel type elles sont.

Ajouter un navire = un `ShipType` dans `Ships`, une sous-classe d'une ligne, un `registerShip`,
un modèle Blockbench et une ligne dans `ShipModels`.

La galère n'a pas changé : ses valeurs sont reprises telles quelles dans `Ships.GALLEY`, son
identifiant d'entité (`medievalships:galley`) et d'objet aussi, ses sauvegardes se chargent
sans conversion, et le test `galleyGeometryUnchanged` compare toute sa géométrie (sondes,
sièges, boîtes de collision, visée, embarquement) à un instantané pris sur la version 1.1.1.

### Ligne de flottaison, parties hors coque, machine à vapeur (1.5.0)

* `HullShape.waterlineY` : hauteur de l'eau dans le repère du navire (0 pour la galère, inchangé).
  Flottaison, mise à l'eau, déblocage (`unstuck`), navigabilité, sondes de terrain et écume
  l'utilisent : le galion, le vaisseau, la galère rouge, le bateau à vapeur et le voilier
  flottent plus haut sans rien changer à leurs ponts ni à leurs collisions.
* `ShipGeometry.Spec.extraProbes` et `aiHalfWidth` : sondes de terrain et largeur vue par le
  pilote automatique pour ce qui dépasse de la coque (le tambour de la roue à aubes, à 6 blocs
  de l'axe) ; le tambour est aussi un volume solide pour les joueurs et les nageurs.
* La roue à aubes a sa propre phase (`ShipEntity.wheelPhase`), qui avance avec la **vitesse
  signée** (synchronisée) : elle tourne en arrière en marche arrière ; l'animation `paddle` est
  jouée avec cette phase.
* `ShipModels.Engine` (fumée des cheminées, écume de la roue, battement de la machine) :
  effets uniquement côté client, à moins de 80 blocs (sons à moins de 48), une à quelques
  particules vanilla par tick, aucun coût serveur ni réseau.
* `lantern_sway` : balancement des lanternes suspendues du voilier elfique.
* Commandes : `Ships.ALIASES` (`grand_warship` → `warship`) ; les identifiants des entités et
  des sauvegardes ne changent jamais.

### Variantes d'un navire : les navires fantômes (1.35.0)

* `ShipType.variant(id, nom)` : un type de navire à part entière (identifiant, entité, objet, nom, section de
  configuration, autorisations), bâti sur un autre (`base`) dont il reprend **la même instance** de géométrie et les
  mêmes réglages par défaut. Tout ce qui est rangé par navire d'origine est cherché par `baseId()` : passerelle
  (`Gangplank.of`), échelles de coupée (`SideLadder.of`, collisions et rendu), chaloupe (`ShipBoats.of`), modèle et
  passerelle chargés par `ShipModels` (le modèle de la variante est l'instance de celui de sa base, maillage cuit
  partagé), profil de pont-levis à défaut d'un profil propre. Une section de configuration absente reprend celle de la
  base. `Ships.GHOST_VIKING` (galère rouge) et `Ships.GHOST_SLOOP` (sloop) en sont les deux seules, ajoutées à la fin de
  `Ships.ALL` (aucun index ne bouge) ; leurs entités étendent celles de leur base.
* Rendu (`ShipRenderer`, `ShipModels.Ghost`) : la pose est construite une fois par passe par la même fonction pour
  tous les navires ; un fantôme ajoute une passe translucide des os de voile seuls (`BbModel.solo`) après sa passe
  découpe (voiles cachées), puis une passe `entityTranslucentEmissive` d'une copie du modèle réduite aux faces que son
  masque éclaire (`BbModel.FaceFilter`, `TexelMask`), couleur de sommet = alpha de pulsation (`GhostShips.glowAlpha`).
  Les autres navires sont dessinés exactement comme avant.
* Effets : `GhostEffects` (client, à moins de 32 blocs de la coque, réglage de particules respecté, plus la nuit).

### Flottaison chargée et eau du monde cachée dans les pièces (1.28.0, 1.28.1)

* `WATERLINE_Y` de chaque navire (constante de son `Layout`, reflétée dans `tools/<navire>_shape.py`) remontée pour
  que la coque soit visiblement dans l'eau, la préceinte ou la bande basse à la surface : galion −1,5 → −0,4,
  vaisseau −1,1 → −0,1, galère rouge −0,45 → −0,2, bateau à roue −0,8 → −0,35, voilier elfique −0,6 → −0,35,
  Vieux Corsaire 0 → 0,5, frégate, navire au lion, forteresse et vapeur à engrenages 0 → 0,6. Choisies sur le profil
  de chaque coque : quille et bouchain sous l'eau, sabords, hublots, galeries et planchers des ponts inférieurs au
  moins 0,4 à 0,5 au-dessus, charnière de passerelle au-dessus d'un quai d'un bloc. Tout ce qui lit `waterlineY`
  suit (flottaison, mise à l'eau, navigabilité, sondes, écume, gabarit des ponts-levis) ; ponts, pièces, grilles,
  modèles et collisions inchangés. Galère, chaloupe, sloop, aéronefs et Nautilus inchangés.
* `InteriorGrid.hidesWater` (règle pure, testée par `DryWaterTest`) et `DryWater` (client) : un bloc d'eau du monde
  n'est pas dessiné quand, sur 27 points du bloc (0,1 / 0,5 / 0,9 de chaque axe, dans le repère du navire), au moins
  un est sec (pièce, cloison, plancher, meuble, porte, sas vidé) et aucun hors coque ; à cheval sur la coque, caché
  seulement si les points secs sont plus nombreux que les points extérieurs. Les blocs loin de la grille sont écartés
  d'un seul test. Les sections de rendu autour d'une coque sont redessinées dès que le navire est vu pour la première
  fois (posé, chargé, téléporté, suivi de loin), puis quand il bouge ou ouvre une porte près du joueur.
* 1.28.1 : l'eau est écartée par `DryWaterFluidHandler`, un `FluidRenderHandler` de Fabric API enregistré pour l'eau
  calme et courante autour du gestionnaire précédent (celui de Fabric API ou d'un autre mod), qui lui délègue sprites,
  couleur et dessin et ne fait que sauter les blocs cachés. C'est le chemin que suit **Sodium** : son
  `fabric/render/FluidRendererImpl.render` (0.8.14, mc1.21.11) cherche le gestionnaire dans `FluidRenderHandlerRegistry`
  et appelle `FluidRendering.render(handler, …)`, c'est-à-dire `handler.renderFluid`, avec son propre moteur rapide comme
  géométrie par défaut ; il n'appelle jamais le `FluidRenderer` de Minecraft, sur lequel le mixin `FluidRendererMixin`
  (conservé en secours) est donc sans effet. La règle compte aussi les 9 points de la face supérieure du bloc
  (`waterSamples` renvoie `{hors coque, sec, mouillé, face sup. hors coque, face sup. sèche}`) : face supérieure
  entièrement dans la coque et sèche → caché quoi qu'il y ait dessous. Filets de sécurité dans `DryWater.tick` : second
  redessin 2 s après la première apparition ; chaque section maillée avec une coque à portée est horodatée de l'instantané
  utilisé (`DryWater.skip`), et tant que l'œil du joueur est dans une pièce sèche à moins de 3 blocs de la surface de l'eau
  (lue dans la colonne centrale de la coque), toutes les 5 s les sections de la bande d'eau autour de la coque plus
  anciennes que son dernier redessin sont replanifiées.

### Aéronefs : le dirigeable (1.6.0)

Le dirigeable partage tout le reste du mod (entité `ShipEntity`, objet, réseau, sièges, marche
libre sur le pont de la nacelle, emport des passagers, commandes, sauvegarde, configuration) ;
seule sa physique change :

* `ShipGeometry.Spec.flying` le désigne comme aéronef ; la nacelle est une coque comme celle
  des navires (`HullShape`), le ballon est une suite de boîtes solides (on ne le traverse pas, il
  bloque le terrain) et des sondes de terrain couvrent le ballon, la queue, l'hélice, les
  ailerons et la tige avant (`extraProbes`). Les dimensions qui ne viennent pas de la coque
  (`boundingRadius`, `aiReach`, `aiBack`, `lowestY`) sont données par la spec.
* `core/Flight.java` : **pas de gravité en vol**, une vitesse verticale qui suit l'ordre
  (Espace/Ctrl, ou le pilote automatique) avec une accélération limitée (montée et descente
  lentes), et une **altitude qui se maintient seule** (touches relâchées, arrêt, pilote absent) ;
  le **plafond** `maxAltitude` n'est jamais dépassé. Chaque tick : mouvement horizontal (même
  physique et mêmes collisions que sur l'eau), puis mouvement vertical refusé s'il ferait entrer
  le dirigeable dans un obstacle (posé au sol, il ne s'enfonce pas ; sous un toit, il ne monte
  plus).
* Pilote automatique : le pilote des navires suit l'itinéraire en plan (cap, vitesse, escales,
  anticipation des virages, évitement), ses colonnes « navigables » étant celles que le
  dirigeable peut survoler sous le plafond ; `Flight.autopilot` y ajoute l'altitude : celle du
  point visé, mais au moins `aiClearance` au-dessus du relief et des bâtiments sur la longueur du
  dirigeable et devant lui (`heightmap` MOTION_BLOCKING, peu coûteux), descente à l'altitude de
  l'escale dans les `aiApproachDistance` derniers blocs, escale atteinte seulement à la bonne
  hauteur, cap de l'escale pendant l'attente. Les mêmes calculs tournent dans les tests unitaires
  (`AirshipTest`, monde simulé avec une colline) et dans le jeu.
* Les **itinéraires aériens** (`Route.air`) sont distincts des itinéraires maritimes ; leurs
  points ont une hauteur, un cap (`yaw`) et une vitesse (`speed`) facultatifs.
* Placement : l'objet accepte n'importe quelle surface ; le dirigeable apparaît au-dessus, à la
  première hauteur où il ne touche rien (`ShipPlacement.placeInTheAir`).

### Préparé pour les canons

`ShipGeometry.gunports()` donne pour chaque sabord sa position (repère du navire) et son bord
de tir ; le modèle du galion contient un os vide `cannon_l1`…`cannon_r6` à chaque sabord et un
os de mantelet `gunport_*` (ouvrable par une future animation). Un futur système de combat
pourra donc ajouter les canons sans toucher au modèle ni aux collisions.

## Une seule entité, autorité serveur

Chaque navire est **une seule entité** (`medievalships:galley` ou `medievalships:galleon`). Toute la navigation tourne sur le
serveur, 20 fois par seconde :

1. commandes : entrées du barreur (le serveur reçoit déjà les touches Z/Q/S/D, Espace, Ctrl
   via le paquet vanilla `PlayerInput`, aucun paquet supplémentaire) ou pilote automatique ;
2. `ShipPhysics` : vitesse et vitesse de rotation ;
3. flottaison : la hauteur suit la surface de l'eau mesurée sous la proue, le centre et la
   poupe ;
4. `ShipMover` : le déplacement est testé avec ~140 points de sonde répartis sur la coque
   (quille, flottaison, au-dessus de l'eau pour les quais). Si le mouvement complet heurte
   quelque chose, le navire essaie sans rotation, rotation seule, puis en glissant le long de
   l'obstacle ; sinon il s'arrête avec un léger rebond. Un navire déjà engagé dans un obstacle
   ne peut faire que des mouvements qui ne l'enfoncent pas davantage : il ne reste jamais
   bloqué définitivement (marche arrière toujours possible) ;
5. le cap précis est synchronisé par le DataTracker (les paquets d'entité arrondissent les
   angles à 1,4°, trop grossier pour une coque de 20 blocs) ; les clients interpolent.

Le barreur n'est **pas** le « controlling passenger » vanilla : il envoie seulement ses
touches. Le navire est donc identique pour tous les joueurs et pour le pilote automatique,
et il n'y a pas de désynchronisation entre clients. La latence du barreur est masquée par
l'inertie d'un navire de cette taille.

## Passagers assis

Galère : 9 places, la barre (siège 0) et 8 places sur les 4 bancs. Galion : 16 places, la
barre (siège 0), 8 bancs le long des pavois du pont principal, 3 sur le gaillard d'avant,
2 sur le gaillard d'arrière et 2 chaises dans la grande cabine. Les sièges sont des positions
locales tournées avec le navire (`getPassengerAttachmentPos`) ; l'attribution des sièges est
synchronisée vers les clients. Les passagers tournent avec le navire (leur caméra suit le cap)
et regardent librement autour d'eux ; seul le siège 0 pilote.

## Marche libre sur le pont — comment ça marche

C'était le point le plus délicat. Solution retenue, fiable sans moteur physique externe :

1. **Le pont est solide.** Minecraft calcule les collisions d'une entité avec une liste de
   formes. `EntityCollisionMixin` ajoute à cette liste, pour chaque navire proche, de petites
   boîtes alignées sur le monde qui pavent le pont (cases de 0,5 bloc) et la coque (parois du
   bastingage jusqu'à la quille). Chaque boîte couvre une petite cellule tournée de la coque :
   leur union épouse la forme réelle pour **n'importe quel cap** (testé tous les 7,5°), sans
   trou ni grosse boîte rectangulaire. Seules les boîtes proches de l'entité qui bouge sont
   générées (une dizaine en général). Les marches de 0,5 bloc vers les ponts surélevés de la
   poupe et de la proue se montent naturellement ; le bastingage (1,1 à 1,6 bloc) empêche de
   tomber par-dessus bord mais s'enjambe en sautant.
2. **Ce qui est à bord suit le navire.** Après chaque tick, tout ce qui se trouve dans le
   volume du pont (y compris en plein saut) est déplacé exactement comme la coque : translation
   et rotation autour du navire, cap compris.
   * Joueur local : côté client (c'est le client qui simule son propre joueur), après le tick
     de toutes les entités, en ne décalant que la position courante pour que joueur et navire
     s'interpolent ensemble à l'écran (pas de tremblement).
   * Mobs, PNJ, objets au sol : côté serveur.
3. **Pas de faux « moved wrongly ».** Côté serveur, les joueurs ne reçoivent pas les
   collisions de coque : le client est déjà l'autorité de son propre mouvement et la coque
   serveur a quelques ticks d'avance sur celle que voit le client. Résultat : aucune
   correction de position intempestive. Le contrôle anti-vol vanilla (« flying ») ne regarde que
   les blocs sous les pieds : sur les ponts surélevés l'eau est trop loin, le compteur est donc
   remis à zéro pour les joueurs qui se trouvent sur un navire.
4. **Clics précis.** La boîte d'entité est petite ; la visée (barre, bancs, coque, pont) est
   calculée contre la vraie géométrie et envoyée au serveur par un paquet dédié, validé
   (distance maximale 8 blocs). Cliquer sur le pont n'atteint jamais l'eau ou le fond sous la
   coque (impossible de vider l'eau sous le navire avec un seau).

5. **Compatibilité Lithium (et mods qui remplacent les collisions).** Lithium réécrit le calcul
   des collisions d'entités et contournait notre ajout : les joueurs traversaient le pont en
   sautant. Un mixin optionnel (`mixin/compat`, chargé seulement si Lithium est présent) ajoute
   les coques à la liste de collisions de Lithium. En plus, un **filet de sécurité** indépendant
   de tout mod replace sur le pont (sans saut visible) une entité qui se retrouverait dans
   l'épaisseur du pont. Vérifié en jeu, avec et sans Lithium (voir TESTS.md).
6. **Volumes multiples.** Au-delà de la coque, chaque navire déclare des volumes solides
   (`ShipGeometry.LocalBox`) tournés avec lui : pour le galion, plancher du gaillard d'arrière
   (toit de la grande cabine), cloison et sa porte, tableau arrière et porte du balcon, balcon
   et balustrade, dunette et son toit, marches des escaliers, barrières des gaillards. Ils sont
   découpés en petites boîtes alignées sur le monde exactement comme le pont, et servent aussi
   à la visée, au transport des entités (balcon en porte-à-faux compris) et au choix du point
   d'embarquement (jamais dans un mur ni dans la cabine fermée).

Limites connues, assumées :

* le roulis/tangage est **visuel** (≤ 1°) : le plancher de collision reste horizontal ;
* l'IA de déplacement des mobs vanilla ne « comprend » pas un pont mobile : un mob à bord est
  transporté correctement mais peut tomber à l'eau s'il marche vers le bastingage ouvert ;
* un joueur avec ~300 ms de ping ou plus voit la coque avec un léger retard ; la marche reste
  fluide car le transport est calculé sur la coque affichée.

Pourquoi pas Valkyrien Skies/Eureka : ils transforment des blocs du monde en « shipyard », ce
que vous ne voulez pas (navire en blocs), et ajoutent une dépendance lourde dont la version doit
suivre chaque mise à jour. Notre approche ne touche qu'une méthode de collision vanilla.

## Pilote automatique

* Suivi de route par « poursuite pure » : le navire vise un point 12 blocs plus loin sur le
  segment courant ; en fin de segment ce point glisse sur le segment suivant, d'où une
  anticipation naturelle des virages.
* Vitesse planifiée : allure de croisière, réduite dans les virages serrés, puis profil de
  freinage `v = √(2·a·d)` vers la prochaine escale pour s'arrêter au point exact.
* Évitement local, recalculé toutes les 5 ticks (pas de calcul de chemin global) : des rayons
  de largeur de coque sont lancés de -100° à +100° autour du cap voulu ; le premier cap libre
  le plus proche est choisi, en gardant le même côté pour contourner un obstacle (pas
  d'hésitation). La portée augmente avec la vitesse (≥ 36 blocs).
* Déblocage : sans progrès pendant 6 s → marche arrière en braquant ; après plusieurs échecs
  il tente l'autre côté ; sans rapprochement de l'objectif pendant 50 s → point de passage
  abandonné ou alerte aux administrateurs.
* Adapté à chaque navire : la longueur devant le centre (`aiReach`), la demi-largeur des rayons
  de dégagement et le rayon d'arrivée « à quai » viennent de la géométrie du navire ; les
  distances d'anticipation, de détection et de freinage viennent de sa configuration. Le
  galion, qui ne peut pas pivoter sur place, garde de l'erre pour faire demi-tour
  (`aiTurnAroundSpeed`) et son délai d'abandon est proportionnel à sa longueur.
* Validé en simulation : aller-retour autour d'une île, route à plusieurs virages, et
  60 archipels aléatoires (57 réussis ; les 3 échecs étaient des ports encombrés d'îlots à
  7 blocs, où l'administrateur doit ajouter un point de passage — le navire l'a signalé).

## Pont-levis automatique (1.24.0)

```
fr.medievalships.core.bridge   Java pur, testé : LeafFrame (charnière, axe, rotation), LeafShape (boîtes d'un
                               vantail, volume balayé, dessous), ChannelZones (axe du chenal, approche des deux
                               côtés, passage, hystérésis, portée d'une coque), Gauge (gabarit -> verdict),
                               BridgeCycle (FERMÉ / ATTENTE_SÉCURITÉ / OUVERTURE / OUVERT / FERMETURE / ERREUR),
                               BridgeTuning, DrawbridgeConfig et VesselProfile (configuration)
fr.medievalships.bridge        Drawbridge (définition, blocs capturés, analyse du monde, retrait / remise des
                               blocs, tick, sons, messages), Drawbridges (chargement, tick serveur, sauvegarde,
                               synchronisation, API gate/request), VesselScanner (navires -> enveloppes),
                               DrawbridgeCollisions (registre des boîtes, serveur et clients), DrawbridgeData
fr.medievalships.command       DrawbridgeCommands (/pontlevis)
fr.medievalships.network       DrawbridgeSyncPayload (serveur -> client)
fr.medievalships.client.bridge DrawbridgeClient (registre client, angle depuis le tick de départ),
                               DrawbridgeRenderer (blocs tournés, chaînes, aperçu)
```

* **Pas d'entité.** Un pont est une donnée du monde (`PersistentState`, JSON) tickée par le serveur. Fermé, le
  tablier est fait de ses vrais blocs ; ouvert ou en mouvement, chaque vantail est une liste de boîtes de collision
  (les boîtes de collision des blocs capturés, tournées autour de la charnière par l'angle courant et englobées),
  ajoutées aux collisions des entités par le même mixin que les coques (`ShipCollisions` → `DrawbridgeCollisions`,
  chemin vanilla et chemin Lithium), et obstacle pour les sondes des coques (`ShipWorld.blocked`). Des barrières
  statiques ferment les extrémités pendant la manœuvre. Les joueurs ne reçoivent pas les vantaux mobiles côté
  serveur (comme les coques : leur client les a), seulement les barrières.
* **Synchronisation.** Un paquet par changement (définition, transition du cycle, connexion, changement de monde)
  : repères, blocs (positions + états), chenal, et le mouvement (état, angle de départ et d'arrivée, tick de départ,
  durée, courbe d'amortissement `BridgeCycle.ease` partagée). Chaque client calcule le même angle que le serveur à
  partir de l'heure du monde ; le rendu interpole au tick fractionnaire. Les chaînes de levage sont de simples
  poutres texturées (atlas des passerelles) entre le bout libre et des ancres au-dessus de la charnière. Les blocs sont dessinés par `submitBlock` dans un repère tourné (`RotationAxis.of(v × up)`),
  éclairés depuis leur position du moment.
* **Détection** toutes les 5 ticks : navires du mod depuis `ShipTracker` (jamais un parcours de toutes les
  entités), barques vanilla et véhicules à profil par une requête de boîte indexée sur la zone de détection.
  Enveloppe : `ShipGeometry.topY` (mâts, châteaux), occupants, largeur pour le cap ; profils éditables. Les
  dimensions statiques des modèles sont déjà calculées une fois par type.
* **Pilote automatique** : `Drawbridges.gate` borne la vitesse d'un navire qui attend l'ouverture (freinage
  `√(2ad)`, arrêt à `stopDistance` de la proue au tablier) et appelle `Autopilot.externalHold` pour qu'il ne se croie
  pas bloqué ; rien d'autre n'est changé dans la navigation.
* **Persistance** : définition, blocs capturés (états + NBT des block entities), état et angle ; reprise au
  redémarrage à l'angle sauvegardé, boîtes recréées, 5 s de maintien le temps que les entités du passage se
  chargent, tickets de tronçons (5 × 5) tant que le pont n'est pas fermé.

## Fonctions communes à tous les vaisseaux

* **Aperçu de placement** (`client/PlacementPreview`) : à chaque tick où le joueur local tient
  l'objet d'un vaisseau, la visée (`ShipItem.placementTarget`, celle du clic droit), le point de
  départ (`ShipPlacement.Aim` : milieu de la face visée, cap arrondi à 2°, **le même que celui du
  clic** dans `ShipItem.use`) et le contrôle d'espace (`ShipPlacement.find`, celui du serveur : sondes
  de la coque contre le relief, les blocs et les autres coques, arrêt à la première sonde bloquée)
  sont refaits sur le monde du client, mais seulement quand la face visée ou le cap arrondi change,
  et au plus toutes les 10 ticks sinon. Tant que la visée reste sur la même face au même cap arrondi,
  client et serveur calculent exactement le même emplacement.
  Le modèle Blockbench du vaisseau est dessiné translucide (calque `entityTranslucent`, couleur
  verte ou rouge, pleine lumière) par l'évènement `WorldRenderEvents.BEFORE_ENTITIES` de Fabric,
  sans les os `rooms`, `furniture`, `fittings`, `detail` ni les meubles de remplacement.
* **Tableau de bord du pilote** (`core/PilotHud`, texte pur testé ; `client/PilotHudOverlay`,
  élément de HUD Fabric `HudElementRegistry`) : construit à chaque tick client à partir de l'état
  synchronisé (vitesse, vitesse verticale, profondeur, allure, pilote automatique) ; une seule valeur
  synchronisée de plus : `"phase;itinéraire;point;x;y;z"` du pilote automatique, mise à jour deux
  fois par seconde et seulement quand elle change, et la limite de vitesse d'un administrateur
  (`/ship speed`). Les touches affichées sont lues dans les options du joueur. Il remplace le message
  périodique de la barre d'action.
* **Réglages du serveur côté client** (`network/ServerConfigPayload`, `data/SyncedConfig`) : à la
  connexion et après `/ship reload`, le serveur envoie à chaque joueur les règles de placement
  (`adminPermissionLevel`, `placeRequiresAdmin`, `placeAdminOnly`, `placeAllowedPlayers` : le client
  les compare à son propre niveau de permission, que le jeu tient à jour) et, par vaisseau, le plafond
  d'altitude, `bankAngle` et les trois vitesses d'allure. L'aperçu, l'inclinaison et le tableau de
  bord les utilisent ; avant réception (et en solo, où ce sont les mêmes) la configuration locale
  sert.
* **Inclinaison en virage** (`Flight.bankTarget`, `bankLimit`, `bankStep`) : virage coordonné
  `tan φ = v·ω / g` (g = 9,8 blocs/s²) calculé par chaque client à partir de la vitesse
  synchronisée et du cap, lissé (constante de temps 0,8 s) et dessiné par une rotation autour de
  l'axe longitudinal à la hauteur du pont principal. Les collisions ne la voient pas. Borne :
  `min(bankAngle, 2 asin(0,5 / 2r))`, `r` étant la plus grande distance à cet axe d'un endroit où l'on
  marche (bord du pont à hauteur de tête, toutes les cellules praticables de la grille intérieure) :
  aucun plancher, mur ou meuble ne paraît à plus d'un demi-bloc de sa collision (exactement :
  un point à `r` de l'axe se déplace de la corde `2 r sin(φ/2)`, d'où la borne
  `2 asin(0,5 / 2r)` ; `Flight.bankPoint` reproduit la transformation du rendu et le test unitaire
  l'applique à toutes les cellules praticables). Pour les aéronefs,
  elle remplace la gîte à la barre des navires.
* **Destinations** (`core/GotoRoutes`, `command/DestinationCommands`) : une destination est un
  itinéraire d'un seul point (`goto-<UUID>`, mode `once`) suivi par le pilote automatique existant ;
  rien de nouveau dans la navigation elle-même. Celle d'un administrateur est menée comme un ferry
  (tickets de chunks, enregistrement pour le redémarrage) jusqu'à l'arrivée ; celle d'un joueur
  (`gotoByAdmin = false`, sauvegardé avec l'entité) ne pose aucun ticket ni enregistrement, et est
  annulée après 10 s sans joueur à bord (passager, ou pieds dans le volume transporté de la coque).
  Quand le pilote automatique signale qu'il est bloqué (`Autopilot.Listener.stuck`), une destination
  est annulée au tick suivant. La destination d'un navire doit être de l'eau libre :
  `ShipPlacement.openWaterNear` cherche, en anneaux de 2 blocs jusqu'à 32, un point dont la colonne et
  quatre colonnes à une demi-largeur de coque sont navigables (au plus quelques milliers de lectures
  de blocs, une fois par commande, chunks chargés seulement). Les refus de `/pilote` sont décidés par
  une fonction pure testée (`GotoRoutes.vesselRefusal`, `destinationRefusal`). Le pilote automatique
  aérien regarde devant lui à la distance de sa vitesse de croisière (et non de sa vitesse du moment) :
  un dirigeable qui ralentit pour monter au-dessus d'un mur ne le perd plus de vue.

## Persistance

Sauvegardé avec l'entité : position, cap, vitesse, vitesse de rotation, barre, allure, limite
de vitesse, mode automatique, itinéraire, point visé, sens, phase (en mer / à quai), temps
d'attente restant, nom. Sauvegardé dans le monde (`data/medievalships.dat`) : itinéraires,
dernière position des navires automatiques, navire de chaque joueur déconnecté à bord,
destinations enregistrées (`/ship destination add`).

## Performances

* calculs uniquement côté serveur, sur les navires chargés ;
* sondes de coque testées seulement quand le navire bouge ou tourne ;
* évitement d'obstacles toutes les 5 ticks, jamais de recherche de chemin ;
* collisions : liste en cache des navires par monde, rejet par distance avant tout calcul ;
* réseau : position vanilla + 7 valeurs DataTracker envoyées seulement quand elles changent ;
* rendu : galère ~520 cubes / 2900 faces, galion ~1700 cubes / 9000 faces, vaisseau ~3200 cubes / 16 900 faces (deux passes : coque
  et drapeaux, pour l'emblème remplaçable) ; animations calculées par le client à partir de
  l'état synchronisé ; culling sur la taille réelle de chaque navire ;
* collisions du galion : même coût par entité que la galère (seules les cellules proches de
  l'entité qui bouge sont générées), une vingtaine de boîtes en moyenne ;
* aucune génération naturelle, aucune structure, aucun spawn automatique.
