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

## Rendu (1.49.0)

_Équipe O2. Rien ne change à l'image ni aux réglages : chaque caméra du banc est capturée monde figé, dessinée comme en
1.49.0 puis comme en 1.48.1, et comparée pixel à pixel ; chaque optimisation garde une mesure avant / après dans le
même passage de la CI (llvmpipe), et ce qui ne gagnait rien au banc a été retiré._

### Le banc (`RenduPerfGameTest`, scénario `perf`)

- Joué à la fin de `PerfGameTest`, en solo puis sur serveur dédié, sur les quatre variantes de la CI (vanilla,
  Lithium, mods de décoration, Sodium). Huit caméras : les trois de 1.29.0 (marché, quai, pont du navire au lion,
  remesurées ici) et cinq sur une place à part (x 5600, z 600) où sont posées 29 décorations (nécromancie, jungle,
  bataille, dont les 5 engins de siège à l'animation en boucle), les 10 caravanes attelées et l'épave d'un galion :
  `caravanes`, `siege`, `engins` (les cinq engins), `decorations`, `epave`.
- Par caméra : les deux façons dessinées 2,5 s sans mesure (le JIT, les tronçons autour de la caméra), puis
  1.49.0, 1.48.1 (bascule de banc `Rendu149.legacy`), sans les rendus du mod (`RenderStats.skip`), 1.48.1 et 1.49.0
  encore : chaque façon est la moyenne de ses deux mesures (au plus 150 trames ou 4,5 s chacune), ce qui annule une
  dérive de la machine pendant la caméra. Mesures : temps CPU du fil de rendu (`ThreadMXBean` ; avec moins sans =
  **attribuable** au mod), quads écrits et quads sautés hors de la vue, meubles soumis et sautés, temps d'émission
  des sommets du mod, temps des caravanes, mémoire allouée par trame (attribuable), temps de trame. La CI plafonne la
  trame à 33,4 ms (30 images/s) : le temps de trame y dit peu, le CPU attribuable du fil de rendu est la mesure.
- Captures appariées, monde figé (`tick freeze`, horloge des caravanes `CaravanPerf.testTime`, particules minimales) :
  1.49.0, 1.48.1, puis 1.49.0 encore (le bruit : ce qui bouge sans aucune bascule) ; part des pixels qui diffèrent,
  part au-delà d'un arrondi (somme des écarts RVB > 48) et plus grand écart. Échec au-delà de 0,5 % de pixels hors
  arrondi. Fichiers `*_perf149_<caméra>_apres / _avant / _bruit.png` de la branche `test-results-<variante>-…`.
- Ligne `perf tests 1.49` : quads éprouvés un à un par trame, cellules et groupes rigides tout dedans, coupés ou
  tout dehors (compteurs de `RenderStats`, dernière mesure de 1.49.0).
- En solo, profil JFR du fil de rendu (exécution toutes les 2 ms ; allocations, le premier échantillon de chaque fil
  écarté : il porte tout ce que le fil avait alloué avant).
- Localement : `./gradlew runProductionClientGameTest -PgametestOnly=perf`.

### Ce qui a été optimisé

- **Quads hors de la vue non écrits** (`MeshEmitter`, `RenderCulling`, `ViewPlanes`) : les plans de la vue (gauche,
  droite, bas, haut, proche) sont tirés de la matrice de rendu complète de la trame (projection avec le balancement et
  la nausée, fournie par `WorldRendererMixin`). Une cellule du maillage cuit coupée par le bord de la vue voit chacun
  de ses quads éprouvé : un quad dont les quatre coins sont tous à plus de 0,25 bloc hors d'un même plan n'est pas
  écrit (la carte l'aurait découpé entier : aucun pixel ne peut en venir). Une cellule toute dans la vue n'éprouve
  rien ; une cellule toute dehors était déjà sautée. Les sommets écrits sont les mêmes floats qu'en 1.48.1 (mêmes
  expressions). Même chose pour un groupe rigide : sa boîte, passée après sa pose (`BbModel.MeshSink.runBounds`), dit
  s'il est tout dedans (rien à éprouver), tout dehors (rien d'écrit) ou coupé (chaque quad éprouvé). L'épreuve tient
  dans la boucle ordinaire de `MeshEmitter.mesh` : seuls les plans qui coupent la cellule ou le groupe
  (`ViewPlanes.cutMask`), et d'abord le premier coin du quad, déjà transformé pour être écrit ; les trois autres ne
  sont transformés pour l'épreuve que si ce coin est dehors (un quad que ce coin laisse en deçà d'un plan ne peut pas
  être hors de ce plan). Mesuré hors du jeu sur le galion presque tout dans la vue, l'épreuve des quads coûtait 11 %
  de son rendu quand elle transformait les quatre coins de chaque quad, 3 % ainsi. Seulement dans le monde, culling
  actif (jamais sous Iris/Oculus, jamais en main à la première personne). Les chevaux, leurs parures et les échelles
  restent comme en 1.48.1 : l'essai quad par quad y coûtait plus au banc qu'il ne rapportait.
- **Meubles hors du champ** (`ShipRenderer`, `TentBlockEntityRenderer`) : un bloc de mobilier (vanilla ou des mods de
  décoration) dont la boîte élargie (−1 à 2 blocs autour de sa case, plus la marge du culling) est hors de la vue n'est
  plus soumis. Sur le pont, variante décoration : 125 meubles soumis par trame au lieu de 247.
- **Groupes rigides des navires et des engins** (`ShipRenderer`, `NecroRenderer`) : les os animés des navires
  (rames, voiles, gouvernail, drapeaux, lanternes, portes, volets...) et des modèles à images clés (engins de siège,
  décorations) passent par les groupes rigides de 1.45.0, comme les caravanes : leurs quads, cuits une fois dans le
  repère de l'os, vont au maillage comme ceux d'une cellule statique au lieu d'être transformés un à un. Mêmes quads,
  même ordre (`ShipRigidGroupTest` : les 20 navires, toutes leurs animations, passe d'effets, os cachés ; les engins à
  chaque instant de chaque clip, pièce par pièce ; tous les autres modèles animés). Les coins ne diffèrent que d'un
  arrondi de float (au plus 8·10⁻⁶ bloc) : quelques pixels de bord de face (moins de 0,01 % de l'image) peuvent
  basculer d'une face à sa voisine.
- **Allocations par trame** : `BbModel.boneDelta` et `parentDelta` (accessoires des caravanes, armure et parures du
  cheval, neige, flèches, pièces portées des engins) calculaient à chaque appel la chaîne de l'os, ses matrices au
  repos et leur inverse, une douzaine de tableaux : la chaîne et l'inverse sont gardés par os, les matrices posées
  vont dans le brouillon de la pose ; seul le résultat est un tableau neuf, les mêmes floats bit à bit
  (`BoneDeltaTest`). `BbModel.renderBone` / `renderStatic` ne créent plus d'itérateur par os et par trame ;
  `Gangplank.State.of` et `CaravanGears.Reaction.of` ne recopient plus le tableau de leurs valeurs à chaque image.

### Avant / après (CI, llvmpipe, même passage : « 1.48.1 » = bascule `Rendu149.legacy`)

| Caméra (vanilla, solo) | CPU attribuable 1.48.1 → 1.49.0 | Quads écrits 1.48.1 → 1.49.0 | Émission du mod | Caravanes | Image : pixels qui diffèrent (plus grand écart) ; bruit |
|---|---|---|---|---|---|
| marché | 6,21 → 5,31 ms (−14 %) | 12 889 → 12 459 (−3 %) | 1,15 → 0,93 ms | – | 0,0000 % (0) ; 0,0000 % (0) |
| quai | 0,73 → 0,65 ms (−11 %) | 2 541 → 1 682 (−34 %) | 0,24 → 0,23 ms | – | 0,0000 % (0) ; 0,0000 % (0) |
| pont | 15,37 → 15,75 ms (+2 %) | 42 151 → 31 931 (−24 %) | 3,40 → 2,90 ms | – | 0,0022 % (580) ; 0,0000 % (0) |
| caravanes | 11,87 → 11,90 ms (+0 %) | 27 658 → 27 365 (−1 %) | 0,00 → 0,00 ms | 2,92 → 2,99 ms | 0,0000 % (0) ; 0,0000 % (0) |
| siège | 6,59 → 6,46 ms (−2 %) | 25 063 → 23 602 (−6 %) | 1,60 → 1,52 ms | – | 0,0000 % (0) ; 0,2413 % (2) |
| engins | 8,17 → 7,24 ms (−11 %) | 33 968 → 26 049 (−23 %) | 1,60 → 1,56 ms | 1,20 → 0,78 ms | 0,0000 % (0) ; 0,0000 % (0) |
| décorations | 8,54 → 8,84 ms (+4 %) | 20 868 → 20 665 (−1 %) | 0,52 → 0,49 ms | 1,85 → 1,93 ms | 0,4479 % (1) ; 0,3747 % (1) |
| épave | 5,01 → 5,15 ms (+3 %) | 17 738 → 17 622 (−1 %) | 1,03 → 1,03 ms | – | 0,0039 % (1) ; 0,0000 % (0) |

| CPU attribuable du fil de rendu, 1.48.1 → 1.49.0 | vanilla | Lithium | décoration | Sodium |
|---|---|---|---|---|
| pont, solo | 15,37 → 15,75 (+2 %) | 10,28 → 8,68 (−16 %) | 27,79 → 20,81 (−25 %) | 21,03 → 17,18 (−18 %) |
| engins, solo | 8,17 → 7,24 (−11 %) | 6,30 → 5,60 (−11 %) | 16,12 → 11,82 (−27 %) | 6,78 → 5,49 (−19 %) |
| caravanes, solo | 11,87 → 11,90 (+0 %) | 7,77 → 7,78 (+0 %) | 17,23 → 17,71 (+3 %) | 15,49 → 15,22 (−2 %) |
| décorations, solo | 8,54 → 8,84 (+4 %) | 7,14 → 6,98 (−2 %) | 13,68 → 14,30 (+5 %) | 12,71 → 12,35 (−3 %) |
| siège, solo | 6,59 → 6,46 (−2 %) | 5,80 → 5,39 (−7 %) | 13,37 → 11,97 (−10 %) | 4,49 → 4,13 (−8 %) |
| marché, solo | 6,21 → 5,31 (−14 %) | 2,84 → 3,56 (+25 %) | 10,09 → 9,93 (−2 %) | 6,89 → 6,85 (−1 %) |
| pont, dédié | 19,66 → 15,16 (−23 %) | 9,94 → 8,67 (−13 %) | 27,30 → 20,82 (−24 %) | 19,72 → 16,75 (−15 %) |
| engins, dédié | 9,36 → 8,23 (−12 %) | 6,88 → 6,00 (−13 %) | 12,17 → 10,96 (−10 %) | 6,71 → 5,41 (−19 %) |
| caravanes, dédié | 10,93 → 12,43 (+14 %) | 7,96 → 7,63 (−4 %) | 14,46 → 14,57 (+1 %) | 15,07 → 15,88 (+5 %) |
| décorations, dédié | 9,14 → 9,04 (−1 %) | 6,35 → 6,13 (−3 %) | 13,10 → 12,85 (−2 %) | 12,78 → 12,74 (−0 %) |
| siège, dédié | 6,82 → 6,80 (−0 %) | 5,73 → 5,42 (−5 %) | 10,58 → 10,30 (−3 %) | 4,58 → 4,22 (−8 %) |
| marché, dédié | 4,62 → 4,55 (−2 %) | 3,55 → 3,30 (−7 %) | 9,52 → 10,01 (+5 %) | 6,58 → 6,63 (+1 %) |

| Mémoire allouée par trame, attribuable (Mo) : 1.48.1 (branche de référence) → 1.49.0 | vanilla | Lithium | décoration | Sodium |
|---|---|---|---|---|
| caravanes, solo | 0,314 → 0,196 (−38 %) | 0,324 → 0,164 (−49 %) | 0,379 → 0,240 (−37 %) | 0,319 → 0,183 (−43 %) |
| décorations, solo | 0,311 → 0,165 (−47 %) | 0,313 → 0,165 (−47 %) | 0,323 → 0,178 (−45 %) | 0,316 → 0,162 (−49 %) |
| siège, solo | 0,062 → 0,049 (−21 %) | 0,057 → 0,054 (−5 %) | 0,062 → 0,061 (−2 %) | 0,056 → 0,048 (−14 %) |

| Rendu des caravanes (ms/trame, mesuré autour de leurs commandes), 1.48.1 → 1.49.0 | vanilla | Lithium | décoration | Sodium |
|---|---|---|---|---|
| caravanes, solo | 2,92 → 2,99 (+2 %) | 2,34 → 2,39 (+2 %) | 3,54 → 3,75 (+6 %) | 3,83 → 3,94 (+3 %) |
| engins, solo | 1,20 → 0,78 (−35 %) | 0,98 → 0,68 (−31 %) | 1,55 → 0,89 (−43 %) | 1,59 → 1,09 (−31 %) |
| décorations, solo | 1,85 → 1,93 (+4 %) | 1,47 → 1,50 (+2 %) | 2,48 → 2,48 (+0 %) | 2,22 → 2,38 (+7 %) |
| caravanes, dédié | 2,48 → 2,87 (+16 %) | 2,34 → 2,14 (−9 %) | 3,62 → 3,71 (+2 %) | 3,60 → 3,86 (+7 %) |
| engins, dédié | 1,24 → 0,83 (−33 %) | 0,91 → 0,60 (−34 %) | 1,47 → 0,96 (−35 %) | 1,36 → 0,88 (−35 %) |
| décorations, dédié | 1,85 → 1,86 (+1 %) | 1,36 → 1,38 (+1 %) | 2,22 → 2,26 (+2 %) | 2,14 → 2,36 (+10 %) |

_La bascule couvre les quads hors de la vue, les meubles hors du champ et les groupes rigides des navires et des
engins ; les allocations, sans bascule (le même code des deux côtés : la colonne « 1.48.1 » en profite déjà), se
comparent à la branche de référence `perf-149-base-o2` (1.48.1 avec le même banc), seule mesure qui ne dépende pas de
la vitesse de la machine. Le CPU d'une caméra varie de ±5 à 15 % d'un passage à l'autre, parfois dans un même passage
(pont vanilla solo : +2 % ici, −11 % au passage précédent, −13 à −25 % partout ailleurs ; marché Lithium solo :
+25 %) ; les écarts du marché, du siège, des caravanes et des décorations restent dans ce bruit. Les caravanes toutes
dans la vue coûtent 2 à 6 % de plus à rendre en solo (−9 à +16 % en dédié ; 0,05 à 0,2 ms par trame : la boîte de
chacun de leurs quelque 320 groupes rigides éprouvée à chaque trame, pour 300 quads sautés), les engins en partie
hors du champ 31 à 43 % de moins._

Ce que la vue fait éprouver (compteurs de la dernière mesure de 1.49.0) :

| Caméra (vanilla, solo, 1.49.0) | Quads éprouvés un à un | Cellules : dehors / dedans / coupées | Groupes rigides : dehors / dedans / coupés |
|---|---|---|---|
| marché | 1 897 | 25 / 352 / 72 | 0 / 0 / 0 |
| quai | 869 | 18 / 31 / 14 | 0 / 0 / 0 |
| pont | 13 185 | 531 / 516 / 149 | 75 / 40 / 18 |
| caravanes | 3 094 | 28 / 38 / 0 | 2 / 302 / 16 |
| siège | 2 292 | 12 / 440 / 81 | 3 / 13 / 1 |
| engins | 1 095 | 16 / 460 / 34 | 144 / 25 / 6 |
| décorations | 599 | 18 / 228 / 30 | 0 / 275 / 0 |
| épave | 320 | 1 / 260 / 5 | 0 / 0 / 0 |

### L'image

- Pixel à pixel, aux huit caméras, solo et dédié, quatre variantes : aucune caméra ne dépasse 0,01 % de pixels hors
  arrondi. Les quads hors de la vue, les meubles hors du champ et les allocations ne changent rien (mêmes sommets) ;
  les écarts d'une unité ou deux sur les décorations de nécromancie et les engins sont aussi dans le bruit (deux
  captures de 1.49.0 l'une après l'autre en montrent autant : textures animées, lueurs). Les groupes rigides font
  basculer quelques pixels isolés en bord de face : sur le pont, de 5 à une trentaine sur 410 000 selon la variante ;
  aux caméras du siège et des engins, 2 à 6 dans la variante décoration, aucun ailleurs (un pixel de bord peut passer
  du ciel à la coque, d'où un plus grand écart élevé).

### Mesuré et laissé tel quel

- Les chevaux des caravanes (`HorseRig.TransformSink`, quad par quad) : un cheval entier est presque toujours dans la
  vue, l'essai de chaque quad coûtait plus qu'il ne sautait ; laissé comme en 1.48.1. Le faire passer par le maillage
  (cellules et groupes rigides) demanderait de porter sa matrice de placement dans la pile, avec des normales
  transformées autrement : pas sans risque pour l'image.
- Un cache du mobilier par vaisseau (variante décoration, pont) : les meubles hors du champ ne sont plus soumis ;
  garder leurs sommets d'une trame à l'autre passerait par des tampons à nous au lieu de `submitBlock`, pour un gain
  que le banc ne justifie pas encore.
- Les sommets de la passerelle (`GangplankRenderer`, un `Vector3f` par sommet dans `vertex(entry, …)` de vanilla) :
  les calculer nous-mêmes changerait l'ordre des opérations de JOML, donc les floats.
- Une commande par pièce animée (épaves, engins) : chaque `submitCustom` copie la matrice (vanilla) ; les regrouper
  changerait la structure des rendus pour quelques centaines d'octets par trame.
- Les effets (particules des fantômes, de la montgolfière, du léviathan, des caravanes) : déjà bornés en distance et
  par le réglage des particules ; rien à gagner.
