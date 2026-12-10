# Performances — mesures et optimisations (1.29.0)

Le mod dessine de très gros modèles (un navire de ville fait 6 000 à 7 500 cubes, soit 30 000 à 37 000 faces ; le
Nautilus 134 000 faces avant élagage des plaques fines) et ajoute ses coques aux collisions de chaque entité qui
bouge. Sur un serveur MMO avec des dizaines d'accessoires en ville et plusieurs gros navires à quai, c'est le temps de
trame des clients et le temps de tick du serveur qui comptent. Ce document garde, version par version, ce qui a été
mesuré par le banc en jeu et ce qui a été optimisé.

## Le banc de mesure (`PerfGameTest`, joué par la CI en solo et sur serveur dédié)

Sur un terrain à part (x 6000) :

- une **place de 40 accessoires** (6 tentes de camp, 6 tentes de marchands, 8 tentes de marché, 6 charrettes,
  4 ateliers, la taverne, 6 décorations, 3 pieux) sur 8 colonnes espacées de 16 blocs et 5 rangs de 14 blocs ;
- un **port** à l'est avec les six gros navires (navire au lion, forteresse, vapeur à engrenages, galion, grand
  vaisseau, frégate bleue) à quai côte à côte à 25 blocs d'intervalle, et le Nautilus ;
- **24 mobs avec leur IA** (villageois et zombies casqués) dans les rues et sur le pont du navire au lion : chacun de
  leurs mouvements passe par le crochet de collision du mod.

Trois caméras (le marché, le quai, le pont du navire au lion), et pour chacune jusqu'à 200 trames (ou 6 s) **avec**
les rendus du mod puis **sans** (bascule de débogage `RenderStats.skip`) : temps de trame moyen, temps passé par le
mod à émettre ses sommets (`RenderStats.emitNanos`, mesuré dans ses propres commandes de rendu), quads et meubles
soumis par trame, cellules de maillage regardées et coupées, mémoire allouée par trame par le fil de rendu
(`ThreadMXBean.getThreadAllocatedBytes`). Côté serveur, 100 ticks à l'arrêt puis 100 ticks avec le navire au lion en
route : MSPT moyen (`MinecraftServer.getTickTimes`), appels du crochet de collision, coques interrogées, boîtes
ajoutées et temps passé par tick (`ShipCollisions.CALLS/SHIPS/BOXES/NANOS`), requêtes de pièces sèches
(`ShipInteriors.DRY_CALLS`), mémoire allouée par tick par le fil serveur, collectes du ramasse-miettes de tout le
banc. Tout est imprimé en lignes PASS avec les chiffres, sans seuil : la CI dessine avec llvmpipe (rendu logiciel), où
chaque trame est lente ; ce qui compte est le **avec / sans** d'un même passage et les compteurs du mod, pas la
valeur absolue. Localement : `./gradlew runProductionClientGameTest -PgametestOnly=perf`.

Modèles chargés (faces) : royal_lion_ship 37 227, fortress_ship 29 489, gear_steamship 34 742, galleon 35 388,
warship 52 702, blue_frigate 26 482, nautilus 121 819 (133 723 avant l'élagage des chants de ses plaques fines).

## Avant / après (CI, llvmpipe, solo)

_Chiffres relevés par la CI (variante vanilla, solo) : avant = branche `perf-baseline` (92e896ca), après = main 1.29.0
(4a842d80) ; voir les lignes `perf client` et `perf server` de `medievalships-test.txt`. Le rendu y est logiciel
(llvmpipe) : seuls les écarts relatifs comptent. Sous Sodium, le pont coûte 18,5 ms par trame au mod en 1.29.0._

| Mesure | 1.28.0 (avant) | 1.29.0 (après) |
|---|---|---|
| Quai : temps de trame avec / sans le mod | 25,5 / 20,6 ms (4,9 ms dus au mod) | 23,6 / 20,8 ms (2,9 ms dus au mod) |
| Quai : émission de sommets du mod par trame | 1,42 ms | 0,24 ms |
| Quai : quads soumis par trame | 11 218 | 2 535 |
| Pont : temps de trame avec / sans le mod | 113,9 / 24,6 ms (89,2 ms dus au mod) | 58,1 / 24,0 ms (34,2 ms dus au mod) |
| Pont : émission de sommets du mod par trame | 14,89 ms | 4,27 ms |
| Pont : quads soumis par trame | 144 734 | 40 948 |
| Marché : temps de trame avec / sans le mod | 42,1 / 18,2 ms (24,0 ms dus au mod) | 30,5 / 18,5 ms (12,0 ms dus au mod) |
| Mémoire allouée par trame (fil de rendu, quai) | 1,18 Mo | 0,12 Mo |
| MSPT à l'arrêt / navire en route | 3,44 / 4,38 ms | 3,86 / 3,83 ms (bruit de la machine partagée) |
| Crochet de collision : appels, temps, coques interrogées par tick | 52 appels, 0,141 ms, 365 coques | 44 appels, 0,124 ms, 16 coques |
| Mémoire allouée par tick (fil serveur) | 495 Ko | 430 Ko |

## Ce qui a été optimisé en 1.29.0

### Client

- **Maillage statique cuit** (`BbModel`) : les os qu'aucune animation ne bouge — la coque, les ponts, les mâts, les
  pièces, le mobilier de secours, soit les neuf dixièmes d'un navire — étaient déjà transformés une seule fois, mais
  recopiés quad par quad à chaque trame à travers un rappel, puis émis sommet par sommet par la chaîne
  `vertex(entry, …).color().texture().overlay().light().normal(entry, …)` de vanilla, qui alloue deux `Vector3f` par
  sommet (huit par face : plusieurs millions d'objets par trame pour six navires). Ils sont maintenant cuits une fois
  en un tableau plat (23 flottants par face : quatre coins avec leurs uv, la normale), groupés par os en **cellules de
  8 blocs**, chaque cellule découpée par texture, par classe de lumière (monde, lampes du vaisseau, faces lumineuses)
  et par face à un ou deux côtés, et le rendu reçoit ces plages entières (`BbModel.MeshSink`). Seuls les os animés
  (voiles, drapeaux, portes, rames, hélices…) sont transformés à chaque trame, par des tableaux de travail de la pose
  (plus aucune allocation par os ni par quad).
- **Émission des sommets** (`MeshEmitter`) : un seul appel `VertexConsumer.vertex(x, y, z, couleur, u, v, overlay,
  lumière, nx, ny, nz)` par sommet — celui que le `BufferBuilder` de vanilla (et celui de Sodium) écrit directement
  en mémoire — avec les positions et la normale de face transformées sur place depuis les matrices de la commande,
  la normale une fois par face.
- **Cellules hors champ** (`RenderCulling`, `WorldRendererMixin`) : vanilla ne coupe qu'une entité entière (sa boîte
  de rendu) ; les cellules du maillage dont la boîte est hors du frustum de la trame (en espace vue, à partir de la
  matrice de projection de chaque rendu du monde) ne sont pas émises — sur le pont d'un navire, la moitié arrière
  est derrière la caméra. Les accessoires dessinés hors de leur bloc (`rendersOutsideBoundingBox`), que vanilla ne
  coupe jamais, sont testés de même par leur emprise : un accessoire hors champ ne soumet rien. Désactivé sous
  Iris/Oculus (leur passe d'ombre redessine les entités du point de vue du soleil) ; sans la mixin (un autre mod qui
  remanie la méthode), tout est dessiné.
- **Faces arrière** : une face vue de dos dont le cube possède la face opposée est cachée par celle-ci ; elle n'est
  pas émise (test `normale · position` en espace vue, une multiplication par face). Les faces dont le cube n'a pas de
  face opposée (le dessus seul d'un pont, une vitre intérieure) sont marquées « deux côtés » et jamais sautées : la
  même image, avec moins de sommets. Les effets translucides (faisceau du projecteur, eau du sas) gardent leurs deux
  faces.
- **Niveaux de détail** : au-delà de 48 blocs les pièces et leur mobilier, au-delà de 80 les petits détails (déjà
  en 1.27), et désormais au-delà de 160 les cordages et les canons (des choses de moins d'un pixel à cette distance).
- **Poses réutilisées** (`BbModel.scratchPose`) par les rendus des navires, accessoires, cibles d'entraînement,
  leviers et aperçu de placement (plus de pose allouée par trame et par texture).
- **Visée** : `ShipPicker` ignore les navires hors de portée du rayon (plus de lancer de rayon par trame contre chaque
  navire du monde) ; `SeatPicker` ne regarde que les accessoires des chunks à portée (plus de copie de la liste de
  tous les accessoires à chaque trame).

### Serveur

- **Crochet de collision** (`ShipCollisions.withHulls`, appelé pour chaque mouvement de chaque entité) : la liste
  vanilla n'est plus copiée que si une boîte est réellement ajoutée (`Lazy`) ; chaque coque passe d'abord une **phase
  large** par cercle englobant (élargi de la portée d'une passerelle déployée) avant tout calcul de pose, d'état de
  portes, d'ouverture de bastingage ou de cellules ; `HullContact` n'alloue plus de tableau d'axes par boîte.
- **Transport des entités du pont** (`ShipEntity.carryEntities`) : un navire à l'arrêt ne balaye plus les entités
  de sa zone à chaque tick (une fois sur dix, pour garder le filet de secours d'une entité enfoncée dans le pont).

### Mesuré et laissé tel quel

- `DryWater.tick` (quelques objets par navire et par tick, redessin borné), le ticker du pieu (tous les 5 ticks, une
  petite boîte), les autres accessoires (aucun ticker), les données synchronisées de `ShipEntity` (déjà envoyées
  seulement quand elles changent), le NBT des navires (quelques dizaines de champs), les charges réseau (`SitPayload`,
  `DrawbridgeSyncPayload`, configuration : rien de périodique).
- Le mobilier des mods de décoration (`submitBlock` par meuble et par trame dans les 48 blocs) : des blocs vanilla,
  déjà coupés par distance ; un cache par vaisseau serait la suite.
- Les modèles sont chargés une fois et partagés par tous les rendus (`ShipModels`, `TentModels`) ; le maillage cuit
  s'ajoute à la mémoire des quads (environ 90 octets par face, cuit à la première trame de chaque modèle dessiné).

## Navires fantômes (1.35.0)

- Un fantôme dessine le **même modèle chargé** que son navire d'origine (une seule instance, un seul maillage cuit en
  mémoire) : passe découpe sans les voiles, puis passe translucide des seuls os de voile (`BbModel.solo` : le reste du
  modèle est parcouru sans rien émettre), puis passe émissive d'une copie du modèle **réduite aux faces que le masque
  éclaire** (`TexelMask`, chargée avec le masque) : 3 056 faces sur 12 936 pour le drakkar (24 %), 2 379 sur 8 058 pour
  le sloop (30 %), mêmes cellules coupées et mêmes faces arrière sautées que le navire.
- Mesuré par `GhostShipGameTest` (CI, llvmpipe, même caméra, même place, original puis fantôme seul, sans seuil) :
  drakkar 8 133 quads par trame contre 6 602 pour la galère rouge (x 1,23), sloop 5 315 contre 4 151 (x 1,28) ;
  temps d'émission des sommets du mod 0,47 à 0,78 ms par trame contre 0,45 à 0,48 (drakkar, x 1,0 à 1,6) et 0,31 à
  0,62 contre 0,29 à 0,35 (sloop, x 1,0 à 1,9 : ses voiles et cordages animés sont émis face par face dans deux passes
  de plus), selon la variante (vanilla, Lithium, mods de décoration, Sodium) et le mode (solo, dédié).
- Effets : une poignée de particules vanilla par tick et par fantôme, côté client seulement, rien à plus de 32 blocs
  de la coque ni avec les particules « Minimales » ; rien côté serveur.
- Les autres navires sont dessinés comme avant ; la pose de chaque passe est construite par une seule fonction
  (`ShipRenderer.pose`), un petit enregistrement de ses entrées par navire et par trame.

## Serveur (1.49.0)

### Le banc (`ServerBenchGameTest`, joué avec `PerfGameTest` en solo et sur serveur dédié)

Sur un terrain à lui (x 24000), de nuit : dix caravanes (les dix modèles) côte à côte sur dix voies de chemin de terre,
la première conduite par le joueur (le cheval suit la route), deux vaches attachées derrière cinq d'entre elles, un
villageois à bord de quatre autres, les lanternes allumées (leur lumière posée au sol) ; à l'ouest, une place de
décorations du champ de bataille avec les engins de siège (18 posées, celles qui ont un modèle dans la version). Puis
deux fenêtres de 100 ticks, à l'arrêt et en roulant (0,15 bloc par tick, 35 blocs parcourus), chacune jouée deux fois
dans la même partie : avec les chemins d'avant 1.49.0 (`ServerPerf.legacy`, même résultat, plus de travail) et avec
ceux de 1.49.0. Le CI est lent et bruité (llvmpipe, machines partagées) : seules comptent les différences d'une même
partie et les compteurs du mod.

Les compteurs (`fr.medievalships.core.ServerPerf`, de simples additions, aucun effet sur le jeu) : temps et appels du
mouvement des caravanes, du suivi de route, de la vie, de la lumière des lanternes, du chargement (bêtes, passagers,
village), de l'itinéraire, du journal, des engins de siège et de la boucle des joueurs ; lectures du monde (sol sous
un point, boîtes testées, carte des routes) ; valeurs synchronisées changées côté serveur et paquets, entrées et octets
de métadonnées reçus par le client pour les caravanes ; `markDirty` des données des caravanes et des blocs (engins,
blocs nécro) ; blocs de lumière posés ou retirés. S'y ajoutent le MSPT, la mémoire allouée par le fil du serveur par
tick et le tick d'une caravane (`CaravanCollisions`).

### Avant / après (CI, 4 variantes x solo et dédié : médiane, puis plage des 8 mesures)

| Dix caravanes, la nuit         | À l'arrêt, avant | À l'arrêt, 1.49.0 | En roulant, avant | En roulant, 1.49.0 |
|--------------------------------|------------------|-------------------|-------------------|--------------------|
| MSPT (toute la partie)         | 3,77 ms (3,62–4,12) | 3,46 ms (2,85–3,92) | 5,14 ms (4,72–5,72) | **3,96 ms** (3,66–4,65) |
| Mémoire allouée (fil serveur)  | 800 Ko/tick (403–974) | 620 Ko/tick (290–702) | 1 415 Ko/tick (885–1 474) | **802 Ko/tick** (449–863) |
| Tick d'une caravane            | 154 µs (124–185) | 109 µs (89–140) | 288 µs (235–370) | **175 µs** (156–191) |
| Mouvement (les dix)            | 747 µs (608–947) | 417 µs (314–539) | 2 116 µs (1 588–2 323) | **978 µs** (843–1 121) |
| Suivi de route (la conduite)   | —                | —                 | 91 µs (70–151)    | **38 µs** (27–54)  |
| Boîtes testées dans le monde   | 0 / tick         | 0 / tick          | 386 / tick        | **30 / tick**      |
| Sol lu sous un point           | 90 / tick        | 50 / tick         | 150 / tick        | **100 / tick**     |

Gains par mesure : en roulant, MSPT −10 à −31 % (médiane −25 %), mémoire −41 à −49 %, tick d'une caravane −31 à
−49 %, mouvement −42 à −58 %, suivi de route −31 à −72 % ; à l'arrêt, MSPT −3 à −21 %, mémoire −15 à −30 %, tick
d'une caravane −15 à −39 %. Les navires du banc 1.29.0 ne changent pas (même code).
Le banc des caravanes de 1.45 (`CaravanPerfGameTest`, vanilla, solo, en roulant parmi vingt moutons, deux parties
différentes) le confirme : tick d'une caravane 215 µs en 1.48.1, 156 µs en 1.49.0, dont le mouvement 170 puis 94 µs.

### Ce qui a été optimisé (même résultat, prouvé)

- **Les boîtes de la caisse testées d'un coup** (`CaravanMotion.bodyFree149`) : chaque pose essayée demandait au monde
  chacune des 28 à 49 boîtes de la caisse (une requête de blocs, d'entités et d'accessoires chacune). Une seule requête
  sur la boîte qui les contient toutes (un cheveu plus grande) : la réponse du monde ne fait que grandir avec la boîte,
  donc une union libre veut dire chaque boîte libre ; si l'union touche quelque chose, les boîtes sont testées une à une
  comme avant. 386 boîtes par tick devenues 30 pour dix caravanes qui roulent ; test JUnit
  `CaravanMotionServer149Test` : poses, vitesses, arrêts et chocs identiques au bit près, tick après tick, sur les dix
  caravanes, parmi murs, poteaux et collines (153 628 boîtes demandées contre 11 940 en terrain dégagé).
- **Le sol déjà demandé dans le tick** (`CaravanTerrain.tickMemo149`) : la pose gardée est celle qui vient d'être
  essayée, la gravité redemandait donc le sol sous les quatre mêmes roues. Le terrain d'une caravane ne vit que le temps
  de son tick (rien ne change les blocs qu'il lit entre-temps) : la réponse est redonnée sans relire le monde (90 sols
  lus par tick devenus 50 à l'arrêt, 150 devenus 100 en roulant). Les deux listes de `ground()` sont gardées d'un appel
  à l'autre. Jamais pour un terrain gardé d'un tick à l'autre (la sonde de l'itinéraire).
- **La carte des routes du cheval** : l'éventail du suivi de route pose quelque 650 questions par tick pour une
  cinquantaine de colonnes ; la mémoire était une `HashMap<Long, Boolean>` (une clé et une valeur en boîte par
  question), c'est une table de clés primitives (mêmes colonnes lues, même ordre, mêmes réponses).

### Mesuré et laissé tel quel

- **Réseau** : les valeurs synchronisées des caravanes ne partent déjà que quand elles changent (le `DataTracker`
  vanilla compare) : 0,09 entrée par tick pour dix caravanes qui roulent (0,5 octet de métadonnées par tick), rien à
  l'arrêt. Les paquets reçus par le client (40 à 70 par tick à l'arrêt, 270 à 400 en roulant) sont ceux du vanilla :
  positions des caravanes, des vaches attachées, blocs de lumière posés et retirés.
- **Disque** : en roulant, environ 9 `markDirty` par tick sur les données des caravanes, presque tous par le registre
  des lumières des lanternes (un par lumière déplacée), un drapeau et rien d'autre : le fichier n'est écrit qu'à la
  sauvegarde automatique, une fois quelles que soient les demandes ; aucun bloc (engin, bloc nécro) marqué pendant le
  banc.
- **Lumière des lanternes** (190 à 390 µs par tick pour dix caravanes en roulant) : 8 à 9 blocs de lumière posés et
  autant retirés par tick, le coût est celui de `setBlockState` et du moteur de lumière vanilla ; rien à l'arrêt.
- **Chargement** (60 à 320 µs par tick pour les dix) : la navigation vanilla des bêtes attachées vers leur place ; la
  vie, l'itinéraire et le journal coûtent chacun de 4 à 85 µs par tick pour les dix (le plus souvent moins de 30), les engins de siège entre 5 et 50 µs pour
  trois (le plus souvent sous 15), la boucle des joueurs sous 3 µs.
