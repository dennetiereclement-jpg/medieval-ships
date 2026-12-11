# Caravanes de voyage (1.42.0)

Dix caravanes personnelles tirées par un cheval, invoquées comme une monture. Chaque caravane est **une seule entité**
(`CaravanEntity`) qui dessine aussi son cheval : il n'y a jamais de cheval séparé, donc jamais de cheval abandonné.

| id | Nom |
|---|---|
| `royale` | Caravane royale |
| `guerrier` | Caravane du guerrier |
| `druide` | Caravane du druide |
| `arcanique` | Caravane arcanique |
| `ingenieur` | Caravane de l'ingénieur |
| `industrielle` | Caravane industrielle |
| `ruines` | Caravane des ruines |
| `corsaire` | Caravane du corsaire |
| `archimage` | Caravane de l'archimage |
| `chasseur_dragons` | Caravane du chasseur de dragons |

Types d'entité `medievalships:caravane_<id>`, objets d'invocation `medievalships:caravane_<id>` (onglet créatif
« Caravanes »). Aucune apparition naturelle ; `/summon` est désactivé pour ces entités (une caravane appartient toujours à
un joueur : passez par l'objet, `/caravane` ou l'API).

## Utilisation

- **Objet d'invocation** (non consommé, empilable par 1, vendable ou donnable comme n'importe quel objet) :
  - clic droit : invoque **votre** caravane devant vous, si la place est libre (caisse + cheval sur un sol praticable,
    ni mur, ni arbre, ni eau profonde) ; votre caravane précédente, quelle qu'elle soit, est renvoyée ;
  - Maj + clic droit : renvoie votre caravane.
- **Monter** : clic droit sur la caravane (ou sur le cheval). Le propriétaire prend la banquette du conducteur si elle est
  libre ; les autres joueurs autorisés prennent la première place libre à l'intérieur (4 places). Maj = descendre (vanilla).
- **Conduire** : seul le conducteur (banquette, place 0) dirige, avec ses touches de déplacement configurées (avant /
  arrière / gauche / droite : AZERTY comme QWERTY), **par paliers** (voir « Paliers de vitesse » ci-dessous). Le cheval
  mène, la caravane suit à l'attelage (articulation bornée à ±35°, train avant braqué). Accélération et freinage
  progressifs ; allures pas / trot / petit galop / galop selon la vitesse (0,26 bloc/tick au plus par défaut), recul
  lent. Monte les marches d'un bloc, les dalles et les pentes
  raisonnables ; ne saute pas, ne vole pas, ne casse rien, s'arrête au bord de l'eau profonde et de la lave, et contre les
  murs (la caisse ET le cheval). Sans conducteur, elle freine jusqu'à l'arrêt.
- **Renvoi** : les passagers sont posés à côté proprement, puis le cheval et la caravane disparaissent ensemble (petit
  nuage).

### Règles anti-duplication

- Invulnérable (seul `/kill` la supprime), ne lâche rien, ne se pousse pas, ignore les pistons et les portails.
- **Jamais sauvegardée** : ni dans le monde, ni avec le joueur. Elle n'existe que tant que son propriétaire est en ligne :
  propriétaire déconnecté = caravane renvoyée (ses passagers descendent d'abord) ; tronçon déchargé, arrêt ou redémarrage du
  serveur = caravane supprimée. L'objet d'invocation la refait apparaître.
- Une seule caravane par joueur (hors `/caravane test`).

### Paliers de vitesse (1.42.0)

| Palier | Vitesse par défaut | Allure du cheval |
|---|---|---|
| 0 arrêt | 0 | à l'arrêt (après une longue attente, il gratte le sol) |
| 1 lente | `slowSpeed` 0,09 bloc/tick | pas |
| 2 moyenne | `mediumSpeed` 0,17 | trot |
| 3 rapide | `maxSpeed` 0,26 | galop |
| recul | `reverseSpeed` 0,06 | recul lent |

- **Un appui** sur Avancer = palier suivant ; **un appui** sur Reculer = palier précédent. L'attelage garde son allure
  sans touche enfoncée. À l'arrêt, **maintenir** Reculer (6 ticks) fait reculer tant que la touche est tenue ; la
  relâcher (ou appuyer sur Avancer) arrête. Gauche / droite dirigent comme avant.
- Ce sont les vraies touches du joueur : chaque appui est verrouillé côté serveur dès que l'entrée arrive (mixin de
  `ServerPlayerEntity.setPlayerInput`), même un appui très bref relâché avant le tick suivant. Une touche déjà enfoncée
  en montant sur la banquette ne compte qu'une fois relâchée.
- Inertie : la vitesse va progressivement vers celle du palier (accélération et freinage du chariot chargé).
- Réglage `caravanes.gearMode` : `"paliers"` (défaut) ou `"maintenir"` (l'ancien comportement : Avancer tenu accélère,
  Reculer tenu freine puis recule ; le palier affiché suit alors la vitesse).
- **HUD** : trois fers à cheval discrets à droite de la barre d'action (conducteur seulement), allumés un à un du palier
  lent au rapide ; celui qui vient de s'allumer luit un instant ; une flèche en recul. Masqués avec F1 ou
  `gearHud: false`.
- Synchronisé : le palier, l'instant du dernier changement et sa réaction sont envoyés à tous les clients proches, qui
  voient et entendent la même chose.

### Réactions au changement de palier

- **Cocher** (vu par tous) : en accélérant, il relève les rênes puis les claque sur le dos du cheval (bras qui montent puis
  descendent, rênes qui ondulent), 0,8 s ; en ralentissant ou à l'arrêt, il tire les rênes vers lui, buste en arrière,
  0,75 s (plus fort pour l'arrêt) ; en recul, il tire et maintient tant que l'attelage recule. Les bras du joueur et les
  rênes dessinées suivent le même geste (`CaravanDriverGesture`).
- **Bulle de parole** au-dessus de sa tête, en texte du monde (style parchemin), visible des joueurs proches pendant 1,6 s
  (apparition, puis fondu) : une phrase tirée au hasard selon la transition, la même sur tous les clients, dans la langue
  de chacun (`medievalships.caravane.cocher.<vers1|vers2|vers3|ralentir|arret|recul>.<n>` des fichiers de langue). Le
  cocher lui-même ne la voit pas en vue à la première personne. `speechBubbles: false` la coupe.
- **Sons du cocher** (équipe des sons, `docs/SONS_VEHICULES.md`) joués par le code des caravanes, depuis sa bouche :
  vers le pas, claquement de langue ou bisou puis claquement des rênes ; vers le trot, rênes (parfois un claquement) ;
  vers le galop, rênes et sifflement ; ralentir, « hooo » ; arrêt, « hooo » et ébrouement ; recul, « hooo » ou claquement.
  Le claquement de langue, court et discret, est joué plus fort (×1,6).
- **Cheval** : réaction de l'encolure, de la tête, des oreilles et de la queue seulement, mêlée à l'allure par poids
  (allure × (1 − w) + réaction × w, w qui monte puis redescend en fondu) ; en attelage, jamais le corps ni les membres de
  l'animation de réaction : accélérer → `HeadToss` (vers le pas) ou `SpeedUp` ; de l'arrêt au galop → petit cabrage
  `Rear` à 30 % au plus, joué plus vite, si la place au-dessus de lui le permet (sinon comme une accélération) ;
  ralentir → `SlowDown` (poids 0,6 au plus au galop) ; arrêt → `HeadShake` ; attente prolongée à l'arrêt (8 s) →
  `Pawning` de temps en temps (encolure, tête et antérieur gauche). Un cheval sans ces animations relève ou secoue la
  tête (procédural, flexion de la tête sur l'encolure limitée à 5°). Sons : hennissement court au départ, ébrouement à
  l'arrêt, hennissement fâché au cabrage (`entity.horse.ambient`, `breathe`, `angry`, référencés).
- **Caravane** : à-coup amorti d'environ 0,8 s (caisse en arrière à l'accélération, en avant au freinage), brancards qui
  se tendent, bagages qui sursautent, lanternes lancées.

### Mouvement selon l'allure

- Suspension : douce au pas, rebond à chaque temps du trot, roulis et tangage au galop, en phase avec la foulée du cheval.
- Lanternes (os `lanterne_*` et pièces suspendues) : pendules amortis, laissés en arrière quand l'attelage accélère,
  lancés en avant au freinage, vers l'extérieur dans les virages, secoués par la route.
- Bagages qui tressautent au rythme de l'allure ; bannières et tissus qui battent plus vite avec la vitesse.
- Particules du bloc au sol (poussière, gravier, herbe, sable…) derrière les roues et sous les sabots aux paliers 2 et 3,
  éclaboussures dans une flaque peu profonde ; limitées (`particleChance`), coupées au-delà de `effectsDistance` ou avec
  `gaitParticles: false`.
- Pas des sabots : chaque pose de sabot de l'animation joue le son de pas du bloc sous **ce** sabot, à sa position (plus
  ferme au galop) ; ce sont les seuls pas (les profils de sons n'ont plus de couche de sabots). Grondement des roues et
  souffle du cheval selon l'allure : profils de l'équipe des sons.

## Malle, porte, routes et caméra (1.43.0)

### Malle de voyage

- **Une malle par propriétaire**, commune à ses dix caravanes (la caravane n'est jamais sauvegardée : la malle l'est, avec
  le monde, dans `data/medievalships_caravanes.dat`, chaque objet avec ses composants). Ce qu'on y range se retrouve après
  un renvoi, une nouvelle invocation (même d'une autre caravane), une déconnexion ou un redémarrage.
- **Ouvrir** : **Maj + clic droit** sur la caravane ou sur son cheval, à pied ; **touche Inventaire (E)** une fois assis
  dans la caravane (banquette ou place intérieure, comme le coffre d'un âne). Écran de coffre vanilla, titré
  « Malle — <nom de la caravane> » (en français dans toutes les langues depuis la 1.44.0), de `trunkRows` rangées (3 par défaut, soit 27 cases ;
  54 cases au plus). Avec l'objet d'invocation en main, Maj + clic droit renvoie la caravane comme avant.
- **Qui** : le propriétaire et les joueurs autorisés à monter (mêmes règles que pour monter : `caravanPassengers`, équipe,
  liste `/caravane autoriser`, `CaravanApi.PASSENGER_CHECK`). Les autres reçoivent « Vous n'êtes pas autorisé à ouvrir la
  malle de … ». Deux joueurs qui l'ouvrent en même temps voient **la même** malle, en direct.
- **Anti-duplication / anti-perte** : l'écran se ferme dès que la caravane est renvoyée ou supprimée, que le joueur
  s'éloigne à plus de 6 blocs de la caravane (sauf s'il est à bord) ou qu'il n'a plus le droit de monter ; la pile tenue
  au curseur à la fermeture retourne dans l'inventaire du joueur, sinon dans la malle : **rien n'est lâché au sol**.
  Chaque changement marque les données à sauvegarder. Si `trunkRows` est réduit, les cases plus loin qui contiennent
  encore quelque chose restent affichées jusqu'à ce qu'on les vide. Un objet illisible au chargement (mod retiré) est
  mis de côté tel quel dans le fichier et revient dans la malle quand il redevient lisible.
- Sons vanilla d'ouverture et de fermeture de tonneau à l'arrière de la caravane ; la porte arrière reste ouverte tant
  qu'un joueur a la malle ouverte.
- `caravanes.trunk: false` coupe la malle (la touche E à bord ouvre alors l'inventaire du joueur, comme d'habitude).

### Porte arrière animée

- Le descripteur déclare les battants (`doors`, voir « Descripteur ») ; le modèle les dessine dans des groupes `porte`
  ou `porte_<suffixe>`, enfants de `caisse`, pivot sur les gonds, fermés au repos (contrat des équipes de modèles). Le
  moteur ajoute `angle × ouverture` à la rotation de chaque battant. Un descripteur sans `doors`, ou un battant déclaré
  que le modèle n'a pas, ne fait rien (une ligne de journal pour le second).
- **Ouverte** (état décidé par le serveur, synchronisé) : tant qu'un joueur a la malle ouverte ; pendant 1,5 s quand un
  passager prend ou quitte une place intérieure (1 à 4) ; et, réglage `autoDoor` (vrai par défaut), quand la caravane est
  arrêtée et que son propriétaire, à pied, est à moins de 3 blocs de l'arrière.
- **Mouvement** : chaque client fait battre la porte en 0,5 s, poussée puis amortie jusqu'à sa butée, qu'elle frappe en
  0,32 s, petit rebond (8 % de la course) puis repos ; une caravane qui arrive en vue montre sa porte telle qu'elle est.
  Sons vanilla de porte en bois au début de l'ouverture et quand le battant frappe en se fermant (seulement si le
  descripteur a des battants).

### Routes et terrains

- La vitesse visée par le palier (et la vitesse maximale en mode « maintenir ») est multipliée selon le bloc sous les
  **quatre roues** et sous le **cheval** (ses sabots) : moyenne des roues et moyenne du cheval, moyennées. Une route
  (tag `medievalships:caravan_routes`) compte `roadSpeed` (1,2), un sol lent (tag `medievalships:caravan_lent`) compte
  `roughSpeed` (0,7), le reste 1. Le changement de vitesse passe par l'inertie de l'attelage (pas d'à-coup).
- `caravan_routes` (par défaut) : chemin (`dirt_path`), gravier, pavés et pavés moussus, pierre des abîmes taillée,
  briques de pierre (et moussues, fissurées, sculptées), briques et tuiles d'ardoise des abîmes, briques de tuf, de
  pierre noire polie, pierre lisse, andésite polie, briques, boue tassée et briques de boue, leurs dalles et escaliers,
  toutes les planches et dalles de bois (les ponts).
- `caravan_lent` (par défaut) : sables (`#minecraft:sand`), neige (bloc, neige poudreuse, couches de neige à partir de 3),
  boue, sable et terre des âmes, argile. Moins de 3 couches de neige : c'est le sol dessous qui compte.
- Fichiers : `data/medievalships/tags/block/caravan_routes.json` et `caravan_lent.json` (`"replace": false`) ; un
  datapack peut y ajouter des blocs (ou les remplacer avec son propre fichier `"replace": true`).
- **Signe discret** dans le HUD du conducteur, juste après les fers : un pavé gris sur une route, des ondulations de sable
  sur un sol lent, rien sur un sol ordinaire. Caché avec F1, réglage `terrainHud`.

### Caméra de pilotage

- La caméra de pilotage d'une caravane regarde **la route devant le cheval** depuis un angle de conducteur et cadre
  **la caravane de près** (sa caisse prend 16 à 20 % de la largeur de l'écran au zoom par défaut, champ de vision 70°,
  16:9, contre ≈ 11 % avec la caméra plongeante du début de 1.43.0). Elle est calculée à partir des boîtes du descripteur (`boxes`), de sa largeur
  (`dimensions`) et de la place du cheval (`horse_offset`) :
  - angle de 31° au-dessus de l'horizon (plafond 32°, au lieu de 26,6° pour les navires) ;
  - la route, un point au sol à 8 blocs devant le museau du cheval, passe au-dessus du bord avant du toit (marge 0,15
    pour les bagages et faîtages, plus 0,1) au zoom par défaut et à tous les zooms plus éloignés ; en zoomant plus près
    que le défaut, le toit peut la cacher ;
  - toute la caisse (roues jusqu'au sol, lanternes comprises) est dans le cadre, depuis la plus courte distance qui
    respecte aussi la route : le centre visé est au-dessus du milieu de la caisse, à la hauteur qui donne cette distance ;
  - la tête du cheval est dans le cadre mais, en ligne droite, derrière le toit : voir un cheval par-dessus un toit de
    4,6 blocs demanderait une caméra presque à la verticale (≈ 58°). On la voit dans les virages et en orbite (clic
    gauche maintenu).

  | Caravanes | Angle | Distance au centre visé | Largeur de la caisse à l'écran |
  |---|---|---|---|
  | royale, guerrier, druide, arcanique, ingénieur | 31° | 9,3 | 18 % |
  | industrielle | 31° | 8,4 | 16 % |
  | ruines | 31° | 7,7 | 19 % |
  | corsaire | 31° | 8,3 | 17 % |
  | archimage | 31° | 7,5 | 20 % |
  | chasseur de dragons | 31° | 8,4 | 16 % |

  Plus près, il faudrait soit couper le bas de la caisse (roues, marchepied) au bord de l'écran, soit renoncer à voir la
  route par-dessus le toit, soit monter au-delà de 32° : la route par-dessus un toit de 4,6 blocs impose une caméra
  au moins ≈ 4,5 blocs derrière l'arrière et ≈ 9,6 blocs au-dessus du sol.
  La molette, l'orbite et les réglages `pilotCamera` (`distanceScale`, `heightScale`, `zoomMin`, `zoomMax`)
  s'appliquent comme avant. La caméra des navires ne change pas.
- `camera_focus` du descripteur ne sert plus qu'à son décalage latéral (x) ; y et z sont calculés.

## Suivi des routes et éperons (1.44.0)

### Suivi des routes

- Sur une **route** (tag `medievalships:caravan_routes`, voir « Routes et terrains »), sans gauche ni droite tenue, le
  cheval **suit la route tout seul**, comme un cheval de selle sur un chemin : il suffit de régler l'allure.
- À chaque tick, le serveur balaie un éventail de directions (±75° autour du cap du cheval, tous les 2,5°) et compte, de
  3 à 10 blocs devant les sabots avant, les points (tous les 0,5 bloc) qui tombent sur la route, à la hauteur des sabots
  ±1 (bloc de route sous un bloc non plein) ; un point de chaque côté (±1 bloc) compte pour un quart, pour viser le milieu
  d'une route large. La direction retenue garde le plus de route sous le cheval (à 12 % près) en restant **la plus
  proche du cap actuel** : tout droit aux carrefours, la branche la plus douce dans un virage ; à égalité (un T), le côté
  vers lequel il penchait déjà (la droite s'il arrive parfaitement droit).
- Le cheval tourne vers ce point par une **poursuite douce** (visée à 8 blocs), avec **le même braquage borné que le
  joueur** (pas plus de tours par tick que la direction à la main) ; un virage trop serré pour l'allure fait ralentir
  l'attelage (jusqu'à 60 % de la vitesse visée) le temps de le prendre, puis il repart.
- **Gauche ou droite** reprend la main aussitôt ; le suivi revient **0,5 s** (10 ticks) après les avoir relâchées.
- Hors route : rien ne change. Le suivi ne commence que sur la route (sabots avant, ou un peu derrière) et continue
  tant que la route est à moins de 2 blocs (pour ne pas lâcher dans un virage) ; au bout de la route (moins de 4 points
  devant), le cheval va tout droit.
- HUD : sur le signe « route » à côté des fers, deux chevrons clairs **montent le long du pavé** tant que le cheval suit
  la route (synchronisé, donc aussi sur serveur dédié). Réglage serveur `followRoads` (vrai par défaut).
- Limite : en plein élan d'un éperon (≈ 0,42 bloc/tick), un virage à angle droit sur une route de 1 à 3 blocs est pris
  large (l'attelage ne tourne pas plus vite qu'à la main) ; au galop ordinaire, il est tenu sur une route de 3 blocs.

### Éperons

- Au **palier 3** (galop), la vraie touche **Sprint** (Ctrl gauche par défaut) donne un coup d'éperons : **+35 % de
  vitesse pendant 2,5 s** (`spurBoost`, `spurSeconds`), atteints vite (accélération triplée pendant l'élan), puis retour
  au galop par l'inertie de l'attelage. Sous le galop, Sprint ne fait rien. Même chose en mode `paliers` et en mode
  `maintenir` (avancer tenu au galop).
- **4 éperons** (`spurs`, 0–8 ; 0 coupe la fonction), qui reviennent **un par un** (≈ 6 s chacun, `spurRecharge`),
  jamais pendant un élan. Deux coups à moins de 8 ticks ne comptent qu'une fois.
- Plus d'éperon : le cheval **refuse** — il secoue la tête, hennit de colère et perd un peu de vitesse (85 % pendant
  1 s).
- Vu par tous les clients proches (données synchronisées) : le cocher donne deux coups de talons (jambes) en se
  penchant, avec un coup de rênes ; le cheval réagit plus fort qu'à un changement de palier (`SpeedUp` ou `HeadToss`,
  secousse de la caisse, poussière sous les sabots) ; sons vanilla : rênes, `entity.horse.gallop`, souffle
  (`entity.horse.breathe`) ; au refus, `HeadShake`, `entity.horse.angry` puis un ébrouement.
- HUD : sous les fers, une rangée de **molettes** (7 × 7 px) : pleines quand elles sont prêtes, en creux quand elles
  sont dépensées, celle qui revient se remplit par le bas ; celle qu'on vient de dépenser jette un éclat, les creuses
  clignotent en rouge au refus ; atténuées sous le galop. Cachées avec F1 (et avec `gearHud`).
- Avec le Sprint « bascule » (option d'accessibilité), un coup d'éperons demande deux appuis (l'appui qui relâche la
  bascule ne compte pas).

## Caisse solide, caméra à la souris, tangage (1.44.0)

### Caisse solide

- La caravane est **solide** : on ne traverse plus ni la caisse ni le cheval. Les collisions passent par le même chemin
  que les coques des navires (`ShipCollisions`, crochets `Entity.adjustMovementForCollisions` /
  `findCollisionsForMovement`, et le chemin de Lithium) : `CaravanCollisions` y ajoute les boîtes de la caravane.
- **Boîtes** : celles du descripteur (`boxes`), tournées avec le cap de la caisse, plus deux pour le cheval : le corps
  (0,9 de large, 1,75 de haut, de 1,05 derrière à 1,15 devant son centre) et la tête et l'encolure (0,6 de large, de 1,45
  à 2,7 de haut, jusqu'à 1,9 devant). Celles du cheval suivent l'attelage (virages) et la hauteur du cheval en pente.
  Comme pour les coques, chaque boîte tournée est couverte de cellules de 0,5 bloc alignées sur le monde.
- Les collisions restent **à plat**, comme celles des navires : la suspension et le tangage de la caisse sont dessinés
  seulement (le toit reste à la hauteur du descripteur).
- **Qui bute** : tout ce qui se déplace par le mouvement de Minecraft (joueurs, animaux et monstres, objets au sol,
  orbes d'expérience…). Jamais : le conducteur et les passagers de cette caravane (ni rien de ce qu'ils
  montent), les navires et les autres caravanes, une entité sans collision (spectateur…). Les **flèches et autres
  projectiles** n'utilisent pas ce chemin : elles traversent toujours la caisse (non traité en 1.44.0).
- **Sur le toit** : on y marche comme sur le pont d'un navire et on est **emporté** quand elle roule ou tourne (même
  décalage, même angle). Le client déplace son propre joueur ; le serveur déplace les animaux et les objets. Le serveur
  ne prend pas pour un vol le joueur debout sur un toit (compteur anti-vol remis à zéro, comme sur un pont).
- **Poussée** : une caravane qui roule écarte de son chemin qui s'y trouve (joueur à pied, animal, objet) : hors de la
  boîte, et un peu de côté (0,14 par tick) quand on est droit devant, du côté où l'on se tient ; au plus 0,6 par tick ;
  un peu enfoncé sous le dessus d'une boîte (0,55 au plus), on est remonté dessus. Jamais à travers : quelqu'un d'arrêté
  contre le flanc d'une caravane qui passe en est écarté sur le côté, jamais traîné.
- **Monter et descendre** : le clic droit et Maj marchent comme avant ; une place de descente dans la caisse ou contre
  le cheval est sautée (place suivante), on est posé **à côté**, jamais dedans.
- **Joueurs côté serveur** : leur collision est faite par leur client (le serveur ne les arrête pas lui-même, comme
  sur les navires), pour éviter les retours en arrière « moved wrongly ».
- **Coût** : rien sans caravane chargée ou avec `solid` à `false` ; sinon une recherche ne regarde que les caravanes du
  monde dont la boîte (+ 0,2) touche la zone du mouvement (liste par monde, sans parcourir les entités). Compteurs
  `CaravanCollisions.stats` (recherches, boîtes, poussées, portés), séparés de ceux des navires.

### Caméra à la souris

- En conduisant une caravane, **la souris seule fait tourner la caméra** autour d'elle, à gauche et à droite (tout
  autour) et en hauteur (de −8° à 85°), **sans tenir le clic** : le clic gauche garde son action (frapper, utiliser…).
  Ni le joueur ni la caravane ne tournent ; on dirige toujours avec les touches gauche et droite.
- L'angle choisi est **relatif au cap** : il suit la caravane dans ses virages. À l'arrêt, la caméra reste où on l'a
  laissée.
- Quand elle **roule** sans qu'on touche la souris pendant `cameraRecenterSeconds` (4 s par défaut, 0 = jamais), la
  caméra revient **progressivement** derrière elle, par le plus court ; bouger la souris relance l'attente.
- La vue par défaut, la molette (zoom), F5 et les autres réglages `pilotCamera` ne changent pas.
- `pilotCamera.mouseOrbitCaravans` (`true` par défaut) : `false` rend le comportement de 1.43.0 (clic maintenu).
  `pilotCamera.mouseOrbitShips` (`false` par défaut) : la même caméra à la souris à la barre d'un navire ; à `false`, les
  navires gardent le clic maintenu et leur retour après `returnDelaySeconds`.

### Tangage

- La caisse (os `caisse`) roule et tangue **environ 1,8 fois plus** à chaque allure (`swayScale`, 1 = comme en 1.43.0) :
  au pas, un léger balancement ; au trot, rebond et roulis ; au galop, roulis et tangage francs (2 à 4°), avec un peu de
  lacet au-delà de 1. À l'arrêt, rien ne bouge.
- Lanternes et bagages plus vivants : frémissement des lanternes × `swayScale`, sautillement des bagages × √`swayScale`,
  balancement des pièces suspendues × `swayScale` (jamais moins qu'en 1.43.0).
- La **caméra ne tremble pas** : elle suit la caravane (sa position et son cap), pas la caisse dessinée.

## Sifflet, robe du cheval et pluie (1.44.0)

### Sifflet : appeler sa caravane

- **Touche « Appeler ma caravane »** (catégorie « Medieval Ships » des Contrôles, **H** par défaut, modifiable). Le
  joueur siffle : un sifflement court et clair (synthèse maison, cinq variantes), entendu des joueurs proches (jusqu'à
  ~48 blocs) ; tous entendent la même variante.
- Si sa caravane est **invoquée**, **sans conducteur**, à **64 blocs au plus** (`whistleRange`, mesurés depuis le
  poitrail du cheval) et **dans la même dimension**, elle vient à lui **au trot, en ligne droite** (elle ne contourne
  rien), ralentit dans les 6 derniers blocs et **s'arrête à environ 4 blocs**. Le cheval hennit à l'arrivée. Mesuré en
  jeu (test) : appelée à 20 blocs, elle arrive en 6,8 s (136 ticks, trot à 0,17 bloc/tick, aucun écart latéral) et
  s'arrête à 3,9 blocs du joueur.
- Bloquée par un mur ou par l'eau profonde en chemin : elle s'arrête, le joueur lit « Votre caravane est bloquée. » dans
  sa barre d'action. S'il s'éloigne au-delà de la portée pendant qu'elle vient : « Votre caravane est trop loin. ».
- Sinon, barre d'action : « Votre caravane est trop loin. », « Vous n'avez pas de caravane invoquée. », « Votre caravane
  est déjà là. », « Vous êtes déjà à bord de votre caravane. ». **Jamais d'invocation** par le sifflet : seul l'objet
  invoque.
- Trois secondes entre deux sifflets (plus tôt : ignoré). Le paquet client → serveur ne contient rien : le serveur
  vérifie tout (joueur vivant, pas spectateur, délai, propriétaire, distance, dimension). Un conducteur qui prend les
  rênes interrompt l'appel.
- `whistle: false` : la touche ne fait que siffler (la caravane ne vient plus).

### Robe du cheval

Chaque propriétaire choisit la robe de son cheval : **`/caravane robe <robe> [marques]`** (tout joueur, pour lui-même,
avec autocomplétion ; `/caravane robe` seul affiche son choix ; `defaut` = la robe propre à chaque caravane). Le choix est
sauvegardé avec le monde (`data/medievalships_caravanes.dat`), appliqué tout de suite à sa caravane sortie (synchronisé
à tous les clients proches) et à toutes celles qu'il invoquera.

| Robe | Cheval externe (lu à l'exécution, jamais copié) | Cheval de secours du mod | Cheval provisoire intégré (vanilla) |
|---|---|---|---|
| `bai` | `5_v_brown` | `caravane_cheval_bai.png` | `horse_brown` |
| `bai_fonce` | `5_v_brown` | `caravane_cheval_bai_fonce.png` | `horse_darkbrown` |
| `blanc` | `1_v_white` | `caravane_cheval_blanc.png` | `horse_white` |
| `noir` | `3_v_black` | `caravane_cheval_noir.png` | `horse_black` |
| `alezan` | `4_v_chestnut` | `caravane_cheval_alezan.png` | `horse_chestnut` |
| `gris` (gris pommelé) | `2_v_gray` | `caravane_cheval_gris.png` | `horse_gray` |
| `isabelle` | `7_v_buckskin` | `caravane_cheval_isabelle.png` | `horse_creamy` |
| `rouan` | `6_v_roan` | `caravane_cheval_rouan.png` | `horse_darkbrown` |
| `pie` | `8_v_paint` | `caravane_cheval_pie.png` (1.44.0) | `horse_brown` + plages blanches |
| `palomino` | `9_v_palomino` | `caravane_cheval_palomino.png` (1.44.0) | `horse_creamy` |

Marques (par-dessus la robe) : `aucune`, `balzanes` (balzanes et liste), `plages` (plages blanches), `neige` (taches
blanches), `mouchete` (taches sombres). Sur le cheval de secours : nos calques `caravane_cheval_marques_<marques>.png`
(générés par `tools/caravanes_chevaux/robes_144.py`, dans le patron UV du cheval) ; sur le cheval provisoire : les
calques vanilla `horse_markings_*` référencés ; **le cheval externe n'a pas de marques** (ses robes ont les leurs
peintes). Les chemins sont dans `caravanes/chevaux.json` → `robes_au_choix` (`externe`, `secours`, `marques_secours`) ;
une robe absente laisse la robe propre de la caravane. API : `CaravanApi.coat`, `setCoat`, `coats`, `markings`.

### Pluie sur la bâche, gouttes au bord du toit

- Un passager **assis à l'intérieur** (places 1 à 4) entend, quand il pleut sur la caravane (pas sous la neige ni sous
  un toit), une **boucle douce de pluie qui tambourine sur la bâche** (synthèse maison), plus forte par orage, qui monte
  et s'éteint en douceur (catégorie « Météo » du son).
- Les joueurs proches (dans `effectsDistance`) voient **quelques gouttes tomber du bord du toit** (les avant-toits sont
  trouvés dans les boîtes du descripteur : la boîte la plus large au-dessus de 1,5 bloc), discrètes, selon
  `particleChance`.
- **À signaler** : aucun des dix modèles n'a d'élément `lit*` (ni os `lit*`) ; la lanterne intérieure n'allume donc
  rien la nuit (les halos des pièces rapportées allumées, eux, marchent). À ajouter côté modèles si voulu.

### Sifflotements et paroles du cocher

- Pendant un trajet (conducteur à bord, attelage en mouvement depuis **20 s** au moins), de temps en temps (tous les
  `chatterMinSeconds`–`chatterMaxSeconds`, 40–120 s par défaut, tiré au hasard), le cocher :
  - **sifflote un air** : six airs originaux composés pour le mod (gigue et petite danse en ré dorien, marche en
    mixolydien, air lent en éolien, air insouciant sur la gamme pentatonique, valse), 6 à 9 s chacun, chacun sifflé de
    trois façons ; sifflement humain synthétisé (léger vibrato sur les notes longues, souffle, attaques à la langue,
    liaisons glissées, petite inspiration dans les silences), joué depuis sa bouche et qui suit la caravane, entendu
    jusqu'à ~24 blocs ; quelques **notes ♪** (particules) montent de lui ;
  - ou **parle à son cheval** : un petit claquement de langue ou un bisou, puis sa phrase dans la **bulle** (la même
    que celles des paliers), tirée parmi **18 phrases** (« Tout doux, mon beau… », « On arrive bientôt. »,
    « Brave bête ! », « Regarde-moi cette route… », « Ce soir, avoine pour toi. »…). Le cheval **répond parfois** :
    oreilles qui pivotent vers lui, ébrouement (tête secouée), hennissement doux (tête relevée).
- Jamais deux à la fois ; jamais pendant un changement de palier (l'air s'arrête net, le cocher annonce son palier), un
  appel au sifflet ou juste après un sifflet du joueur. Le serveur tire l'air ou la phrase : **tous les joueurs voient
  et entendent la même chose**. Pour une pointe d'éperon (autre équipe), il suffit d'appeler
  `CaravanEntity.hushChatter(ticks)`.
- API : `CaravanApi.driverChatter(caravane, air, index)` déclenche un air ou une phrase tout de suite.

### Dialogues en français dans toutes les langues

Les **dialogues des caravanes sont en français quelle que soit la langue du jeu** : phrases du cocher (paliers et
paroles au cheval), messages du sifflet et de la robe, messages de la malle et son titre (« Malle — Caravane royale »),
nom de la touche et sous-titres des sons des caravanes et du cocher. Les clés de traduction ne changent pas ; dans
`en_us.json`, leurs valeurs sont le texte français (un pack de ressources peut toujours les traduire). Les noms des
objets et des caravanes dans l'inventaire restent traduits.

### Réglages 1.44.0 (`server.caravanes`)

| Clé | Lu par | Défaut | Effet (bornes) |
|---|---|---|---|
| `whistle` | serveur | `true` | La touche « Appeler ma caravane » fait venir la caravane (`false` : il ne fait que siffler). |
| `whistleRange` | serveur | `64` | Portée de l'appel, en blocs depuis le cheval (8–128). |
| `rainCanvas` | client | `true` | Pluie sur la bâche entendue de l'intérieur. |
| `roofDrips` | client | `true` | Gouttes au bord du toit sous la pluie. |
| `driverWhistles` | serveur | `true` | Le cocher sifflote des airs en route. |
| `driverTalks` | serveur | `true` | Le cocher parle à son cheval en route. |
| `chatterMinSeconds`, `chatterMaxSeconds` | serveur | `40`, `120` | Temps entre deux airs ou phrases (10–600 ; le maximum jamais sous le minimum, 900 au plus). |

| Commande | Effet |
|---|---|
| `/caravane robe` | Affiche la robe choisie pour votre cheval (tout joueur). |
| `/caravane robe <robe> [marques]` | Choisit la robe et les marques de votre cheval (`defaut` : celle de chaque caravane). |

| API (`CaravanApi`) | Effet |
|---|---|
| `whistle(joueur)` | Le joueur siffle comme avec la touche (délai, message) ; `null` s'il ne peut pas encore. |
| `call(joueur)` | La réponse de sa caravane sans sifflet ni message : `COMING`, `TOO_FAR`, `NONE`, `ABOARD`, `ALREADY_HERE`, `DISABLED`. |
| `coat(serveur, propriétaire)` / `setCoat(serveur, propriétaire, robe, marques)` | Lit / change la robe (`"noir/balzanes"`, `""` : par défaut). |
| `coats()`, `markings()` | Les mots acceptés. |
| `driverChatter(caravane, air, index)` | Le cocher sifflote ou parle tout de suite. |

Sons créés (synthèse maison, `tools/audio/vehicle_sounds.py`, docs/SONS_VEHICULES.md) : `vehicle.caravan.whistle_call`
(5 variantes), `vehicle.caravan.rain_canvas_loop` (3 boucles), `vehicle.driver.tune_1` à `tune_6` (3 variantes chacun).
Le hennissement d'arrivée et les réponses du cheval sont les sons vanilla référencés.

## Optimisation (1.45.0)

### Faces retirées (contrat avec les générateurs)

- Le chargeur des modèles (`BbModel`) ne dessine **ni** une face **absente** de `faces`, **ni** une face
  `"texture": null` : les deux retirent la face.
- Ce qui les distingue (1.45.0) : la face **opposée** du même cube.
  - `"texture": null` (ce qu'écrit Blockbench pour une face sans texture) : la face opposée devient **double face**
    (jamais sautée vue de dos), puisqu'on peut regarder par le trou. C'est voulu pour les plans et les panneaux ouverts.
  - Face **absente** (la clé n'est pas dans `faces`) : c'est une face **cachée** (coplanaire collée ou enfouie dans un
    autre élément opaque). La face opposée reste **simple** : elle est sautée quand on la voit de dos, comme toute face
    dont le cube a la face opposée.
- Donc, dans les deux modèles (complet et `_lod`) :
  - **face cachée retirée : supprimer sa clé** de `faces` ;
  - ouverture voulue : `"texture": null`.
- Jusqu'en 1.44, `caravlib.py` et `carlib_b.py` écrivent `{"uv": [0, 0, 0, 0], "texture": null}` pour les deux cas (une
  face `culled` comme une face `None` voulue). Ces faces cachées rendent leur face opposée double face, soit environ
  700 faces par caravane jamais sautées de dos. Il suffit d'écrire la face absente pour les `culled`.
- Aucun modèle du dépôt n'avait de face absente : rien ne change pour les navires, tentes et décors.

### Intérieur, niveau de détail (contrat avec les modèles)

- **Groupe `interieur`** (enfant de `caisse` ; tout groupe nommé `interieur` ou `interieur_…`, sans tenir compte de la
  casse) et pièces rapportées `"interior": true` : pas dessinés quand la caméra est hors de la caisse **et** la porte
  fermée. Dessinés dès que la porte s'entrouvre (ouverture ≥ 0,02) ou que la caméra est dans la caisse (la boîte
  englobante des `boxes` du descripteur, plus 0,5 bloc tout autour). Réglage `interiorCulling` (vrai par défaut).
  Sans groupe `interieur` ni pièce `interior` : rien ne change.
- Ce qui se voit **de dehors porte fermée** (par une fenêtre, une bâche ouverte, l'avant ouvert) ne va **pas** dans
  `interieur` : il disparaîtrait.
- **Niveau de détail** : `models/entity/caravane_<id>_lod.bbmodel` est lu s'il existe ; sinon, le modèle complet sert à
  toutes les distances. Même repère, mêmes textures dans le même ordre, mêmes noms d'os animés (roues, `train_avant`,
  `brancards`, `caisse`, portes…). Un `_lod` à qui manque un os animé ou une porte du modèle complet est ignoré, avec
  une ligne de journal. Il est dessiné au-delà de `lodDistance` (28 blocs par défaut, 0 = jamais), avec une bande de
  ±1 bloc où chaque caravane garde le modèle qu'elle a (pas de va-et-vient à la limite).
- Le passage d'un modèle à l'autre est **net**, pas un fondu : un fondu demanderait de dessiner les deux modèles en
  transparence. Il ne se voit pas si le `_lod` garde la silhouette du modèle complet (mêmes volumes, mêmes couleurs) et
  ne retire que les détails fins.

### Ce que fait le code (1.45.0)

- **Caisse cuite une fois** (`BbModel.rigidGroups`, activé pour les caravanes seulement). Le procédé anime `caisse`, donc
  tout ce qu'elle porte (4 000 à 5 000 faces) était transformé face par face à chaque image. Désormais chaque os animé
  et les os qu'il porte sans animation propre forment un **groupe rigide** : leurs faces sont calculées une fois dans son
  repère, puis envoyées en séries avec sa seule matrice, comme les parties fixes des navires. Ce sont les mêmes faces,
  dans le même ordre (vérifié par un test sur les dix modèles et plusieurs poses).
  - Repli, face par face comme avant : un os porté qu'un code bouge à la main, une transformation miroir ou écrasée, un
    rendu « solo ».
- **Intérieur** : voir le contrat ci-dessus. Les lumières d'une pièce `interior` (halo, scintillement, étincelles)
  restent ; seul son bloc n'est pas dessiné.
- **Niveau de détail** : voir le contrat ci-dessus.
- **Pièces rapportées** : celles qui sortent du champ de la caméra ne sont pas envoyées (la marge d'un bloc de
  `RenderCulling`, chaque maillon de chaîne testé à part). Au-delà de `lodDistance`, les petites pièces (`scale` ≤ 0,5)
  sans lumière ne sont plus dessinées.
- **Serveur** :
  - Les 30 à 50 boîtes d'une caravane sont faites une fois par pose (`CaravanHull.Solid`). Chaque boîte garde son
    empreinte au sol et ses petites boîtes de collision, calculées à la première demande au lieu de l'être à chaque
    mouvement de chaque mob voisin (mêmes boîtes, même ordre : test).
  - Une boîte trop loin du corps qui bouge est sautée d'emblée dans les poussées.
  - Les boîtes du toit (pour emporter qui est dessus) sont faites une fois par tick, et non une fois par entité.
- **Interrupteurs de mesure** (code, pas des réglages) : `CaravanPerf.legacy` (dessin exact de 1.44.0) et
  `CaravanHull.cached` (boîtes de 1.44.0). Le test en jeu mesure ainsi les deux façons dans la même partie.

### Réglages 1.45.0 (`server.caravanes`)

| Clé | Lu par | Défaut | Effet (bornes) |
|---|---|---|---|
| `lodDistance` | client | `28` | Au-delà, le modèle `_lod` s'il existe, sans les petites pièces sans lumière (0–256 ; 0 = jamais). |
| `interiorCulling` | client | `true` | Intérieur (`interieur`, pièces `interior`) non dessiné porte fermée vu de dehors. |

### Mesures (1.45.0)

Test en jeu `CaravanPerfGameTest` (scénario `caravanes`), CI de la branche 1.45.0, quatre jobs (vanilla, sodium, lithium,
décor). Dix caravanes en ligne, animations figées. Le dessin de 1.44.0 (`CaravanPerf.legacy`) et celui de 1.45.0 sont
mesurés dans la même partie, l'un après l'autre, sur la même vue. Les machines de CI varient d'un job à l'autre : on
compare les deux colonnes d'un même job, pas les jobs entre eux.

**Client : temps du fil de rendu passé sur les dix caravanes** (ms par image, moyenne puis 95e centile), 1.44.0 → 1.45.0.

| Vue | vanilla | sodium | lithium | décor |
|---|---|---|---|---|
| 13 blocs, jour | 5,3 → 3,0 (7,1 → 3,4) | 5,2 → 2,9 (6,3 → 3,1) | 6,5 → 3,7 (8,0 → 4,0) | 6,4 → 3,7 (8,1 → 4,3) |
| 13 blocs, nuit | 5,3 → 2,9 (6,6 → 3,3) | 5,2 → 3,0 (6,2 → 3,6) | 6,2 → 3,5 (7,4 → 4,1) | 6,1 → 3,7 (6,5 → 4,4) |
| 40 blocs, jour | 4,9 → 2,6 (6,0 → 2,7) | 5,2 → 2,7 (6,7 → 2,8) | 5,8 → 3,3 (7,1 → 3,9) | 6,0 → 3,3 (7,3 → 3,7) |
| 40 blocs, nuit | 4,8 → 2,6 (5,0 → 2,7) | 4,9 → 2,7 (5,2 → 2,8) | 5,6 → 3,3 (6,1 → 4,1) | 5,8 → 3,3 (6,1 → 3,5) |

- Soit **40 à 48 % de temps en moins** en moyenne, 32 à 58 % au 95e centile. L'essentiel vient de la caisse cuite une
  fois.
- **Faces envoyées** : environ 30 000 à 13 blocs et 29 650 à 40 blocs, **les mêmes** avant et après. Les modèles
  actuels n'ont ni face absente, ni groupe `interieur`, ni `_lod` : ces gains-là viendront avec les modèles qui les
  ont.
- **Pièces rapportées dessinées** : 147 → 146 à 13 blocs (une hors champ), 147 → 83 à 40 blocs (petites pièces sans
  lumière).
- **Image** : à 13 blocs, 0,14 à 0,24 % des pixels diffèrent entre les deux dessins. C'est le même ordre que l'écart
  entre deux captures du même dessin (environ 0,19 %, mesuré sur une passe précédente). Le test exige moins de 0,5 %.
  Porte ouverte vue de l'arrière et assis dans la caisse porte fermée : **0,000 %**.
- **Intérieur** : avec une pièce `interior` dans chaque caravane, portes fermées, vues de dehors, les dix intérieurs
  sont laissés de côté. Ils sont dessinés porte ouverte et caméra dans la caisse.

**Serveur : coût d'une caravane par tick** (µs), 1.44.0 → 1.45.0.

| Cas | vanilla | sodium | lithium | décor |
|---|---|---|---|---|
| Arrêtée, tick complet | 61,4 → 62,1 | 60,3 → 60,6 | 48,7 → 40,5 | 77,4 → 74,8 |
| En route parmi 20 moutons, tick complet | 238,8 → 232,1 | 187,7 → 197,2 | 199,6 → 208,1 | 303,1 → 312,4 |
| dont mouvement (terrain, `CaravanMotion`) | 191,1 → 173,1 | 150,8 → 150,6 | 174,1 → 175,2 | 236,3 → 238,8 |
| Boîtes données aux mobs, par requête | 1,73 → 0,92 | 1,42 → 0,85 | 4,23 → 1,59 | 2,60 → 1,09 |

- Les boîtes de la caravane coûtent **40 à 62 % de moins par requête** (mobs, joueurs, flèches qui la heurtent).
- En route, la deuxième mesure compte 1,7 à 2,8 fois plus de requêtes et de poussées que la première, sans doute parce
  que les moutons se sont massés contre les caravanes entre les deux. Le tick complet n'est donc pas comparable d'une
  colonne à l'autre. Le coût par requête, lui, l'est.
- **Non réduit : le mouvement.** Il pèse 75 à 87 % du tick d'une caravane en route. Ce sont des lectures du monde :
  formes de collision des blocs, entités, décors, sol sous chaque roue et sabot, pour chaque pose essayée. Dix caravanes
  en route coûtent 2 à 3 ms par tick serveur, soit 4 à 6 % des 50 ms d'un tick. Le réduire demanderait de changer la
  façon dont le mouvement teste le terrain (moins de poses essayées, cache de sol entre deux ticks), avec un risque sur
  le comportement. Ce n'est pas fait en 1.45.0.

## Vie à bord et météo (1.46.0)

### Paroles en situation

Le cocher réagit à la route et au temps : **58 nouvelles phrases**, 54 pour 17 situations et 4 avec le nom du cheval. Il
les dit dans la même bulle que les paliers. Le serveur choisit la phrase : tous les joueurs voient la même.

| Situation (clé) | Quand | Phrases | Délai avant de la redire | Priorité |
|---|---|---|---|---|
| Orage (`orage`) | l'orage commence au-dessus de la caravane | 4 | 5 min | 6 |
| Pluie (`pluie`) | la pluie commence (ciel ouvert, pays où il pleut) | 4 | 5 min | 5 |
| Neige (`neige`) | la neige commence | 3 | 5 min | 5 |
| Crépuscule (`crepuscule`) | le soir, il allume les lanternes (« La nuit tombe… allumons les lanternes. ») | 4 | aucun | 7 |
| Aube (`aube`) | le matin, il les éteint | 3 | aucun | 6 |
| Désert, forêt, pays de neige, marais, jungle, montagnes, bord de mer (`desert`, `foret`, `pays_neige`, `marais`, `jungle`, `montagnes`, `mer`) | l'attelage entre dans ce pays (biome) | 3 chacun | 4 min | 4 |
| Village (`village`) | 2 villageois ou plus en vue (48 blocs) | 3 | 10 min | 4 |
| Monstres (`monstres`) | un monstre à 14 blocs, lanternes allumées ; ou la peur du cheval (`CaravanChatterEvents.fright`) | 3 | 1 min | 8 |
| Kilomètre (`kilometre`) | chaque kilomètre parcouru en conduisant | 3 | aucun | 3 |
| Cœur (`coeur`) | un cœur de lien gagné (`CaravanChatterEvents.heartGained`) | 3 | aucun | 9 |
| Repas (`repas`) | le cheval nourri (`CaravanChatterEvents.meal`) | 3 | 20 s | 9 |
| Nom (`nom`) | le cheval a un nom : 35 % des phrases au cheval (1.44) l'appellent par son nom (« Tout doux, %s… ») | 4 | — | — |

Clés de langue : `medievalships.caravane.cocher.situation.<clé>.<n>`, en français dans `fr_fr.json` et `en_us.json`.

- **Règles** :
  - un événement attend au plus 15 s un moment libre, puis il est oublié ;
  - jamais deux paroles à la fois ; jamais pendant un air ou une phrase, un changement de palier, un coup d'éperons ou
    juste après un sifflet (même règle qu'en 1.44) ;
  - un événement plus important remplace un événement moins important qui attend ;
  - au moins 20 s entre deux paroles en situation, 4 s pour les urgentes (monstres, cœur, repas) ;
  - jamais deux fois de suite la même phrase d'une situation ;
  - le cheval répond (oreilles, ébrouement, hennissement), presque toujours quand on parle de lui ;
  - une parole en situation repousse l'air ou la phrase au hasard suivant (`chatterMinSeconds`–`chatterMaxSeconds`).
- Le cocher doit être à bord, sauf pour le cœur et le repas : ces deux-là sont dits aussi quand le propriétaire est à
  pied près du cheval.
- **Pas de fausse alerte** :
  - pluie, orage, neige : seulement quand ils **commencent**, pas quand on monte sous la pluie ;
  - pays : annoncé en roulant, après 3 vérifications de suite dans le même pays (environ 6 s). Le pays où se trouve la
    caravane à son apparition n'est pas annoncé ;
  - village : quand il **apparaît**, pas quand on part d'un village ;
  - monstres : à leur arrivée, et seulement la nuit (lanternes allumées).
- **Coût serveur** : la météo toutes les 0,5 s, les lanternes et la pluie toutes les secondes, le pays et les monstres
  toutes les 2 s, les villages et le nom toutes les 5 s.

### Lanternes au crépuscule

- **Le jour, les lanternes extérieures sont éteintes.** Leur verre n'est plus lumineux : il prend la lumière du monde et
  une teinte de verre froid. Les lanternes vanilla accrochées (pièces rapportées `lit`) sont dessinées éteintes
  (`lit=false` pour les bougies), sans halo ni étincelles.
- **Lumière du ciel** à la caravane : la lumière du ciel au-dessus du toit moins l'obscurité ambiante (0–15). De
  12 900 à 23 100 (heure du jour), elle compte 4 au plus.
  - 10 ou moins : le cocher **allume** (crépuscule, orage, grotte, sous un toit) ;
  - 12 ou plus : il **éteint** (aube) ;
  - entre les deux, rien ne change : pas de clignotement à la limite.
- **Allumage** : une lanterne après l'autre, de l'avant vers l'arrière puis de gauche à droite. La première s'allume
  0,35 s après la décision, toutes en environ 1 s ; chaque flamme grandit en 0,2 s. On entend le briquet vanilla
  `item.flintandsteel.use` à chaque lanterne ; à l'aube, `block.candle.extinguish`. Le cocher lève le bras vers elles
  pendant ce temps. Les sons portent à 32 blocs. Une caravane qui arrive en vue déjà allumée ne rejoue rien.
- **Lanterne intérieure** (os `lanterne_int`, `lanterne_6`, `lanterne_7` sous `interieur`) : allumée la nuit quand
  quelqu'un est assis dans la caisse (places 1 à 4). Les lumières 1.45 restent telles quelles une fois allumées
  (`lit*`, lumière 12–15).
- **Synchronisé** : l'état (`LIGHTS`) et l'instant du changement (`LIGHTS_TIME`). Tous les clients voient la même
  lanterne s'allumer au même moment.
- `lanternsAuto` à `false` : toujours allumées, comme en 1.45.0.
- **Rendu** : une lanterne éteinte est un ombrage par os (`BbModel.shade`, `CaravanShades`). Il s'applique au modèle
  complet comme au `_lod` (mêmes noms d'os) et aux groupes rigides de 1.45 : mêmes faces dans le même ordre, seules leur
  lumière et leur teinte changent. Les navires et les modèles sans ombrage ne changent pas.
- **Contrat avec les modèles** : un os `lanterne…` hors de `interieur` est une lanterne extérieure. Son verre est la
  face lumineuse (`glow`, lumière 12–15) qui s'éteint. Un os `lanterne…` sans verre (un anneau qui porte une lanterne
  vanilla) prend son tour par la pièce rapportée accrochée. Les pièces `lit` qui ne sont sur aucun os de lanterne
  passent après celles du modèle.

### Météo sur la caravane

La météo est calculée par le serveur, lentement, sans sauvegarde. Elle est envoyée aux clients en un seul nombre
(`WEATHER`) ; chaque client la dessine.

| Effet | Monte | Redescend |
|---|---|---|
| Neige sur le toit et les bagages | en 2 min sous la neige ou dans un pays froid | fond en 3 min ailleurs, au soleil ou sous la pluie (3 fois plus vite dans le Nether) ; sous un toit, elle ne fait que fondre |
| Mouillé | en 12 s sous la pluie ou dans l'eau (gué) | sèche en 1 min |
| Boue (roues, bas de caisse) | en roulant sur la boue, sur la terre mouillée (terre sous la pluie) ou dans un gué boueux : pleine après 48 blocs | lavée en 8 s dans l'eau claire, en 3 min sous la pluie ; tombe seule en 15 min |

- **Neige** : une couche blanche (texture vanilla de la neige) sur le dessus des **boîtes du descripteur** à 1,5 bloc et
  plus (toit, bagages), jamais sur le modèle.
  - Les boîtes sont découpées en cellules de 0,25 bloc. Chaque cellule prend le dessus de la plus haute boîte, coupé à
    ses bords : la neige ne dépasse jamais d'un bord.
  - Épaisseur de 0,3 à 2 px, irrégulière : un peu de bruit par cellule, des cellules nues au début, plus mince sur les
    bords.
  - Elle suit la caisse (roulis, tangage).
- **Mouillé** : la caisse fonce (jusqu'à 30 % sur les côtés). Le dessus fonce moins (12 %) et tire un peu sur le bleu,
  comme un reflet du ciel.
- **Boue** : teinte de terre (jusqu'à 85 %) sur les os `roue_*`, en entier, et sur le bas de la caisse, en dégradé de
  hauteur (pleine sous 0,35 bloc, nulle au-dessus de 1,45 bloc).
- **Distance** : neige, mouillé et boue sont dessinés jusqu'à `detailDistance` (40 blocs par défaut). C'est plus loin
  que `lodDistance` : le `_lod` est teinté lui aussi. Les lanternes éteintes le sont à toute distance.
- **Coût** : mêmes faces, couleurs seulement, rien d'alloué par face. Les faces ordinaires ne quittent la voie cuite que
  quand la caravane est mouillée ou boueuse.

### Gestes

- Touche « Appeler ma caravane » (H) : le joueur porte la main droite à la bouche pendant 1,1 s, la tête un peu levée.
  Vu en troisième personne, par lui et par les joueurs proches qui entendent le sifflet.
- Le cocher porte discrètement la main à ses lèvres au début d'un air (1,3 s). Il lève le bras vers les lanternes quand il
  les allume ou les éteint.
- Les gestes se mêlent à la pose des rênes de 1.42 sans la remplacer (`CaravanHandArmsMixin`, après
  `CaravanDriverArmsMixin`).

### Brancher le cheval compagnon (`fr.medievalships.caravan.CaravanChatterEvents`)

Les phrases du cœur, du repas, de la peur et du nom dépendent du lien avec le cheval. `CaravanChatterEvents` est la
petite API que le lien appelle côté serveur. Tant que personne ne l'appelle, le cocher ne dit simplement pas ces
phrases.

| Point d'accroche | À appeler quand | Situation |
|---|---|---|
| `CaravanChatterEvents.heartGained(caravane, cœurs)` | un cœur de lien est gagné | `coeur` |
| `CaravanChatterEvents.meal(caravane, idNourriture)` | un joueur nourrit le cheval | `repas` |
| `CaravanChatterEvents.fright(caravane, explosion)` | le cheval a peur (monstres la nuit, explosion) | `monstres` |
| `CaravanChatterEvents.horseName = caravane -> nom` | une fois, à l'initialisation : le nom du cheval (`""` : aucun) | `nom` |

- Les trois méthodes rendent `true` quand la phrase est mise en attente. Elles rendent `false` si le délai de la situation
  n'est pas écoulé, si les paroles en situation sont coupées ou si un événement plus important attend.
- Le nom est lu toutes les 5 s et envoyé aux clients (`SPOKEN_NAME`) pour la bulle. Une fonction qui échoue compte comme
  « aucun nom ».
- Côté entité : `CaravanEntity.situationEvent(situation)`, `forceSituation(situation, n)`, `pendingSituation()`.

### Réglages 1.46.0 (`server.caravanes`)

| Clé | Lu par | Défaut | Effet |
|---|---|---|---|
| `situationTalk` | serveur | `true` | Paroles en situation (pluie, crépuscule, pays, village, kilomètre, cœur, repas…). |
| `lanternsAuto` | serveur et client | `true` | Lanternes éteintes le jour, allumées au crépuscule ou dans le noir, lanterne intérieure la nuit si quelqu'un est assis dedans ; `false` : toujours allumées (1.45.0). |
| `roofSnow` | client | `true` | Neige sur le toit et les bagages. |
| `wetLook` | client | `true` | Caisse plus sombre et luisante sous la pluie. |
| `mud` | client | `true` | Boue sur les roues et le bas de caisse. |
| `handGestures` | client | `true` | Main à la bouche au sifflet, gestes du cocher (air, lanternes). |

## Le cheval compagnon (1.46.0)

### Le lien

- **0 à 5 cœurs.** Le lien appartient au propriétaire : ses dix caravanes partagent le même cheval, comme la robe et la
  malle. Il est sauvegardé avec le monde (`data/medievalships_caravanes.dat`) et synchronisé à tous les clients proches.
- **Il monte**, et ne baisse jamais :
  - par la route faite ensemble : le propriétaire sur la banquette, `bondPerBlock` point par bloc ;
  - par les caresses : `bondPerPet` points ;
  - par les repas : `bondPerMeal` points × le facteur de l'aliment (tableau plus bas).

  Seuls les gestes du propriétaire comptent : un passager autorisé peut nourrir le cheval (les éperons reviennent), sans
  effet sur le lien.
- **Seuils** (`bondHearts`, points cumulés) : 25, 75, 160, 300 et 500. Avec les réglages par défaut, le 5e cœur demande
  environ 10 000 blocs de route ensemble, ou un mélange de route, de caresses et de repas.
- **HUD du conducteur**, à droite des molettes des éperons : cinq petits cœurs.
  - Le cœur suivant se remplit par le bas.
  - Un cœur qui vient d'être gagné saute et brille pendant 1,4 s. Au même moment, des cœurs montent de la tête du
    cheval, et le conducteur entend un léger tintement (son vanilla `entity.experience_orb.pickup`).
  - Les cœurs sont masqués avec F1. Réglage client `bondHud`.
  - Si la rangée sortait de l'écran, elle passe au-dessus des fers.
  - Texture `textures/gui/coeurs_caravane.png`, pixel art fait main (`tools/hud/coeurs_caravane.py`) : cœur vide, cœur
    plein, éclat, molette dorée.

Les bonus du lien (seulement des bonus, tous réglables) :

| Cœurs | Bonus | Réglage |
|---|---|---|
| 2 | Le sifflet porte 16 blocs plus loin (appel de 64 à 80 blocs). | `bondWhistleBonus` |
| 3 | Un éperon de plus (5 au lieu de 4), prêt tout de suite. | `bondSpurBonus` |
| 4 | Les éperons reviennent 20 % plus vite (6 s → 4,8 s). | `bondRechargeCut` |
| 5 | Le cheval salue son propriétaire qui s'approche à pied (hennissement, tête tournée vers lui). Il faut que le propriétaire soit d'abord passé à plus de 12 blocs, puis revenu à 6 blocs ou moins. Le cheval doit être à l'arrêt, et ne salue qu'une fois par minute au plus. | `bondGreeting` |

### Flatter le cheval

- **Touche « Flatter le cheval »** (catégorie « Medieval Ships » des Contrôles, **G** par défaut, modifiable).
- Seul le conducteur sur la banquette peut flatter le cheval.
- Le cocher tapote l'encolure (bras droit). Le cheval répond :
  - les oreilles en avant ;
  - deux hochements de tête ;
  - un hennissement doux ;
  - quelques cœurs.
- Délai entre deux caresses : `petCooldownSeconds` (6 s). Plus tôt, rien ne se passe. Le paquet client → serveur ne
  contient rien : le serveur vérifie tout.
- **Après un refus d'éperon** (dans les 10 s qui suivent), une caresse calme le cheval : l'éperon suivant revient deux
  fois plus vite.

### Nourrir le cheval

À pied, clic droit **sur le cheval** avec un aliment en main. Le cheval baisse la tête et mâche :
- son vanilla `entity.horse.eat`, joué trois fois ;
- miettes de l'aliment (particules d'objet).

L'aliment est consommé, sauf en créatif. Délai entre deux repas : `mealCooldownSeconds` (15 s). Plus tôt, le joueur lit
« Pommeau n'a plus faim pour l'instant. » (ou « Le cheval… » s'il n'a pas de nom) et garde l'aliment.

| Aliment | Éperons | Lien (× `bondPerMeal`) |
|---|---|---|
| Pomme, carotte | 1 | × 1 |
| Sucre, blé | 1 | × 0,75 |
| Botte de foin | tous | × 1,5 |
| Carotte dorée | tous + 1 éperon doré | × 2 |
| Pomme dorée | tous + 1 éperon doré | × 3 |

- **L'éperon doré** :
  - il est dépensé avant les autres ;
  - il reste jusqu'à ce qu'il serve ;
  - il n'y en a qu'un à la fois ;
  - il apparaît sur le HUD comme une molette dorée après les autres.
- **Le clic droit d'avant ne change pas.** Un clic sur la caisse fait monter, même avec une carotte en main. Maj + clic
  ouvre la malle. Un clic sur le cheval avec autre chose en main fait monter.
- Le serveur décide si le clic touche le cheval. Il lance un rayon depuis les yeux du joueur vers les boîtes du cheval :
  élargies de 0,2 bloc, jusqu'au sol (pattes comprises), dans les 5 blocs. Si la caisse est touchée avant, le clic est
  pour elle.
- Seuls le propriétaire et les joueurs qui peuvent monter peuvent nourrir le cheval. Les autres lisent « Ce cheval
  n'est pas le vôtre. ».

### Le nom du cheval

- **Étiquette renommée** sur le cheval (clic droit à pied) :
  - seulement par le propriétaire ;
  - l'étiquette est consommée, sauf en créatif ;
  - une étiquette sans nom fait monter, comme avant.
- **`/caravane nom <nom>`** (tout joueur, pour son cheval) :
  - `/caravane nom` seul affiche le nom ;
  - `/caravane nom aucun` (ou `-`, `effacer`) l'efface.
- Le nom est nettoyé : sans codes de couleur, au plus 24 caractères. Il est sauvegardé avec le lien et synchronisé.
- **`/caravane cheval`** affiche une fiche :
  - le nom ;
  - le lien en cœurs, avec les points jusqu'au cœur suivant ;
  - les bonus acquis ;
  - les éperons (prêts / total, « +1 doré ») ;
  - la robe.

### La peur

Réglage `horseFear` (vrai par défaut) ; distance `fearRange` (8 blocs).

- **La nuit**, un monstre hostile (`Monster`) passe à 8 blocs ou moins de l'attelage en marche. Le cheval :
  - couche les oreilles ;
  - s'ébroue ;
  - le regarde : l'encolure et la tête tournent vers lui et le suivent environ 2 s.

  Une seule fois par monstre (oublié après une minute), et 6 s au moins entre deux frayeurs.
- **Une explosion** à 8 blocs ou moins : le cheval fait un écart.
  - Il ralentit brièvement : la vitesse demandée descend jusqu'à 60 % puis revient en 1,1 s.
  - Jamais d'arrêt, et la direction n'est pas touchée : il ne quitte pas la route.
  - Hennissement inquiet (son vanilla), regard vers l'explosion.
  - Les charges de vent ne comptent pas.
- **Limite connue :** le serveur voit l'explosion par le crochet `isImmuneToExplosion` de l'entité. Vanilla ne
  l'appelle que pour les entités dans la boîte de l'explosion (2 × sa puissance autour d'elle). Une petite explosion à
  8 blocs mais hors de cette boîte (puissance < 3) n'effraie donc pas le cheval.

### Animations du cheval

| Geste | Cheval externe (lu à l'exécution, jamais copié) | Cheval de secours du mod | Sans animation |
|---|---|---|---|
| Repas | sa `EatingHalfHeight` (tête mi-hauteur, jamais `EatingLoop`, tête au sol), tenue à 80 % | sa `EatingHalfHeight` (nouvelle) | `~eat` (encolure basse, mâchoire, oreilles un peu en arrière) |
| Caresse | sa `Petted` si elle existe | sa `Petted` (nouvelle) | `~pet` (deux hochements, oreilles en avant) |
| Frayeur, écart | sa `Spook` si elle existe | sa `Spook` (nouvelle) | `~spook` (tête haute, oreilles couchées) |
| Salut | `HeadToss` | `HeadToss` | `~raise` |
| Regard | — | — | `~look` (encolure ±14°, tête ±5°) par-dessus tout le reste |

Les gestes se mêlent à l'allure (entrée 0,35 s, sortie 0,45 s). Le repas s'efface en marchant. Les gestes au repos
(grattage, queue) attendent la fin du geste. Détail des animations du cheval de secours : docs/CARAVANES_CHEVAUX.md.

### API et événements (`fr.medievalships.caravan.CaravanBond`, côté serveur)

| Méthode | Effet |
|---|---|
| `hearts(serveur, propriétaire)`, `points(...)`, `level(...)` | Le lien, en ligne ou non (`level` : 2,4 = deux cœurs et 40 % du 3e). |
| `hearts(caravane)`, `name(caravane)` | Ce qu'en voient les clients (synchronisé). |
| `addPoints(serveur, propriétaire, points)` | Ajoute des points (jamais négatifs) ; renvoie les cœurs gagnés. |
| `name(serveur, propriétaire)` / `setName(serveur, propriétaire, nom)` | Lit / change le nom (`""` l'efface) ; `false` s'il ne change pas. |
| `pet(joueur)` | Le conducteur flatte son cheval comme avec la touche. |
| `food(pile)` | L'aliment qu'est une pile (`HorseCare.Food`), ou `null`. |
| `listen(new CaravanBond.Listener() { ... })` | S'abonne à tous les événements d'un coup (méthodes par défaut vides). |

| Événement | Quand |
|---|---|
| `HEART_GAINED (serveur, propriétaire, caravane ou null, cœurs, raison)` | Un cœur se remplit ; raison `ROAD`, `PET`, `MEAL` ou `API`. Une seule fois par gain, même si plusieurs cœurs se remplissent d'un coup (`cœurs` : le total atteint). |
| `FED (caravane, joueur, aliment, éperons rendus)` | Un repas (l'éperon doré compte dans les éperons rendus). |
| `PETTED (caravane, conducteur, calmé)` | Une caresse ; `calmé` : juste après un refus d'éperon. |
| `SPOOKED (caravane, frayeur, cause ou null, x, y, z)` | Frayeur `MONSTER` (la cause : le monstre) ou `EXPLOSION`. |
| `GREETED (caravane, propriétaire)` | Le salut à 5 cœurs. |
| `NAMED (serveur, propriétaire, nom)` | Le cheval est nommé (`""` : nom effacé). |

Pour faire parler le cocher : `CaravanBond.listen(...)` dans son initialiseur ; le cocher a ses bulles synchronisées
(`CaravanApi.driverChatter`). Côté `CaravanApi` : `horseHearts`, `addHorseBond`, `horseName`, `setHorseName`,
`petHorse`.

## Pentes, gués, ornières et flèches (1.46.0)

Le mouvement de 1.45 (`CaravanMotion`) n'est **pas** modifié : pentes et gués ne font que multiplier la vitesse visée,
comme les routes (`CaravanGround`, un par caravane). Tout ce que la 1.45 franchissait est toujours franchi, plus
lentement. Le signe de route du HUD ne montre que le sol (route, sol lent), pas la pente ni l'eau.

### Pentes

- **Pente mesurée en roulant** (`CaravanSlope`) : la montée de la hauteur de l'attelage (milieu entre le sol de la caisse
  et celui du cheval) par bloc parcouru, dans le sens de la marche. Elle est lissée deux fois de suite sur 4 blocs de
  route : un escalier de marches d'un bloc se lit comme une pente régulière, une marche seule comme une petite bosse.
  Reculer en haut d'une côte, c'est la descendre.
- Sous une pente de 0,1 (un bloc pour dix) : aucun effet. Effet plein à 0,45 (un bloc pour 2,2) et au-delà, progressif
  entre les deux.
- **Montée marquée** : l'attelage ralentit, jusqu'à `slopeSlowdown` (0,4 : 60 % de la vitesse) sur une pente raide. Le
  cheval tire : encolure tendue, tête basse, corps penché dans la pente ; il souffle fort (vanilla
  `entity.horse.breathe`, toutes les 1,5 à 2 s quand il tire au moins à 35 %).
- **Descente marquée** : la vitesse est plafonnée de la même façon. Le cocher freine : bras droit tiré sur le levier,
  léger tremblement, buste penché en arrière ; les rênes passent dans sa main gauche. Les sabots de frein grincent sur
  les jantes (`vehicle.caravan.brake_loop`, synthèse maison, voir plus bas), aussi fort qu'il freine et que l'attelage
  roule.
- La caisse et le cheval s'inclinent avec la pente (un tiers de l'angle, 8° au plus).
- Une côte de un bloc sur trois au galop : vitesse × 0,7 environ ; un sur deux : × 0,6.

### Gués

- Un bloc d'eau sous une roue ou un sabot, sans eau au-dessus : c'est un **gué**, on le traverse. Deux blocs d'eau
  arrêtent toujours l'attelage (règle de 1.42).
- La vitesse est multipliée selon la part de l'attelage dans l'eau (moyenne des quatre roues et des deux sabots
  avant) : × `fordSpeed` (0,6) quand tout l'attelage y est.
- Côté client, à portée de `effectsDistance` et si `particles` est vrai : grandes éclaboussures aux roues (plus fortes
  plus il va vite) et à chaque sabot qui retombe, sillage derrière les roues arrière, sons vanilla (gerbe à l'entrée,
  `entity.boat.paddle_water` en roulant, `entity.generic.swim` sous les sabots). En sortant, les jantes gouttent pendant
  5 s, de moins en moins.
- Le cheval n'a pas peur de l'eau : aucune réaction, il entre au pas qu'on lui demande.

### Ornières

- Sur un sol meuble (tag `medievalships:caravan_ornieres` : terres et herbe `#minecraft:dirt`, sables `#minecraft:sand`,
  gravier, neige, chemin, terre labourée, argile, sable et terre des âmes), les **roues arrière** laissent leur trace et
  chaque sabot son empreinte.
- Décalques plats posés sur le dessus des blocs, **côté client seulement** (rien sur le serveur, rien de sauvegardé).
- Teintés par la couleur du sol (sa couleur de carte, assombrie). Pleins pendant la moitié de `wheelTrackSeconds`
  (40 s), puis s'effacent en douceur.
- 1 024 marques au plus pour toutes les caravanes ensemble : la plus ancienne laisse sa place. Pas dessinées au-delà de
  `effectsDistance` + 16 blocs (16 au moins). Effacées sous l'eau.
- Texture `textures/misc/ornieres.png` (64 × 32, gris et transparence, teintée en jeu) dessinée par
  `tools/caravanes/ornieres_146.py` : à gauche la trace de roue (creux, bourrelets de terre, grain), raccordée bout à
  bout ; à droite l'empreinte de fer (fer ouvert au talon, fourchette, clous).
- Réglage `wheelTracks` (vrai par défaut).

### Flèches

- Flèches, carreaux d'arbalète, tridents, boules de neige et œufs **ne traversent plus** la caravane. Ils s'arrêtent
  sur les vraies boîtes de la caisse et du cheval (`CaravanHull`, celles de la caisse solide), avec un bruit de bois sur
  la caisse et un bruit sourd sur le cheval.
- **Flèches et carreaux plantés** dans la caisse (`arrowsStick`, 12 au plus par caravane) :
  - dessinés comme les flèches vanilla, avec leur texture (normale, spectrale, à effet) ;
  - ils suivent la caisse quand elle roule, tangue ou penche ;
  - ramassés comme une flèche au sol, avec la même règle (tout le monde pour la flèche d'un joueur en survie, les
    joueurs en créatif pour celle d'un créatif, personne pour celle d'un squelette) ;
  - disparus après la minute vanilla ;
  - quand la caravane est renvoyée ou tuée, ceux qu'on pouvait ramasser tombent au sol là où ils étaient.
- Sinon (le cheval, un trident, une caravane déjà pleine, `arrowsStick` faux) : le projectile **tombe au pied** de la
  caravane, juste à côté de la face touchée. Boules de neige et œufs se brisent (pas de poussin).
- **Jamais de dégât** à la caravane. Les projectiles du cocher et des passagers **traversent leur propre caravane**.
- Les autres projectiles (perles de l'Ender, potions, boules de feu, charges de vent, fusées) ne sont pas arrêtés.
- Le serveur teste, au début de chaque tick du projectile, le trajet qu'il va faire contre les boîtes (rien de calculé
  si aucune caravane n'est proche). Un mur ou une autre entité devant la caravane est laissé au jeu.

### Réglages 1.46.0 (`server.caravanes`)

| Clé | Lu par | Défaut | Effet (bornes) |
|---|---|---|---|
| `bondPerBlock` | serveur | `0.05` | Points de lien par bloc fait ensemble, le propriétaire sur la banquette (0–1). |
| `bondPerPet` | serveur | `1.5` | Points par caresse (0–50). |
| `bondPerMeal` | serveur | `4` | Points par repas simple, multipliés par le facteur de l'aliment (0–100). |
| `bondHearts` | serveur | `[25, 75, 160, 300, 500]` | Points cumulés de chaque cœur (cinq valeurs croissantes ; sinon les valeurs par défaut). |
| `petCooldownSeconds` | serveur | `6` | Délai entre deux caresses (0–600). |
| `mealCooldownSeconds` | serveur | `15` | Délai entre deux repas (0–600). |
| `bondWhistleBonus` | serveur | `16` | Portée du sifflet en plus à 2 cœurs, en blocs (0–64). |
| `bondSpurBonus` | serveur | `1` | Éperons en plus à 3 cœurs (0–4 ; aucun si `spurs` vaut 0). |
| `bondRechargeCut` | serveur | `0.2` | Part du temps de recharge gagnée à 4 cœurs (0–0,8). |
| `bondGreeting` | serveur | `true` | Le salut à 5 cœurs. |
| `horseFear` | serveur | `true` | Frayeur des monstres la nuit et écart aux explosions. |
| `fearRange` | serveur | `8` | Distance de la peur, en blocs (2–32). |
| `bondHud` | client | `true` | Les cœurs du lien dans le HUD du conducteur. |

| Commande | Effet |
|---|---|
| `/caravane nom` | Affiche le nom de votre cheval (tout joueur). |
| `/caravane nom <nom>` | Nomme votre cheval (`aucun` : efface le nom). |
| `/caravane cheval` | La fiche de votre cheval : nom, lien, bonus, éperons, robe, armure (1.48.0). |

Les messages sont en français dans toutes les langues (comme les autres dialogues des caravanes).
| `slopes` | serveur | `true` | Pentes : ralentir en montée marquée, plafonner en descente, cheval qui tire, cocher qui freine. |
| `slopeSlowdown` | serveur | `0.4` | Ralentissement sur une pente raide (0–0,6 ; 0,4 = 60 % de la vitesse ; 0 = l'animation sans ralentir). |
| `fords` | serveur | `true` | Gués : plus lent dans un bloc d'eau, éclaboussures des roues, sillage, gouttes (`false` : vitesse de 1.45, seules les éclaboussures des sabots restent). |
| `fordSpeed` | serveur | `0.6` | Vitesse dans un gué, tout l'attelage dans l'eau (0,2–1 ; 1 = pas plus lent). |
| `wheelTracks` | client | `true` | Ornières et empreintes de sabots sur sol meuble. |
| `wheelTrackSeconds` | client | `40` | Durée de vie d'une marque, en secondes (5–300). |
| `arrowsStick` | serveur | `true` | Flèches et carreaux plantés dans la caisse (`false` : ils tombent au pied). |

Son créé (synthèse maison, `tools/audio/vehicle_sounds.py`) : `vehicle.caravan.brake_loop` (3 boucles de 3,5 à 4,5 s :
frottement des sabots de bois sur les bandages de fer, grincement de broutage qui va et vient, bois qui geint dessous).
Les autres sons sont vanilla.

### Mesures (1.46.0)

Test en jeu `CaravanTerrainGameTest`, CI de la branche, quatre jobs (vanilla, sodium, lithium, décor), solo et serveur
dédié. La royale au galop (`maxSpeed` 0,26), réglages par défaut. Les vitesses sont les mêmes dans les huit passes.

| Cas | Pente lue | Vitesse (blocs/tick) |
|---|---|---|
| Plat, galop | 0 | 0,260 (inchangée) |
| Butte de un sur trois, montée | jusqu'à 0,32 | 0,192 au plus bas (× 0,74), jamais arrêtée |
| Même butte, descente | jusqu'à −0,30 | 0,199 à 0,219 (plafond du test 0,239) |
| Gué, tout l'attelage dans l'eau | — | 0,156 (× 0,6) |

- Côté client dans la même passe : cocher qui freine jusqu'à 0,58, grincement joué 84 ticks ; cheval qui tire jusqu'à
  0,61, deux souffles ; au gué, environ 680 éclaboussures, 100 particules de sillage, 10 à 18 sons d'eau, 67 à 76
  gouttes dans les 3 s après ; sur le sable et la neige, 66 ornières et 71 à 80 empreintes posées, 62 à 70 marques
  dessinées dans l'image.
- **Coût serveur** des pentes et gués (deux CI, seize passes) : **2,0 à 3,4 µs par tick de caravane** en route, contre
  130 à 330 µs pour le mouvement, soit 0,8 à 2,0 % du tick d'une caravane. Les flèches ne coûtent qu'au tick d'un
  projectile proche d'une caravane.
- Le mouvement lui-même n'est pas touché : sa vitesse et son coût sont ceux de 1.45.

### Ce qui n'est pas fait (1.46.0)

- Les flèches ne se plantent pas dans le cheval (elles tombent à ses pieds) : il faudrait les faire suivre sa
  démarche, os par os.
- Pas d'ornières sous les roues avant : avant et arrière se superposeraient en ligne droite (scintillement).

## Le cheval connaît le chemin (1.47.0)

On donne une destination à sa caravane. Le cocher lâche les rênes et le cheval y va seul, par la route s'il y en a une,
à travers champs sinon. Il ralentit au pas en approchant et s'arrête devant. À pied, deux coups de sifflet : la caravane
suit son propriétaire.

### La destination

- **Une par propriétaire** (pas par caravane), avec sa dimension. Elle est sauvegardée avec le monde
  (`data/medievalships_caravanes.dat`) et envoyée au conducteur (la boussole du HUD).
- **Commandes** (tout joueur, pour sa propre caravane) :

| Commande | Effet |
|---|---|
| `/caravane destination <x> <z>` | La destination est ce point de la dimension où vous êtes. |
| `/caravane destination maison` | Votre point de réapparition (lit, ancre), sinon le point d'apparition du monde. Refus poli s'il est dans une autre dimension. |
| `/caravane destination` | Affiche la destination et sa distance. |
| `/caravane destination effacer` | L'efface. |

- **Compas en main en conduisant** : un compas lié à une magnétite donne la magnétite pour destination ; un compas de
  récupération donne le lieu de votre dernière mort. Le serveur regarde les deux mains toutes les 10 ticks. Une seule
  fois par compas : le même compas ne redonne pas sa cible tant qu'un autre ou une commande n'a pas changé la destination.
  Une cible dans une autre dimension est refusée poliment (« le cheval ne connaît pas ce chemin-là »).
- Le message dit où et à quelle distance. Le cocher le dit aussi sur la banquette.

### La boussole du HUD

Conducteur seulement, et seulement avec une destination dans la dimension. C'est une bande de boussole en haut de
l'écran, tournée comme le cheval :

- les points cardinaux (N en rouge), un trait tous les 15° ;
- une pointe dorée vers la destination (une flèche au bord quand elle est derrière) ;
- la distance en dessous : « 45 m », « 350 m » (par dizaines dès 100 m), « 1,2 km », « 12 km » ;
- le pictogramme du cheval qui mène (celui de la route suivie, animé) pendant que le cheval mène ; teinté quand il est
  au pas avant l'arrivée.

Elle est cachée par F1, réglage `routeHud`. Rien n'est alloué à l'image : le texte n'est refait que quand la distance
affichée change (au tick).

### La conduite assistée

- Avec une destination, sans toucher gauche ni droite depuis `routeIdleSeconds` (1 s), **le cheval mène**. Le cocher
  garde les allures (avancer et reculer changent toujours le pas). Gauche ou droite reprend la main tout de suite ; le
  cheval remène après une nouvelle seconde.
- **Sur une route** : le suivi de route de 1.44 continue. Aux fourches, il prend la branche la plus proche de la
  direction de la destination (éventail élargi à ±90° pour voir les branches en T), et ne change pas de branche d'un
  tick à l'autre.
- **Hors route** : cap sur la destination. Toutes les 10 ticks, des sondes partent des sabots et du milieu de
  l'attelage, sur 8 blocs, de 15° en 15° autour de la direction voulue (jusqu'à 135° du cap). Elles arrêtent sur un mur,
  un tronc, une marche de plus d'un bloc, une chute de plus de deux blocs, l'eau profonde, la lave. Le cheval prend la
  première direction dégagée, avec une petite marge pour contourner.
- **Près de la destination** (moins de 24 blocs, et elle à plus de 60° de la route), il quitte la route pour y aller.
- **Les règles d'arrêt ne sont jamais contournées** : le mouvement, les collisions et les arrêts de 1.44–1.46 restent
  ceux du jeu ; l'assistance ne fait que tourner le cheval et plafonner son allure.
- **Chemin barré** : bloqué (ou aucune direction possible) pendant `routeBlockedSeconds` (5 s), ou sans se rapprocher
  pendant 30 s hors route, le cheval s'arrête. Le cocher dit « Le chemin est barré, à toi de mener. » (aussi dans la
  barre d'action). L'assistance attend que le cocher reprenne la main.
- **Jalons** : à mi-chemin (trajets de 300 blocs ou plus) et au dernier kilomètre (1,5 km ou plus), le cocher le dit.

### L'arrivée

- À `routeSlowDistance` (16 blocs) le cheval passe au pas.
- À `routeArriveDistance` (5 blocs) il s'arrête (allure « arrêt »). On entend un carillon discret (vanilla
  `block.amethyst_block.chime`) et un hennissement doux. Le cocher dit une phrase d'arrivée une seconde après l'arrêt.
- La destination est effacée et l'événement `CaravanRoute.ARRIVED` est lancé.
- L'arrivée compte aussi quand le cocher mène lui-même jusque-là.

### « Suis-moi »

- À pied, **deux coups de sifflet (H) en 1,5 s au plus** : la caravane suit son propriétaire, au pas ou au trot (trot
  au-delà de 14 blocs). Elle se met en route au-delà de `followFar` (8 blocs) et s'arrête à `followNear` (5 blocs), ou dès
  qu'il s'arrête. Une fois arrêtée, le cheval le regarde.
- Un seul coup de sifflet fait toujours ce qu'il faisait (1.44). Le second coup n'est un « suis-moi » que s'il tombe
  pendant le délai du sifflet, à moins de 1,5 s du premier.
- **Fin** : il monte (n'importe quelle monture), il siffle encore, il renvoie la caravane, il s'éloigne de plus de
  `followLost` (48 blocs), ou elle est bloquée `followBlockedSeconds` (10 s). Le cocher le dit.
- Réglage `followMe`.

### Paroles (1.47.0)

14 phrases nouvelles, en français dans toutes les langues (`cocher.situation.*` dans `fr_fr.json` et `en_us.json`) :

| Situation | Clés | Quand |
|---|---|---|
| `ROUTE_SET` | `destination.1–2` | Une destination donnée. |
| `ROUTE_HALF` | `mi_chemin.1–2` | Mi-chemin. |
| `ROUTE_LAST_KM` | `dernier_km.1–2` | Dernier kilomètre. |
| `ROUTE_ARRIVED` | `arrivee.1–3` | Arrivée. |
| `ROUTE_BLOCKED` | `chemin_barre.1–2` | Chemin barré (la 1 : « Le chemin est barré, à toi de mener. »). |
| `FOLLOW_START` | `suis_moi.1` | « Suis-moi » commence. |
| `FOLLOW_END` | `suis_moi_fin.1–2` | Fin (attente ; bloquée). |

Messages au joueur : `medievalships.caravane.destination.*`, `medievalships.caravane.suis_moi.*`.

### API (`fr.medievalships.caravan.CaravanRoute`, côté serveur)

```java
// Une caravane est arrivée à la destination de son propriétaire (lui au volant) ; une fois, la destination effacée juste après.
public static final Event<Arrived> ARRIVED;
@FunctionalInterface
public interface Arrived {
    void onArrived(ServerPlayerEntity owner, CaravanEntity caravan, double travelled); // travelled : blocs faits depuis la destination donnée
}

public static @Nullable CaravanData.Destination destination(MinecraftServer server, UUID owner);
public static void set(MinecraftServer server, @Nullable ServerPlayerEntity owner, UUID ownerId, RegistryKey<World> world,
        double x, double z, CaravanRoute.Source source); // Source.API pour un autre mod
public static boolean clear(MinecraftServer server, UUID owner);
```

`CaravanData.Destination` est un record `(dimension, x, z, start, travelled, half, km)`. Côté client,
`CaravanEntity.routeX()`, `routeZ()`, `routeState()` donnent la destination synchronisée du conducteur (bits : 1
destination, 2 le cheval mène, 4 au pas avant l'arrivée, 8 « suis-moi »).

### Réglages 1.47.0 (`server.caravanes`)

| Clé | Lu par | Défaut | Effet (bornes) |
|---|---|---|---|
| `routeAssist` | serveur | `true` | Le cheval mène vers la destination (`false` : la destination et la boussole restent, sans conduite assistée). |
| `routeHud` | client | `true` | La boussole du HUD. |
| `followMe` | serveur | `true` | Deux coups de sifflet : « suis-moi » (`false` : le sifflet de 1.44 seul). |
| `routeIdleSeconds` | serveur | `1` | Secondes sans gauche ni droite avant que le cheval mène (0,25–10). |
| `routeSlowDistance` | serveur | `16` | Au pas à cette distance de la destination, en blocs (6–64). |
| `routeArriveDistance` | serveur | `5` | Arrêt et arrivée à cette distance (2 à `routeSlowDistance` − 1, 32 au plus). |
| `routeBlockedSeconds` | serveur | `5` | Bloqué ce temps : chemin barré (1–60). |
| `followNear` | serveur | `5` | « Suis-moi » : s'arrête à cette distance du propriétaire (2–16). |
| `followFar` | serveur | `8` | Se met en route au-delà (`followNear` + 1 à 32). |
| `followLost` | serveur | `48` | Plus loin, la caravane cesse de suivre (16 au moins, `followFar` + 8 au moins, 128 au plus). |
| `followBlockedSeconds` | serveur | `10` | Bloquée ce temps, elle cesse de suivre (2–60). |

Sons : vanilla seulement (`block.amethyst_block.chime`, hennissement du cheval, sifflet de 1.44).

### Coût (1.47.0)

- Serveur : la destination n'est relue qu'à un changement ou toutes les 20 ticks. Les sondes hors route ne tournent que
  toutes les 10 ticks, bornées (13 directions au plus, 8 blocs chacune). Sur route, c'est le suivi de 1.44 (une
  préférence de direction en plus). Le compas est regardé toutes les 10 ticks, conducteur seulement. Le « suis-moi »
  est un calcul de distance par tick.
- Client : un calcul de cap et de distance par tick ; à l'image, des rectangles et deux textes, rien d'alloué.

### Tests (1.47.0)

- JUnit `CaravanRouteTest` (16 tests) : choix de branche en T, route droite inchangée, cap droit, contournement d'un mur,
  impasse, sondes (eau, falaise, marche, pente), machine d'arrivée sur le vrai mouvement (au pas puis arrêt), demi-tour,
  chemin barré, états, jalons, distances en français, double sifflet, distance du « suis-moi », bornes des réglages.
- En jeu `CaravanRouteGameTest` (scénario `caravanes`) :
  - une destination à 40 blocs sur le plat : le cheval y va seul, au pas à la fin, s'arrête, l'événement est lancé ;
  - un T de chemin : la bonne branche ;
  - « suis-moi » : la caravane suit, s'arrête derrière, un troisième sifflet l'arrête ;
  - un compas de magnétite : la destination, une fois ;
  - les commandes `maison`, (rien), `effacer`, `<x> <z>`.

  Captures : `caravanes_47_boussole` (la boussole du HUD), `caravanes_47_suis_moi`.

### Ce qui n'est pas fait (1.47.0)

- Pas de vraie recherche de chemin (A*) : le cheval suit les routes et contourne ce qui est devant lui, mais un
  labyrinthe ou un fleuve sans gué l'arrêtent (chemin barré).
- Le compas de récupération n'est pas testé en jeu (même code que la magnétite).
- Pas de destination entre dimensions.

## Parure, teinture et carnet de route (1.47.0)

Trois façons de faire sienne sa caravane : teindre ses tissus, parer son cheval, tenir le carnet de ses voyages, avec un
onglet de progrès « Caravanes ». Tout est enregistré par propriétaire dans `data/medievalships_caravanes.dat` et
synchronisé aux clients ; rien n'est pris aux mods de l'utilisateur (textures vanilla lues à l'exécution, son
synthétisé par `tools/audio/`).

### Teinture de la bâche

- **Une teinture en main, clic droit sur la caisse** (le propriétaire, debout, à pied) : la bâche, les rideaux et les
  tentures prennent la couleur (les 16 teintures vanilla). La teinture est consommée (pas en créatif), poussière colorée,
  étincelles et son vanilla (`item.dye.use`). La même couleur une seconde fois est refusée (rien n'est consommé).
- **Un seau d'eau** sur une caisse teinte la lave (le seau reste plein) ; sur une caisse non teinte, le seau fait ce
  qu'il faisait (rien n'est pris).
- Enregistrée **par propriétaire et par type de caravane** : la royale peut être rouge et la druide verte ; la couleur
  revient à chaque invocation (et sur les dix de `/caravane test`).
- Ce qui se teint est déclaré par le descripteur (`"dyeable"`, voir « Descripteur ») ; les dix caravanes le déclarent
  (toiles, tissus, rideaux ; jamais les tringles ni les crochets).
- **Rendu** : la texture de la caisse est recolorée, pour ce type et cette teinture, sur les texels des faces teignables
  du modèle complet et du modèle de loin (`CaravanDyeTextures`) : luminosité de chaque texel rapportée à la moyenne de la
  toile, fois la couleur de la teinture (la trame, les plis, les coutures et les motifs restent, plus clairs ou plus
  sombres ; l'alpha est gardé). Faite une fois, sur un fil à part, la première fois qu'elle est dessinée (la texture non
  teinte en attendant), puis gardée (au plus `dyedTextures`, la moins récemment dessinée libérée d'abord ; toutes
  libérées au rechargement des ressources). Comme c'est la texture qui est teinte, le maillage statique, les groupes
  rigides de 1.45, le modèle de loin et la teinte de la pluie et de la boue (1.46) sont dessinés exactement comme avant.
- Un texel partagé par une toile et une autre face (un ballot taillé dans la même toile) est teint avec la toile.

### Parure du cheval

Clic droit **sur le cheval** (le propriétaire, debout, à pied), avec :

| En main | Effet |
|---|---|
| Plume | Un plumet sur la tête, entre les oreilles (blanc). Un seul. |
| Teinture | Le plumet prend sa couleur (refusé sans plumet, ou déjà de cette couleur). |
| Petite fleur (tag `minecraft:small_flowers`) | Une fleur de plus à la guirlande de l'encolure, de chaque côté ; trois au plus. |
| Cloche | Des grelots au collier, devant les épaules ; ils tintent à chaque foulée. Un seul jeu. |
| Cisailles | Retirent la **dernière** pièce posée et la rendent (plume, fleur, cloche). Sans parure : la montée comme avant. |

- L'objet est consommé (pas en créatif). Plumet, guirlande de trois fleurs et grelots : « paré de la tête au collier ».
- Enregistrée **par propriétaire**, partagée par toutes ses caravanes (le même cheval).
- Les clics du cheval compagnon (pomme, carotte, sucre, blé, foin, étiquette), la montée et le coffre (accroupi) ne sont
  pas pris : la parure ne répond qu'aux objets ci-dessus, debout ; un autre joueur reçoit un refus (le seau d'eau d'un
  autre joueur garde son effet vanilla).
- **Rendu** (`CaravanFineryView`) : `models/entity/caravane_parure.bbmodel` (le nôtre, généré par
  `tools/caravanes_chevaux/parure.py`) est posé sur le cheval par le mécanisme des armures (groupes `Skull`, `MainNeck1`,
  `FrontLeft`, `FrontRight` : le cheval de secours comme le cheval externe, rien n'est copié du cheval externe) ; des plans
  fins vus des deux côtés, chacun avec une **texture vanilla lue à l'exécution** : `item/feather` teintée pour le plumet,
  la texture de bloc de chaque fleur (celle du coquelicot si une fleur de mod n'en a pas), `item/bell` pour les grelots.
  Dessinée dans `detailDistance` seulement ; une commande par pièce portée, rien sans parure.
- **Grelots** (`CaravanFineryClient`) : le son `vehicle.caravan.grelots` (quatre variantes synthétisées, discrètes) joue
  quand les sabots se posent, au plus une fois toutes les 230 ms, plus fort au trot et au galop, à `bellVolume` × le
  volume des sons de véhicule ; seulement dans `effectsDistance` (les contacts des sabots n'y sont calculés que là).
- Le cocher réagit : bâche teinte, plumet, première fleur, grelots (paroles en situation, voir 1.46.0).

### Carnet de route

Tenu pour chaque propriétaire (`CaravanJournal`, serveur) :

- **Distance parcourue** : chaque caravane ajoute son déplacement de chaque tick (un saut de plus de 1,5 bloc est un
  téléport, non compté) ; écrit dans le carnet toutes les 20 ticks.
- **Temps de conduite** : les ticks où quelqu'un tient la banquette.
- **Biomes traversés** (chacun une fois, dans l'ordre ; lu toutes les 20 ticks seulement si la caravane a bougé ; 256 au
  plus) ; **gués franchis** (la moitié des roues et sabots dans l'eau en roulant).
- **Lieux atteints** et **bêtes transportées** : donnés par les autres équipes par `CaravanJournalEvents` (ci-dessous).
- **Record de cœurs** du cheval compagnon, le **nom** donné (événements de `CaravanBond`).
- `/caravane carnet` : le résumé en français (distance, temps, biomes, gués, lieux, bêtes, record, progrès), puis les
  derniers biomes traversés dans la langue du joueur.

```text
Carnet de route de Steve
  Distance parcourue : 12 km
  Temps de conduite : 1 h 05 min
  Biomes traversés : 9
  Gués franchis : 3
  Lieux atteints : 2 (1,8 km de route guidée)
  Bêtes transportées : 3 (2 attachées, 1 à bord)
  Record de cœurs : 4 ♥
  Progrès : 7 / 13
  … Plaines, Forêt, Rivière, Savane
```

#### Crochets pour l'intégration (`fr.medievalships.caravan.CaravanJournalEvents`, serveur)

```java
CaravanJournalEvents.arrived(ServerPlayerEntity owner, double distance);           // un lieu atteint (distance en blocs, 0 si inconnue)
CaravanJournalEvents.arrived(MinecraftServer server, UUID owner, double distance);
CaravanJournalEvents.animalTied(ServerPlayerEntity owner, EntityType<?> type);     // une bête attachée à la caravane
CaravanJournalEvents.animalTied(MinecraftServer server, UUID owner, String type);  // type : "minecraft:cow" ("" si inconnu)
CaravanJournalEvents.mobBoarded(ServerPlayerEntity owner, EntityType<?> type);     // une bête ou un villageois à bord
CaravanJournalEvents.mobBoarded(MinecraftServer server, UUID owner, String type);
```

Chaque appel écrit dans le carnet du propriétaire (enregistré) et accorde les progrès qu'il gagne ; propriétaire nul,
serveur absent ou `journal` désactivé : rien. Les progrès gagnés pendant que le propriétaire est absent lui sont accordés
à sa connexion.

### Onglet de progrès « Caravanes »

Treize progrès sous la racine (`data/medievalships/advancement/caravanes/`), titres et descriptions en français dans
les deux langues, icônes = les objets caravane, fond de planches de sapin. Critère unique `minecraft:impossible`
(« code ») : accordés par le code depuis le carnet (`CaravanMilestones`, `CaravanFinery.grantEarned`).

| Progrès | Titre | Condition |
|---|---|---|
| `racine` | Caravanes | Une caravane invoquée (racine de l'onglet). |
| `premiere_caravane` | En route ! | Une caravane invoquée. |
| `un_kilometre` | Premier relais | 1 km parcouru. |
| `dix_kilometres` | Grand chemin | 10 km. |
| `cent_kilometres` | Roulier au long cours | 100 km (défi). |
| `premier_gue` | Les pieds dans l'eau | Un gué franchi. |
| `dix_biomes` | Pays traversés | 10 biomes traversés. |
| `cheval_nomme` | Un nom pour la route | Le cheval nommé. |
| `cinq_coeurs` | Inséparables | Cinq cœurs de lien. |
| `bache_teinte` | Couleurs de voyage | La bâche teinte. |
| `parure_complete` | Paré pour la fête | Plumet, guirlande de trois fleurs et grelots. |
| `arrivee` | Arrivée à bon port | Un lieu atteint en conduite guidée (`CaravanJournalEvents.arrived`). |
| `bete_attachee` | Convoi | Une bête attachée (`animalTied`). |
| `passager` | Passager à bord | Une bête ou un villageois à bord (`mobBoarded`). |

Un progrès accordé fait dire au cocher une phrase de la situation « progrès ».

### Réglages 1.47.0 (`server.caravanes`)

| Clé | Lu par | Défaut | Effet (bornes) |
|---|---|---|---|
| `dyeing` | serveur et client | `true` | Teinture de la bâche (clic et rendu). |
| `finery` | serveur et client | `true` | Parure du cheval (clic et rendu). |
| `bells` | client | `true` | Les grelots tintent à chaque foulée. |
| `bellVolume` | client | `0.35` | Volume des grelots (0–1), multiplié par celui des sons de véhicule. |
| `dyedTextures` | client | `12` | Textures teintes gardées au plus (2–64). |
| `journal` | serveur | `true` | Carnet de route (distance, biomes, gués, crochets) et `/caravane carnet`. |
| `caravanAdvancements` | serveur | `true` | Progrès de l'onglet « Caravanes » accordés. |

### Ce qui n'est pas fait (1.47.0)

- Le geste du sifflet en première personne et les lanternes de couleur (facultatifs) : non faits.
- Le cheval porte une seule parure, celle de son propriétaire, quelle que soit la caravane.

## Bêtes, passagers et villages (1.47.0)

Rien ne change pour les joueurs : monter (clic droit), la malle (Maj + clic droit), les portes et les places restent
ceux de la 1.46. Les nouveautés ne prennent que des gestes qui ne faisaient rien jusqu'ici (une laisse en main, des
bêtes tenues), ou des passagers à bord.

### Gestes

| Geste | Effet |
|---|---|
| Laisse en main, des bêtes tenues en laisse, clic droit sur la caravane (à pied) | Les bêtes tenues à 9 blocs de l'arrière au plus sont attachées à l'arrière de la caisse (`maxLeashed` au plus, 4 par défaut ; plus loin, la laisse vanilla casserait : elles restent au joueur) ; la laisse reste en main ; la corde vanilla va au seuil de la porte arrière et tourne avec la caisse. |
| Clic droit sur une bête attachée (main vide ou laisse) | Sa laisse revient dans la main du joueur, comme d'une clôture (le propriétaire ou un joueur qui a le droit de monter). |
| Laisse en main, des bêtes tenues, Maj + clic droit sur la caravane | Celles qui peuvent monter s'assoient à l'intérieur (places 1 à 4, jamais la banquette du cocher) ; leur laisse est rendue (sauf en créatif). Une bête trop grande reste tenue, le joueur lit « attachez-la derrière ». |
| Laisse en main, aucune bête tenue, Maj + clic droit | Le villageois le plus proche (4 blocs) monte ; sans villageois, la malle s'ouvre comme avant. |
| Le propriétaire, main vide, Maj + clic droit sur la porte arrière, des passagers à bord | Les passagers descendent à la porte, derrière la caisse. Ailleurs sur la caisse, ou sans passager : la malle, comme avant. |

### Bêtes attachées derrière

- **Places** : une rangée centrée derrière la caisse (0,45 bloc après l'arrière, 0,15 bloc entre deux bêtes) ; deux
  rangées quand elles ne tiennent pas côte à côte (des chevaux). Toutes restent sous la distance élastique de la laisse
  vanilla : elle ne les traîne pas.
- **Marche** : chaque bête va à sa place par sa propre navigation (un peu en avant de la place quand la caravane roule),
  à la vitesse qu'il faut pour suivre l'allure, chemin redemandé toutes les 5 ticks au plus. Le mixin optionnel
  `medievalships.caravanes.betes.mixins.json` remplace, pour les seules bêtes attachées à une caravane, la marche
  vanilla vers le porteur (le milieu de la caravane) ; s'il ne s'applique pas, la laisse vanilla tire comme pour un
  bateau (repli).
- **Retard** : à plus de 9 blocs de sa place (la laisse vanilla casse à 12), la bête est ramenée à sa place, sur le sol
  libre, hors de la caisse.
- Un chien ou un chat à qui l'on a dit de s'asseoir reste assis (règle vanilla) : si la caravane part, sa laisse casse
  et tombe en objet, comme d'une clôture.
- **Allure plafonnée** : une bête attachée au moins, le palier ne dépasse pas `leashedMaxTier` (le trot par défaut) :
  l'appui de trop est annulé, le cocher le dit et le conducteur le lit dans la barre d'action ; en mode « maintenir »,
  la vitesse est plafonnée à celle de ce palier. Le HUD montre une laisse et le nombre de bêtes au-dessus des fers à
  cheval, et un cadenas sur chaque fer interdit (`cargoHud`).
- **Fin** (renvoi, déconnexion, caravane retirée, réglage coupé en jeu) : chaque laisse revient au propriétaire s'il est
  là (connecté, même monde, à 10 blocs de la bête, pas spectateur, pas en train de partir), sinon elle tombe en objet
  laisse aux pieds de la bête. Une bête dont le chunk s'est déchargé retrouve sa caravane à son retour (adoptée), ou
  lâche sa laisse d'elle-même (règle vanilla).

**Ni perdue ni doublée** : attacher et détacher font passer la laisse d'un porteur à l'autre (aucun objet créé ni
consommé) ; une bête qui monte rend une laisse au joueur (sauf en créatif, comme vanilla), et si elle ne peut pas monter
elle reste au joueur ; à la fin, une laisse rendue **ou** tombée par bête, jamais les deux. Le test en jeu compte les
laisses (inventaire, bêtes en laisse, objets au sol) à chaque étape.

### Passagers qui ne sont pas des joueurs

- **Qui** : les villageois et marchands ambulants, et les animaux de 0,8 bloc de large et 1 bloc de haut au plus
  (chiens, chats, renards, perroquets, poules, lapins...) ; jamais un monstre, jamais une bête aquatique.
- **Où** : les places intérieures 1 à 4 seulement. Les joueurs d'abord : un joueur qui monte dans une caravane dont les
  places sont prises par des bêtes en fait descendre une (elle descend à côté) ; la banquette n'est jamais prise. Pour
  les joueurs, `canAddPassenger`, le choix des places, la malle et les portes ne changent pas.
- Chiens, chats et perroquets sont assis à bord ; en descendant, ils se relèvent, sauf s'ils étaient assis avant.
- Une créature qui vient de descendre ne remonte qu'au bout de 3 secondes (règle vanilla de toutes les montures).
- **Le propriétaire loin** (plus de `passengersStayRange` blocs, 48 par défaut), déconnecté ou dans un autre monde : la
  caravane dépose ses passagers (vérifié chaque seconde). Au renvoi, ils descendent à côté, comme les joueurs.

### Villages

- Seulement quand la caravane roule, dans un village (un point d'intérêt de village occupé près d'elle), un balayage
  par seconde, borné à 16 blocs et 16 villageois.
- Les villageois tournent la tête vers elle.
- Deux enfants au plus courent à côté quelques secondes (6 à 8), à 2,5 blocs du flanc, jamais à moins de 1,4 bloc de
  la caisse ; ils s'arrêtent à la fin de leur course, hors du village ou quand la caravane s'arrête.
- Lien de 5 cœurs : un golem de fer proche tend sa fleur au cheval quelques secondes (une fois toutes les 3 minutes par
  caravane au plus).
- Le cocher en parle : 13 phrases en 5 situations (`TIED` « betes », `CAPPED` « plafond », `BOARDED` « passager »,
  `CHILDREN` « enfants », `GOLEM` « golem »), en français dans toutes les langues.

### API et événements (`fr.medievalships.caravan.CaravanCargo`, côté serveur)

| Événement | Quand |
|---|---|
| `ANIMAL_TIED` : `void onAnimalTied(CaravanEntity caravan, @Nullable UUID owner, ServerPlayerEntity player, MobEntity animal)` | Une bête vient d'être attachée derrière (une fois par bête). |
| `MOB_BOARDED` : `void onMobBoarded(CaravanEntity caravan, @Nullable UUID owner, ServerPlayerEntity player, MobEntity mob, int seat)` | Une créature vient de monter (`seat` : sa place, 1 à 4). |

| Méthode | Effet |
|---|---|
| `caravane.cargo().tiedNow()` | Les bêtes attachées en ce moment. |
| `caravane.cargo().riders()` | Le nombre de créatures à bord (pas les joueurs). |
| `CaravanCargo.eligible(entité)` | Cette créature peut-elle s'asseoir à l'intérieur ? |
| `caravane.cargoPacked()` | Bêtes attachées, palier permis et créatures à bord, synchronisés (`CaravanCargoRules.tied/tier/riders`). |

### Réglages 1.47.0 (`server.caravanes`)

| Clé | Lu par | Défaut | Effet (bornes) |
|---|---|---|---|
| `leashBeasts` | serveur | `true` | Bêtes attachées derrière (`false` en jeu : les laisses reviennent ou tombent). |
| `maxLeashed` | serveur | `4` | Bêtes attachées à la fois (0–8 ; 0 = aucune). |
| `leashedMaxTier` | serveur | `2` | Palier le plus haut avec des bêtes attachées (1 le pas, 2 le trot, 3 le galop = pas de plafond). |
| `mobPassengers` | serveur | `true` | Villageois et petites bêtes à bord. |
| `passengersStayRange` | serveur | `48` | Au-delà, en blocs, la caravane dépose ses passagers (16–128). |
| `villageLife` | serveur | `true` | Têtes tournées, enfants qui courent, fleur du golem. |
| `cargoHud` | client | `true` | La laisse, le nombre de bêtes et les cadenas dans le HUD du conducteur. |

Les messages sont en français dans toutes les langues. Sons vanilla (nœud de laisse posé et défait). Icône du HUD
dessinée pour le dépôt (`textures/gui/laisse_caravane.png`).

### Ce qui n'est pas fait (1.47.0)

- Les flèches plantées dans le cheval (facultatif) : pas faites.
- La caravane n'est jamais sauvegardée : si le serveur plante avec des créatures à bord, elles sont perdues avec elle.
  Un arrêt normal déconnecte les joueurs d'abord (renvoi : elles descendent), et le propriétaire loin les fait descendre.
- Un joueur qui fait descendre une bête pour prendre sa place : vérifié par JUnit seulement (le test en jeu n'a qu'un
  joueur, et le propriétaire prend la banquette).

## Armure du cheval (1.48.0)

Les 10 armures sont des caparaçons de tournoi de thème (drap de tissu qui suit la silhouette et 19 pans fins par
flanc, un grand motif brodé par flanc, couvre-crinière, poitrail, selle basse, chanfrein fin), détaillées dans
`docs/CARAVANES_CHEVAUX.md` (§3 et §9). Les pans flottent avec l'allure (vitesse,
foulée, virages, amortis), jusqu'à la distance des détails ; au-delà ils pendent.

- **`/caravane armure`** (tout joueur, pour son cheval) : seul, affiche l'armure portée et la liste des styles.
- **`/caravane armure <style>`** : `royale`, `guerrier`, `druide`, `arcanique`, `ingenieur`, `industrielle`, `ruines`,
  `corsaire`, `archimage`, `chasseur_dragons` (autocomplétion ; le nom français, « Barde royale », marche aussi). Vos
  10 caravanes la portent, celles qui sont dehors tout de suite.
- **`/caravane armure auto`** : chacune la sienne (par défaut) ; **`/caravane armure aucune`** : cheval sans armure.
- Sauvegardé par propriétaire avec ses autres données (`data/medievalships_caravanes.dat`, comme la robe), synchronisé
  à tous les joueurs proches (une donnée suivie de l'entité) ; `/caravane cheval` dit l'armure portée.

| Clé (`server.caravanes`) | Lu par | Défaut | Effet |
|---|---|---|---|
| `armorChoice` | serveur et client | `true` | Le choix de l'armure est permis ; `false` : `/caravane armure <style>` est refusé et chaque cheval porte celle de sa caravane (les choix restent sauvegardés). |
| `armorCloth` | client | `true` | Les pans de tissu flottent avec l'allure ; `false` : ils pendent. |

### Armures, troisième passe (1.49.2)

Les 10 armures sont refaites en vraies bardes de tournoi qui habillent tout le cheval (générateur
`tools/caravanes_chevaux/armures.py`, détails dans `docs/CARAVANES_CHEVAUX.md` §2, §3, §6 et §9) :

- **caparaçon coupé à la selle** : devant, le poitrail (plein sur les côtés, ouvert entre les antérieurs, une bricole
  en travers) et les épaules ; derrière, un dôme de croupe en marches douces qui descend vers un panneau arrière, fente
  bordée pour la queue (évasée en haut) ; les flancs tombent en **20 pans** par côté, bas découpé sous une bordure du
  thème ;
- **couvre-crinière** profond des deux côtés, avec sa crête (drap, lames d'acier ou écailles) ;
- **tête** : testière de drap percée pour les yeux, ou chanfrein (acier, cuir, os) à garde-joues ; ornement du thème
  (fleuron, pointe, bois de cerf, cristal, lunettes, évent, plumes, boussole, cornes), aucun fanion ;
- **selle de guerre** (arçon, troussequin enveloppant, quartiers, étrivières, étriers, sangle) sur un tapis ;
- **textures** (256 × 256) : plis, semis de petits motifs, champs partis, hermine, bordures brodées, métal à reflets et
  rivets, écailles, lamelles, usure.

Une forme par thème :

| Armure | Tête | Encolure | Poitrail, épaules | Croupe | Bas |
|---|---|---|---|---|---|
| Royale | testière, fleuron | drap | drap | drap semé de lys | arrondi, hermine, glands |
| Guerrier | chanfrein d'acier, pointe | lames | acier riveté | acier riveté, flançois | jupe courte en pointes |
| Druide | testière, bois de cerf | drap | écorce | drap semé de feuilles | feuilles, lierre, glands |
| Arcanique | testière, cristal, yeux lumineux | drap | drap | drap, runes lumineuses | pointes, runes |
| Ingénieur | cuir, lunettes | drap | drap, sangles | drap | carré, clous |
| Caravane industrielle | chanfrein, évent lumineux | lames | acier | lamelles (pans aussi), évents | lames |
| Ruines | testière, plumes | drap usé | drap usé | drap usé, spirale | déchiré |
| Corsaire | testière, boussole | drap | drap parti | drap parti noir et rouge | pointes, clous, glands |
| Archimage | testière, cristal | drap | drap | drap semé d'étoiles et de lunes | vagues, glands |
| Chasseur de dragons | chanfrein d'os, cornes | écailles | écailles | écailles | crocs |

Commandes, réglages et sauvegarde ne changent pas (`/caravane armure`, `armorChoice`, `armorCloth`, donnée suivie
`ARMOR_148C`, distance des détails). Un seul changement de comportement : **bardé, le cheval externe ne fouette plus de
la queue à l'arrêt** (l'extra `TailSwish` cède la place à `Sniff`). Son tronçon de queue (10 px) part presque en
travers dans `TailSwish` et passerait à travers le panneau arrière (jusqu'à 1,26 px). Le cheval de secours garde ce
geste : son tronçon, court, passe dans la fente évasée. Sans armure, rien ne change.

Coût (mesuré en local, cheval de secours au galop, pans posés à chaque image) : 489 → 799 quads par cheval et par image
en moyenne (+63 %), 23 → 32 µs de calcul par cheval et par image, pose du cheval comprise (+35 %). Les textures passent
de 135 à 286 Ko au total (PNG, toujours 256 × 256). Le code qui dessine les armures n'a pas changé : rien n'est alloué par image.

Pas vu en jeu sur le cheval externe : la CI ne l'a pas. Les captures en jeu (`caravanes_1492_arret`,
`caravanes_1492_arret_arriere`, `caravanes_1492_galop_arriere`, `caravanes_1492_bivouac`, `caravanes_1492_bivouac_2`)
montrent le cheval de secours. Le test en jeu ciblé passe sur les quatre variantes (vanilla, lithium, decor, sodium),
en solo et sur serveur dédié.

### Armures, quatrième passe (1.49.4)

Les 10 bardes gardent leur coupe de la 1.49.2. Cette passe change leur tombé, le dessus vu depuis le banc et le
harnais (générateur `tools/caravanes_chevaux/armures.py`, détails dans `docs/CARAVANES_CHEVAUX.md` §1.10 et §9) :

- **Drap en cloche.** Le caparaçon reste près du corps en haut. Les 20 pans de chaque flanc s'écartent ensuite vers le
  bas, de 11° sous le ventre à 17° devant le genou et 16° devant le jarret. L'ourlet descend plus bas près des
  membres que sous le ventre : 1,4 à 2,0 px plus bas devant, 1,0 à 1,6 px derrière, selon le thème. Il n'est plus
  droit.
- **En mouvement** (`ArmorCloth`) :
  - les pans devant chaque membre s'ouvrent et s'inclinent quand ce membre avance (lu sur le squelette du cheval, à
    chaque image) ;
  - le drap ondule au pas, avec un léger retard sur la foulée ;
  - au galop, il flotte (jusqu'à 3,5° de plus, 0,85 oscillation par seconde) ;
  - les franges, peintes au bas des pans, suivent leur pan.
- **Vu depuis le banc.**
  - Sur la croupe : une croupière (courroie le long de l'épine, médaillon et boucle) et ses deux branches de cuir
    peintes. La royale porte un lys sur chaque hanche, l'archimage une étoile.
  - Sur la testière, un **cimier** par thème : plumes (royale, ruines, corsaire), crins (guerrier), feuilles
    (druide), cristal (arcanique), engrenage (ingénieur), étoile (archimage), crête d'os (chasseur de dragons). La
    caravane industrielle a une petite cheminée à feu.
  - Le cimier est fait de deux plans croisés. Aucun tissu sur une hampe.
  - La plume de la parure 1.47 n'est plus posée sous un cimier.
- **Harnais.**
  - Bride (montants, muserolle sur les testières) et rênes aux couleurs du thème.
  - Poitrail à médaillon et clochettes (sauf sur les poitrails d'acier).
  - Croupière.
  - Étriers et tapis de selle débordant (depuis la 1.49.2).
- **Matières.**
  - Ombres de plis peintes : creux sombres, arêtes claires, plus marquées vers le bas.
  - Galons brodés en deux tons, en chevrons. Franges sur la royale, l'ingénieur et le corsaire ; glands sur la royale,
    le druide, le corsaire et l'archimage.
  - Métal à reflets et rivets, coutures, bords de cuir.
  - Les textures restent en 256 × 256. Le 512 × 512 n'a pas été essayé : il prendrait 4 fois la mémoire de texture,
    et la mise en page des faces et les peintres du générateur travaillent au texel près.
- **La nuit.** Certaines pièces sont `glow*` (pleine lumière, comme les lanternes) et luisent dans le noir :
  - arcanique et archimage : cimier, médaillons du poitrail, gemme de la croupière ;
  - ruines : médaillons du poitrail, gemme de la croupière ;
  - caravane industrielle : feu de la cheminée, gemme de la croupière.
- **Patine (1.49.1).** La boue et la poussière salissent le bas des pans et du caparaçon. La neige blanchit le
  dessus de la croupe, la selle et le cimier. C'est une couche de plus dessinée par la patine de la caravane
  (`CaravanPatinaView`, `PatinaEmitter`), avec les mêmes niveaux. Il n'y a aucune nouvelle donnée suivie.
- **Au loin.** Au-delà de la distance des détails, chaque barde est dessinée allégée : sans bride, clochettes,
  médaillons, étriers, glands ni pièces de moins de 0,5 px, avec des pans figés.

Commandes, réglages et sauvegarde ne changent pas : `/caravane armure`, `armorChoice`, `armorCloth`, la donnée
suivie `ARMOR_148C` et la distance des détails. La vue de pilotage n'a pas été touchée. Le campement (cheval loin
des brancards, foin et abreuvoir) n'a pas été touché non plus.

Coût, mesuré en local (cheval de secours au galop, pans posés à chaque image, puits vide, meilleur de 5 × 6000
images, même machine et même séance pour avant et après) :

| | quads par cheval et par image | µs par cheval et par image (pose du cheval comprise) |
|---|---|---|
| 1.49.2 | 799 | 38,2 |
| 1.49.4, dans la distance des détails | 886 (+11 %) | 41,9 (+10 %) |
| 1.49.4, au loin (allégée, pans figés) | 718 (−10 % sur la 1.49.2) | 28,9 (−24 %) |

Cette machine est plus lente que celle de la 1.49.2 : les bardes 1.49.2 y prennent 38,2 µs, contre 31,5 µs publiés
alors. À l'échelle de la 1.49.2, la 1.49.4 prend donc environ 35 µs au galop. Mesurée ici, elle dépasse de 2 µs
le seuil d'environ 40 µs ; l'écart de mesure d'une série à l'autre est de ±1 µs. Le surcoût vient des faces
(+11 %), pas du calcul du drap : l'ouverture devant les membres et le flottement ne se voient pas dans la mesure.
Avec boue ou neige, la couche de patine de la barde redessine les mêmes faces, dans la distance des détails
seulement. Rien n'est alloué par image, sauf les petits tableaux de `HorseRig.armorTransform`, comme pour la passe
de la barde elle-même. PNG : 286 → 328 Ko au total (après `tools/pngopt.py`).

Captures en jeu, toutes du cheval de secours :
- `caravanes_1494_arret` (attelé à l'arrêt) et `caravanes_1494_dessus` (de haut, devant et à gauche) ;
- la vraie vue de pilotage, sans aucun réglage changé : `caravanes_1494_pilote` (à l'arrêt),
  `caravanes_1494_pilote_cote` (tournée par le regard libre), `caravanes_1494_pilote_galop` (au galop) et
  `caravanes_1494_pilote_virage` (dans un virage à gauche) ;
- `caravanes_1494_nuit` (barde archimage) ;
- `caravanes_1494_boue` et `caravanes_1494_neige` ;
- `caravanes_1494_broute` (au bivouac).

La CI ne montre que le cheval de secours : le cheval externe n'y est pas. Résultats :
- Build vert, JUnit compris ;
- test en jeu ciblé vert sur les quatre variantes (vanilla, lithium, decor, sodium), en solo et sur serveur dédié ;
- il a été lancé deux fois, la seconde pour reprendre les captures de dessus, de neige, de nuit et de boue.

Depuis la vraie vue de pilotage, la caméra passe par-dessus le toit de la caravane royale. La caravane cache alors
presque tout le cheval : à l'arrêt, au galop, dans le virage du test, et même tournée de 360 px par le regard libre.
Le dessus de la barde se voit à pied (`caravanes_1494_dessus`, `caravanes_1494_neige`). Le cheval bardé n'a pas
brouté pendant les 45 s du test en solo sur decor et sodium : pas de capture `caravanes_1494_broute` pour ces deux
cas, mais une sur serveur dédié.

### Bordures du toit et regard du cocher (1.48.1)

**Bordures du toit** (os `tissu_*` et `rideau_*` des 10 caravanes, modèle complet et LOD). Avant, tous les pans
tournaient autour du même axe avec une sinusoïde symétrique : ceux des côtés basculaient dans leur propre plan, dans un
sens puis dans l'autre. Désormais (`client/model/CaravanCloth`, pur, lu une fois au chargement) :

- **Lu sur la géométrie** : l'axe le plus mince du pan donne son orientation (côté, avant ou arrière), le côté se lit sur
  le pivot par rapport au milieu de l'os parent, la charnière est le bord haut (le pivot s'il est plus haut). La place libre
  vers l'extérieur (et vers l'intérieur pour l'avant et l'arrière) est mesurée contre les faces voisines de la caisse et du
  toit : un pan ne rentre jamais dedans (au plus 34° dehors, 26° dedans ; les rideaux, plus lourds, 8°).
- **Mouvement** : chaque pan pivote autour de son bord haut, vers l'extérieur seulement. Il s'évase avec la vitesse
  (≈ 7° au pas, ≈ 25° au galop), traîne vers l'arrière (devant : rabattu vers l'arrière ; derrière : soulevé vers
  l'arrière ; côtés : évasement, inclinaison et ondulation), s'ouvre plus du côté extérieur d'un virage, saute aux cahots
  et aux à-coups (vitesses, éperons). Un ressort amorti par caravane (`CaravanCloth.Swing`, pas fixe 1/120 s) : pas de
  saccade. À l'arrêt, il pend avec un léger balancement. Les deux côtés sont en miroir. Rien d'alloué par image.
- **Pivots** : aucun pivot mal placé dans les modèles complets (tous à moins de 1 px du bord haut). Dans les LOD des
  caravanes 6–10 (industrielle, ruines, corsaire, archimage), `tissu_2` a son pivot 9–10 px au-dessus de sa géométrie (le
  LOD a retiré la bande haute ; le pivot est celui du modèle complet, gardé comme charnière). Le LOD du druide a
  `tissu_liane_av1`, `_av3`, `_av5` vides (ignorés).

**Regard du cocher.** En vue caravane, la tête du cocher suivait la caméra. Elle regarde maintenant droit devant, dans
l'axe du cheval, avec au plus un léger regard (10°) dans les virages, la tête un peu baissée sur la route
(`core/caravan/CaravanDriverGaze`). Seul l'état de rendu change : tous les joueurs le voient pareil ; la caméra (élévation,
distance, souris) et ce que vise le joueur pour ses clics ne changent pas. Les gestes 1.44–1.47 (rênes, éperons, sifflet,
frein) s'ajoutent toujours par-dessus.

Tests : JUnit `CaravanClothTest` (orientation et charnière, extérieur seulement, miroir, virage, arrêt, amorti, rien
d'alloué, les 10 caravanes complètes et LOD jamais dans la caisse) et `CaravanDriverGazeTest` ; test en jeu
`CaravanToileGameTest` (scénario `caravanes`) : arrêt, pas, galop, virage à droite lus sur la pose ; captures
`caravanes_1481_*` (côté gauche, côté droit, avant, virage, cocher de côté, de trois quarts et de face) ; tête du cocher lue sur l'état de
rendu, caméra tournée de 90°.

## Airs sifflés complets (1.48.1)

En route, le cocher sifflote de temps en temps **un air entier** (couplet, refrain, reprises et fin, 51 à 77 s), comme
un vrai siffleur : vibrato qui arrive après l'attaque, glissés entre les notes liées, coups de langue, souffle autour
du son, respirations entre les phrases, nuances et ralenti final. Les petits motifs de la 1.44 restent (entre deux
airs, et quand `fullTunes` est à `false`).

### Les airs et leurs sources

Uniquement des mélodies du domaine public ou des compositions originales ; chaque air est **écrit en partition dans
le dépôt** (`tools/audio/airs/<id>.air`) et synthétisé par notre outil. Aucun enregistrement transcrit, aucun
arrangement moderne protégé, aucun fichier audio téléchargé.

| Air (`air.<id>`) | Source | Durée | Taille |
|---|---|---|---|
| Greensleeves (`greensleeves`) | Air anglais anonyme du XVIe siècle (inscrit au registre des libraires de Londres en 1580) ; domaine public. | 58,9 s | 391 Ko |
| Scarborough Fair (`scarborough`) | Ballade traditionnelle anglaise (air dorien de tradition orale) ; domaine public. | 52,5 s | 347 Ko |
| Tempus adest floridum (`tempus_adest`) | Chant de printemps latin du XIIIe siècle publié dans *Piae Cantiones* (1582) ; domaine public. | 63,1 s | 419 Ko |
| Au clair de la lune (`claire_lune`) | Chanson populaire française du XVIIIe siècle ; domaine public. | 56,4 s | 375 Ko |
| Ah ! vous dirai-je, maman (`vous_dirai_je`) | Air populaire français du XVIIIe siècle (publié en 1761) ; domaine public. La variation en croches est une composition originale. | 59,6 s | 396 Ko |
| Drunken Sailor (`drunken_sailor`) | Chant de marins traditionnel anglais (début du XIXe siècle) ; domaine public. | 52,6 s | 351 Ko |
| La gigue du cocher (`gigue_cocher`) | Composition originale pour Medieval Ships (6/8, ré dorien) ; libre de droits. | 52,1 s | 346 Ko |
| La complainte du roulier (`complainte_roulier`) | Composition originale pour Medieval Ships (3/4, la éolien) ; libre de droits. | 77,3 s | 513 Ko |
| Le branle des roulottes (`branle_roulottes`) | Composition originale pour Medieval Ships (4/4, sol mixolydien) ; libre de droits. | 51,5 s | 340 Ko |

Ogg Vorbis mono 32 kHz, ≈ 54 kb/s, 3,4 Mo en tout, `"stream": true` dans `sounds.json` (portée 24 blocs). Sous-titre :
« Le cocher sifflote : Greensleeves », en français dans `fr_fr.json` et `en_us.json`
(`subtitles.medievalships.air.<id>`).

### Partitions et outil

`python3 tools/audio/airs_siffles.py` relit les partitions, les vérifie, rend les 9 `.ogg`
(`assets/medievalships/sounds/airs/`) et ajoute les entrées de `sounds.json` et des langues (rendu déterministe :
mêmes fichiers à chaque fois). Options : `--only <id>`, `--check` (vérifie seulement), `--wav <dossier>`,
`--extraits <dossier>` (25 s de chaque air), `--analyse <dossier>` (durée, débit, crête, clics, justesse de chaque note
mesurée contre la partition, spectrogrammes), `--no-json`.

Format `.air` : un en-tête `clé = valeur` (`titre`, `source`, `mesure`, `temps` en secondes par temps, `transposition`
en demi-tons, `forme` = ordre des sections, `nom!p` pour changer la nuance d'une reprise), puis des sections `[nom]` de
jetons : `C5:2` (note et durée en temps), `r:1` (silence), `_` lié, `'` détaché, `^E5` appoggiature, `@` point d'orgue,
`,` respiration, `!pp` à `!f` nuances, `!rit` ralenti, `|` barre de mesure. Vérifié par l'outil et par JUnit : mesures
pleines, registre 580–2200 Hz, durée 40–120 s, pas de phrase de plus de 9,5 s sans respiration, source indiquée.

### En jeu

- **Le serveur décide**, tout le monde entend : l'air est une ligne du cocher (genre `AIR`) dans la donnée déjà
  synchronisée des paroles ; **aucune nouvelle donnée suivie**.
- Un air seulement de temps en temps : au moins `fullTuneGapSeconds` (150 s) après la fin du précédent, jamais deux à
  la fois, jamais le même deux fois de suite, et tous entendus avant qu'un air revienne (un paquet mélangé).
- Le son **suit la bouche du cocher** (il bouge avec la caravane) ; le geste de la 1.46 suit l'air : main aux lèvres au
  début, tête qui marque la pulsation de l'air (poses précalculées, rien d'alloué par image).
- À la fin, le cheval répond parfois (oreilles, plus rarement un ébrouement).
- **Arrêt propre** (fondu court de 12 ticks sur tous les clients), puis un autre air plus tard :
  - changement de palier, éperon, coup de sifflet (le calme habituel de la 1.44) ;
  - phrase urgente de la 1.46/1.47 (monstres, chute, etc. : priorité 8 et plus) ; une phrase ordinaire (pluie,
    village…) attend la fin de l'air ;
  - le cocher descend ou la banquette est vide ;
  - la caravane est renvoyée ou disparaît (le son s'éteint en fondu au lieu d'être coupé net) ;
  - `fullTunes` passé à `false` pendant un air.

| Clé (`server.caravanes`) | Lu par | Défaut | Effet (bornes) |
|---|---|---|---|
| `fullTunes` | serveur | `true` | Le cocher sifflote aussi des airs complets (`false` : les petits motifs seulement). |
| `fullTuneVolume` | client | `0.8` | Volume des airs complets (0–1), en plus du volume des sons. |
| `fullTuneGapSeconds` | serveur | `150` | Temps minimal entre la fin d'un air et le début du suivant (30–1800). |

| API (`CaravanApi`) | Effet |
|---|---|
| `driverAir(caravane, index)` | Le cocher sifflote tout de suite l'air `index` (`CaravanAirs.IDS`, -1 : tiré au sort). |

### Tests (1.48.1)

- JUnit `CaravanAirsTest` : partitions valides (mesures, registre, respirations, source), fichiers présents, mono,
  débit et durée égale à la table (entêtes Ogg), 4 Mo au plus, sous-titres, paquet sans répétition, 2 h de route
  (tous les airs, jamais deux à la fois, délai respecté), interruptions (pluie qui attend, monstres qui coupent,
  sifflet, cocher descendu), geste sans allocation, réglages.
- En jeu `CaravanAirsGameTest` (dans le test « caravanes ») : un air qui part tout seul en route, entendu sur le client,
  geste actif, son attaché au cocher pendant que la caravane avance ; fondu au changement de palier ; arrêt quand le
  joueur descend, quand la caravane est renvoyée et sur une phrase urgente. Capture `caravanes_1481_air_siffle`.

### Ce qui n'est pas fait (1.48.1)

- Un joueur qui arrive à portée au milieu d'un air ne l'entend pas (un son en flux ne se lit pas à partir du milieu) ;
  il entendra le suivant.
- Pas de commande pour choisir un air (l'API `driverAir` le permet).
- L'écoute a été faite par analyse (spectre, justesse, clics, durées) ; le rendu « humain » reste une synthèse.

## Lanternes qui éclairent (1.48.1)

Les lanternes s'allument seules la nuit, dans tous les cas, et éclairent vraiment le sol autour de la caravane.

### Quand elles s'allument

La règle de 1.46.0 ne change pas (lumière du ciel au-dessus du toit, allumées à 10 ou moins, éteintes à 12 ou plus).
Ce qui a été corrigé ou vérifié en 1.48.1 :

- **Tous les cas** : à l'arrêt sans cocher, avec un conducteur seul, avec des passagers ; orage ; sous un toit ou dans
  une grotte ; `doDaylightCycle` à `false` (on lit l'heure du monde, pas son écoulement) ; solo et serveur dédié. La
  décision est prise côté serveur et synchronisée (`LIGHTS`, `LIGHTS_TIME`) : un client qui arrive la nuit voit la
  caravane déjà allumée.
- **Invoquée** : la première décision est prise dès son premier tick. Invoquée de jour, elle n'a plus ses lanternes
  allumées pendant une seconde ; invoquée la nuit, elle est allumée tout de suite.
- **Nether et End** : toujours allumées (`CaravanLanterns.alwaysDark`), sans dépendre de la lumière du ciel.
- **Les dix caravanes, toutes leurs lanternes** : os `lanterne_*`, faces `lit*` et `glow*`, lanternes vanilla
  accrochées.
- **Lanternes vanilla accrochées** : le bloc `minecraft:lantern` n'a pas d'état allumé ; sa flamme est dans sa texture.
  De jour, elle restait donc allumée. Elle est maintenant dessinée éteinte : une lumière tirée vers 7 (ciel) et 0
  (bloc), en suivant l'allumage, lanterne par lanterne. Les bougies gardent `lit=false`.
- **Fenêtres** : leurs vitres lumineuses (`glow*` dont le nom contient `fenet`, `vitre` ou `hublot`, hors intérieur)
  sont éteintes le jour et allumées la nuit, en même temps que la dernière lanterne. Au chargement, elles sont rangées
  dans un groupe enfant `fenetres_<groupe>` de même origine et sans rotation : le modèle est identique, faces comprises.
  Les générateurs ne changent pas.
- **Lanterne intérieure** : toujours allumée la nuit quand quelqu'un est assis dedans. La lanterne `lanterne_6` de
  l'archimage, qui est dans l'intérieur, ne s'allume plus avec celles du dehors.

### La lumière autour de la caravane

- **Trois points de lumière** au plus, des blocs `minecraft:light` invisibles posés côté serveur. Le premier est au
  centre des lanternes de l'avant, le deuxième au centre de celles de l'arrière, entre 1 et 2,5 blocs de haut. Le
  troisième est au milieu de la caisse, à 1 bloc. Au niveau 13 (`lanternLightLevel`), le sol le long des flancs
  reçoit environ 10.
- **Ils suivent la caravane** : la place est recalculée tous les 4 ticks. Un bloc n'est déplacé que si sa case
  change : à l'arrêt, rien n'est écrit.
- **Seulement dans l'air** : jamais à la place d'un bloc, d'eau, d'une couche de neige, d'une plante ou d'une toile
  d'araignée. Si la case est prise, on essaie un bloc plus haut, un plus bas, puis deux plus haut ; sinon ce point
  reste éteint et on réessaie toutes les 2 s.
- **Sans mise à jour des voisins** (`NOTIFY_LISTENERS | FORCE_STATE`) : aucun observateur, aucune redstone, aucun
  comparateur n'est déclenché. Seule la lumière est recalculée.
- **Protection** : on ne pose que là où le propriétaire de la caravane pourrait modifier le monde
  (`World#canEntityModifyAt` : protection du spawn, bordure du monde, et les mods de protection qui y répondent).
  Les mods qui ne passent pas par ce contrôle ne sont pas consultés.
- **Un bloc posé par un joueur** dans la case d'une lumière n'est jamais touché : la lumière est oubliée, puis
  reposée ailleurs.
- **Tout est retiré** quand les lanternes s'éteignent, au renvoi, à la mort ou à la disparition de la caravane, quand
  son propriétaire se déconnecte, à l'arrêt du serveur, au déchargement de son chunk et quand `lanternLight` passe à
  `false`. On ne retire un bloc que si c'est encore notre lumière. Une lumière posée dans de l'eau rend l'eau, et les
  liquides voisins reprennent leur cours.
- **Filet de sécurité** : chaque case posée est notée dans les données des caravanes
  (`data/medievalships_caravanes.dat`, `lanternLights` : dimension → `"x,y,z"` → niveau). Après un plantage, les
  cases notées sont nettoyées au démarrage, dès que leur chunk est chargé (vérifié toutes les 2 s, 64 au plus à la
  fois). Une case dont le chunk n'est pas chargé au moment du retrait est gardée de la même façon.
- **Aucune nouvelle donnée suivie** de l'entité : les clients reçoivent les blocs de lumière comme tout bloc.
- **Coût** : tous les 4 ticks, trois positions par caravane allumée. Une écriture de bloc seulement quand une case
  change (au plus 2 × 3 par déplacement d'un bloc). Une vérification toutes les 2 s. Rien de jour.

| Clé (`server.caravanes`) | Lu par | Défaut | Effet |
|---|---|---|---|
| `lanternLight` | serveur | `true` | Les lanternes allumées éclairent le sol (blocs de lumière invisibles) ; `false` : aucun bloc posé, ceux qui sont là sont retirés. |
| `lanternLightLevel` | serveur | `13` | Niveau des blocs de lumière (1–15). |

## Bivouac (1.49.0)

<!-- 1.49.0 (équipe B) -->

À l'arrêt, la caravane monte le camp : le cheval est dételé et broute au bout de sa longe, un auvent se déroule sur le
flanc, un vrai feu de camp s'allume devant. On y cuit à manger, le cocher s'assoit près du feu et, la nuit, on dort dans
la caisse. Quand on repart, tout se replie et rien ne reste dans le monde.

### Monter le camp

- **Le geste** : Maj + clic droit, main vide, sur le cheval, par le propriétaire. Ailleurs sur la caisse, Maj + clic
  droit ouvre toujours la malle.
- **La commande** : `/caravane camp` monte le camp, ou le lève s'il est monté (tout joueur, pour sa propre caravane, à
  moins de 48 blocs).
- **Conditions** : la caravane est arrêtée, elle ne vient pas à un coup de sifflet, elle n'a pas les roues dans l'eau.
  Sinon, un message dit pourquoi (« Arrêtez d'abord la caravane. », « Impossible de camper les pieds dans l'eau. »…).
- **Pendant le camp, la caravane ne bouge plus** : Avancer et Reculer ne font rien, aucun pas n'est pris
  (« Patience : le cheval n'est pas encore attelé. » pendant le repli). Message au montage : « Le camp est monté : la
  caravane ne bouge plus. Montez sur le banc pour lever le camp. »

### Le cheval dételé

- Il sort des brancards en marchant tout droit devant lui, puis va et vient au bout d'une longe de 4,5 blocs attachée
  à un piquet planté de l'autre côté de l'auvent, près de l'avant.
- **Il broute** là où il y a de l'herbe (bloc d'herbe, mousse, herbe courte ou haute, fougère) : la tête au sol, avec
  le bruit du cheval qui mange. Le modèle du cheval n'a pas d'animation pour cela : une animation procédurale baisse
  le cou et la tête (le mors à environ 0,6 bloc du sol), et elle prendrait l'animation `EatingLoop` d'un modèle qui en
  aurait une.
- **Il boit** quand de l'eau est à côté d'une place à sa portée (il se tourne vers elle).
- Il ne passe jamais dans la caisse, les brancards, sous l'auvent, sur le feu ; il ne traverse pas un mur, un trou ou
  de l'eau (il choisit alors une autre place). Son pas suit sa vraie vitesse.
- Les brancards se posent au sol pendant qu'il en sort et se relèvent quand il recule dedans ; l'essieu avant reste
  braqué comme il était ; les rênes ne sont plus dessinées, la longe va du piquet au mors.
- Près de la caisse, le cheval dételé reste solide là où il est ; plus loin, la boîte de l'entité (inchangée) ne le
  couvre plus et on le traverse.

### L'auvent

- **Dessiné par le client** à partir des boîtes de la caisse (aucun modèle, aucun bloc) : la hauteur des parois, leur
  longueur et la largeur de la caisse donnent le bord du toit, la longueur (3,6 blocs au plus), la profondeur
  (2,6 blocs) et la hauteur des deux mâts (2,1 blocs au plus).
- **Le côté** : celui dont le sol est le plus dégagé (mâts, toile, feu) ; la gauche quand les deux le sont. Les portes
  des caravanes sont au bout de la caisse, jamais sur un flanc : l'auvent ne bouche jamais la porte.
- **La toile** : rayée de la couleur de la bâche de la caravane (la couleur moyenne de sa texture, un peu éclaircie)
  ou de sa teinture 1.47, et de crème ; elle s'affaisse un peu entre le toit et le bord ; un lambrequin festonné pend
  au bord ; deux haubans tiennent les mâts.
- **Animation** : elle se déroule depuis le toit (le rouleau diminue, les mâts avancent avec le bord) en un peu plus de
  2 s après le dételage, et s'enroule en 2 s au repli.

### Le feu

- **Un vrai feu de camp vanilla.** C'est ce qui donne, sans rien refaire, la cuisson (quatre aliments, toutes les
  recettes de feu de camp, celles des mods comprises), la lumière, la fumée et le crépitement. Les autres choix
  (feu dessiné par le client, bloc du mod) auraient demandé de refaire la cuisson et l'inventaire, et de les
  sauvegarder.
- **Posé avec les garde-fous des lumières de 1.48.1** : à 1,8 bloc devant le bord de l'auvent (ou sur la case libre la
  plus proche), seulement dans l'air, sur un bloc plein, là où le propriétaire peut modifier le monde
  (`World#canEntityModifyAt`), hors de la caisse, de l'auvent et du cheval, sans mise à jour des voisins. Sans place
  libre, on réessaie toutes les 5 s.
- **Noté** dans les données des caravanes (`data/medievalships_caravanes.dat`, `campFires149` : dimension →
  `"x,y,z"`). Après un plantage, il est retiré dès que son chunk est chargé ; ce qui cuisait dessus tombe alors au sol
  (comme un feu de camp cassé).
- **Personne ne peut le casser** (« C'est le feu du camp : il s'éteindra quand le camp sera levé. »). Une explosion ou
  la lave qui l'emporte : il est oublié, jamais touché ensuite ; dans ce cas le jeu peut laisser tomber le charbon de
  bois d'un feu de camp cassé.
- **La cuisson** : on pose les aliments à la main comme sur tout feu de camp ; cuits, ils tombent à côté, comme en
  vanilla. Le cocher a ses répliques quand on y pose quelque chose.
- **Au repli**, le feu s'éteint tout de suite (bruit d'extinction, fumée) ; ce qui cuisait encore va dans la malle de
  la caravane, et ce qui ne rentre pas (malle pleine, ou malle désactivée) tombe au sol près du feu. Un message le
  dit.

### Près du feu

- **Le cocher** : le joueur assis sur le banc au montage s'assoit près du feu, sur une bûche (dessinée par le client)
  tournée vers le feu. Plus tard, un clic droit main vide sur le feu y assoit le propriétaire ou un joueur autorisé à
  monter, si la place est libre.
- **Il ne conduit pas** : pas de vue de pilotage, pas de HUD des pas, pas de bruit de conduite ; il est assis comme un
  passager. Maj le relève, à côté de sa bûche.
- **La vie du camp** : six situations de répliques (`bivouac`, `feu`, `cuisine`, `veillee`, `repli`, `nuit`), en
  français dans `fr_fr` et `en_us`, et le cocher assis près du feu siffle ses airs de temps en temps (toutes les 1 à
  2,5 min). Sa bulle flotte au-dessus de lui, près du feu.

### Dormir dans la caravane

- **La nuit (ou par orage), dans le monde normal**, un clic droit sur l'intérieur de la caisse (pas sur le banc)
  allonge le joueur dedans, deux au plus. Il compte pour passer la nuit comme dans un lit ; son point de réapparition
  ne change pas.
- **Refus** : des monstres en colère tout près (message du lit vanilla) ; le Nether ou l'End (« On ne dort à la belle
  étoile que dans le monde normal. ») ; plus de place.
- Au réveil, il se lève sous l'auvent. Il est réveillé si le camp se replie.
- **Le jour**, le même clic donne une place assise à l'intérieur, jamais le banc (le propriétaire lèverait le camp).
- **Fait avec les événements de sommeil de Fabric**, sans mixin : rien n'est posé dans le monde, aucun lit. Côté
  client, le joueur couché n'est pas poussé hors de la caisse.

### Lever le camp

- **Quand** : le propriétaire (ou un joueur) monte sur le banc ; un coup de sifflet (la caravane vient ensuite, une fois
  le cheval attelé) ; `/caravane camp` ; le propriétaire à plus de 48 blocs ou dans un autre monde ; la route ou
  « suis-moi » qui démarre ; `camp` passé à `false`.
- **Comment** : le feu s'éteint, l'auvent s'enroule, le cheval revient au bout des brancards (en passant par son
  piquet quand la caisse est sur son chemin), se retourne et recule dedans. Au plus 20 s ; ensuite il est remis dans les brancards quoi qu'il arrive. « Le camp est levé : le cheval est
  attelé. »
- **Tout de suite**, sans animation : au renvoi, à la disparition de la caravane, au déchargement de son chunk, à la
  déconnexion du propriétaire, à l'arrêt du serveur.
- **Rien ne reste** : le feu était le seul bloc ; l'auvent, les mâts, le piquet, la longe et la bûche ne sont que
  dessinés. Le camp n'est pas sauvegardé avec la caravane (elle ne l'est pas non plus).

### Données suivies et coût

- **Deux données suivies** ajoutées à la fin de l'entité : `CAMP_149B` (long : phase, côté, cocher près du feu, feu et
  sa case, hauteur du piquet, début de la phase) et `CAMP_HORSE_149B` (long : place, hauteur, cap et activité du
  cheval dételé). Une seule écriture par tick pendant le camp ; rien hors du camp.
- **Serveur** : le pas du cheval (quelques lectures de blocs à chaque nouvelle place), le feu (une lecture toutes les
  2 s), le nettoyage (toutes les 2 s, seulement s'il reste un feu d'avant un plantage).
- **Client** : une soixantaine de quadrilatères pour l'auvent et les cordes, trois blocs dessinés (mâts, piquet) et
  une bûche, seulement pendant le camp.

| Clé (`server.caravanes`) | Lu par | Défaut | Effet |
|---|---|---|---|
| `camp` | serveur | `true` | Le bivouac (geste, commande) ; `false` : impossible, et un camp monté se replie. |
| `campFire` | serveur | `true` | Le feu de camp ; `false` : pas de feu (celui qui brûle s'éteint). |
| `campSleep` | serveur | `true` | Dormir dans la caravane la nuit ; `false` : le clic donne une place assise. |

### Tests (1.49.0)

- **JUnit** : `CaravanCampTest` (états compactés, disposition des dix caravanes des deux côtés, sortie des brancards,
  déroulé de l'auvent, pas, demi-tour et recul du cheval, choix de l'herbe et de l'eau, banc ou intérieur, couleurs),
  `HorseGrazeAnimTest` (le mors descend près du sol, seuls le cou et la tête bougent), `CaravanRigShaftsTest` (les
  brancards des dix caravanes se posent au sol et reviennent).
- **En jeu** (`CaravanBivouacGameTest`, scénario `caravanes`, solo et serveur dédié, sur une bande d'herbe avec une
  mare) : montage par le vrai Maj + clic droit sur le cheval (la malle ne s'ouvre pas), cheval hors des brancards à
  portée de son piquet, broute ou boit, auvent dessiné, feu allumé et éclairant, vu du client, incassable, cuisson,
  assis près du feu sans conduire, couché la nuit et nuit passée, place assise le jour, caravane immobile, repli par
  le vrai clic sur le banc (vivres dans la malle, cheval attelé, aucun feu restant), par le sifflet, par la commande,
  en s'éloignant, au renvoi, réglage coupé, feu d'un plantage retiré. Captures : `caravanes_149_b_montage`,
  `caravanes_149_b_camp_jour`, `caravanes_149_b_auvent`, `caravanes_149_b_camp_nuit`, `caravanes_149_b_feu_nuit`,
  `caravanes_149_b_assis_feu`, `caravanes_149_b_couche`, `caravanes_149_b_repli`.

### Ce qui n'est pas fait (1.49.0)

- Pas d'auvent pour les bateaux ou les charrettes ; un seul auvent, d'un seul côté.
- Pas de son propre pour le feu ou le cheval : ceux du jeu (feu de camp, cheval qui mange, longe).
- Le cheval dételé ne réagit pas aux monstres (il ne fuit pas) et ne peut pas être monté.
- Loin de la caisse, le cheval dételé n'est plus solide et ne se clique plus (on ne le nourrit qu'attelé ou tout près).
- Le camp n'est pas gardé quand la caravane est déchargée : rechargée, elle est attelée.

### Campement meublé (1.49.3)

<!-- 1.49.2 (équipe B) -->

Le camp se meuble : un lit de camp, des tonneaux, une petite table, des sièges autour du feu, une marmite ou une broche,
du foin et un abreuvoir pour le cheval, un tapis, une lanterne, une corde à linge. Tout est **dessiné par le client**
(blocs et objets du jeu, rien d'un autre mod) ; le feu reste le seul vrai bloc. Les pièces sortent l'une après l'autre au
montage (avec un petit rebond) et rentrent avant que l'auvent ne s'enroule.

- **La disposition** est calculée de la même façon par le serveur et par le client, à partir de la caisse, du côté de
  l'auvent, du feu et du piquet (`CaravanCampProps`), avec quelques bits ajoutés à la donnée du camp (meublé, lit, place
  du lit) : aucune donnée suivie nouvelle.
- **Jamais en travers** : rien devant la porte (l'arrière de la caisse), dans les brancards, sur le chemin du cheval, sa
  longe ou son retour aux brancards, ni dans la caisse ; aucune pièce ne se pose sur une autre. Une pièce du feu qui
  tomberait mal est simplement laissée de côté.
- **Solides** : le lit, les tonneaux, la table, le foin, l'abreuvoir, le tas de bois, le billot et les pièces du thème
  (on ne passe pas au travers, on peut monter dessus). Le tapis, la corde à linge, la lanterne, les sièges et la
  marmite ne le sont pas. Ces boîtes ne comptent pas pour les flèches ni pour viser le cheval.
- **Le clic droit** (sans Maj, quoi qu'on tienne en main, à 5 blocs, à pied) sur une pièce, pendant que le camp est monté :

| Pièce | Effet |
|---|---|
| Lit de camp (aux couleurs de la bâche ou de la teinture) | La nuit (ou par orage), dans le monde normal : on s'y allonge, la nuit passe comme dans un lit, le point de réapparition ne change pas. Le jour (ou `campSleep` à `false`) : on s'y assoit. Un seul dormeur. |
| Tonneau de la malle | Ouvre la malle de la caravane (avec ses réglages). |
| Tonneau d'eau | Un seau vide en main : il est rempli. Sinon une gorgée d'eau. |
| Tonneau de bière (sur son chevalet) | Une chope (message, réplique du cocher). |
| Tabourets, bûches autour du feu | On s'assoit, comme un passager (pas de vue de pilotage) ; Maj relève à côté du siège. |
| Marmite, chaudron, broche | Un message selon la pièce et une réplique du cocher. |

- **Le cheval** : de temps en temps, il va manger au foin (derrière son piquet, vers l'extérieur) ou boire à l'abreuvoir
  (au-delà du piquet, dans la longueur de la caisse), tête baissée comme quand il broute ; quand le chemin direct n'est
  pas libre, il passe d'abord par le côté extérieur de son piquet. Il ne s'arrête jamais sur une pièce du mobilier ni ne
  passe au travers.
- **Le cheval reste loin de ses brancards** : il sort à 2 blocs au-delà de leurs bouts (1,7 en 1.49.0) avant de se
  détourner ; ses places sont à 2,4 blocs au moins de la ligne des brancards (de l'attelage à leurs bouts, braqués
  comme ils le sont) et son chemin à 2,3 blocs au moins de sa place attelée (ou ne s'en rapproche pas quand il en
  part) : son corps ne revient jamais devant leurs bouts. En 1.49.0, il pouvait passer ou brouter juste devant (à
  1,8 bloc de sa place attelée). Le piquet, lui, n'a pas bougé.
- **La lanterne** pend à un bras du mât avant de l'auvent. La nuit, quand les lanternes de la caravane sont allumées,
  elle éclaire vraiment : un bloc de lumière posé avec les garde-fous de 1.48.1 (dans l'air, là où le propriétaire peut
  modifier le monde, noté dans le registre des lumières, retiré au repli, rattrapé par le nettoyage après un
  plantage). Elle suit `lanternLight` et `lanternLightLevel`.
- **La broche tourne** quand quelque chose cuit sur le feu ; le chaudron fait des bulles.
- **Selon la caravane** :
  - royale : tapis brodé, lit de chêne noir à tête de lit et couverture dorée, gâteau sur la table, coussins rouges ;
  - druide : tapis de mousse, lit de mousse fleuri, mousse sur les sièges, fougères séchées sur la corde ;
  - ingénieur : établi et outils, tonneau d'huile ; industrielle : enclume, tonneau d'huile ;
  - arcanique : alambic, chaudron vert ; archimage : pupitre et grimoire, chaudron violet ;
  - corsaire : barils de rhum, broche ;
  - guerrier : meule, râtelier d'armes, broche ;
  - chasseur de dragons : râtelier (arbalète), trophée près du feu, broche ;
  - ruines : tout usé, toiles d'araignée.
- **Coût** : la disposition est recalculée seulement quand le camp change (pas à chaque image) ; les pièces sont
  construites une fois, les lumières lues toutes les 10 ticks. Au-delà de la distance des détails des caravanes, seules
  les grandes pièces sont dessinées (un bloc chacune, pas d'objet) ; chaque pièce est écartée hors du champ de vue.
- **Répliques** : trois situations nouvelles (`lit`, `tonneau`, `repas_camp`), en français dans `fr_fr` et `en_us`.

| Clé (`server.caravanes`) | Lu par | Défaut | Effet |
|---|---|---|---|
| `campProps` | serveur | `true` | Le campement meublé ; `false` : le camp de 1.49.0 (ceux qui étaient assis se relèvent). |
| `campBed` | serveur | `true` | Le lit de camp ; `false` : pas de lit (son dormeur se réveille), le reste du mobilier reste. |

**Tests (1.49.2)** : `CaravanCampPropsTest` (aucune pièce sur une autre, porte, brancards et cheval dégagés pour les dix
caravanes, des deux côtés et sous tous les caps, lit sur la grille, boîtes solides et clics, sortie une à une, places
assises compactées, état gardé, le cheval dételé mené pas à pas comme par le serveur : jamais à moins de 2,1 blocs de
sa place attelée, au foin quand on le lui demande) ; en jeu `CaravanCampFurnitureGameTest` (scénario `caravanes`) :
montage meublé, vu du client, lit solide, malle ouverte par le tonneau, seau rempli, bière, assis sur un tabouret puis relevé, assis sur le
lit le jour, cheval au foin et à l'abreuvoir, lanterne éclairante la nuit, nuit sur le lit, repli sans lumière restante,
trois thèmes, réglages coupés. Captures `caravanes_1492_b_*`.

**Pas fait (1.49.2)** : le lit suit la grille des blocs (comme un lit vanilla) : sous un cap en biais, il est de
travers par rapport à la caisse ; pas de selle posée près du cheval ; plusieurs joueurs assis en même temps ne sont pas
essayés en jeu (seulement en JUnit) ; le coût mesuré est celui de la soumission des pièces, pas celui de la carte
graphique.

## Patine, neige et poussière (1.49.0)

Une caravane qui voyage se salit : boue et poussière selon le terrain, neige sur le toit, traces vivantes derrière elle.
Tout reste discret : une caravane propre est dessinée exactement comme en 1.48.1.

### Boue et poussière selon le terrain

Le serveur tient deux niveaux (0 à 1) par caravane, toutes les demi-secondes, d'après le sol sous la première roue
(`CaravanPatina`, logique pure). Le gain est proportionnel aux blocs parcourus ; il ralentit en approchant du plafond.

| Sol sous la roue | Effet | Plafond |
|---|---|---|
| Boue, racines boueuses, terre des âmes (et blocs de mods `*mire*`, `*bog*`) | boue : moitié du chemin restant en ~40 blocs (`MUD_BLOCKS` 60) | 1 |
| Terre, chemin, terre labourée, podzol, mycélium **sous la pluie ou dans un marais** | boue deux fois plus lente | 1 |
| Herbe ou mousse sous la pluie ou dans un marais | boue trois fois plus lente | 0,45 |
| Sable sec | poussière beige (`DUST_BLOCKS` 140) | 1 |
| Sable rouge sec | poussière ocre | 1 |
| Terre ou chemin secs | poussière, 1,5 fois plus lente | 0,7 |
| Gravier sec | poussière, deux fois plus lente | 0,4 |
| Gué sur boue, argile, terre ou herbe | la boue monte (eau brune), la poussière part | 1 |
| Gué sur sable, gravier ou pierre (eau claire) | lave : la boue part en 6 s, la poussière en 4 s | — |
| Pierre, route pavée, herbe sèche, neige… | rien ne s'ajoute ; la boue sèche tombe peu à peu (toute en 900 blocs) | — |

- **Pluie** sur la caravane (pas sous un toit) : la boue part en 5 min, la poussière en 1 min 30.
- **La boue couvre la poussière** : chaque gain de boue retire la moitié de ce gain en poussière.
- **À l'arrêt, au sec**, rien ne bouge : la patine reste.
- **Couleur de la poussière** : elle suit le sable foulé en dernier (beige ou ocre), transmise par un bit.
- **Marais** : un biome dont l'id contient `swamp`, `marsh`, `bog` ou `bayou` compte comme mouillé.
- `patinaSpeed` multiplie tous les gains (0 : plus rien ne s'ajoute, le lavage marche toujours).

### Neige sur le toit

La neige de 1.46.0 (`WEATHER`) est gardée telle quelle : elle monte sous la neige et fond ailleurs. En plus :

- elle se pose aussi sur **les faces du modèle tournées vers le haut** et à l'air libre (toit, rebords, bagages, haut
  des roues), plus épaisse sur les faces bien à plat ;
- **au galop**, elle tombe : une plaque de 0,15 d'un coup quand l'attelage prend le galop, puis le reste en 45 s tant
  qu'il galope. Les clients voient des paquets de neige glisser des bords du toit (particules de bloc de neige, flocons)
  et entendent un bruit sourd de neige qui tombe.

### Ce qu'on voit

- **Une couche par-dessus** la caisse et les jambes du cheval (boue et poussière), une autre pour la neige, translucides,
  en taches nettes et pleines. Huit textures (`textures/misc/patine_1.png` à `patine_8.png`, 256 × 256, sans raccord,
  un pixel de texture par pixel du modèle) taillées dans le même champ d'épaisseur : `patine_k` montre les 12 k % les
  plus épais (de 12 % à 96 %), chacune contenant la précédente. Le niveau choisit la texture : peu de boue, quelques
  taches ; beaucoup, de grandes plaques (les mêmes taches, grandies). L'alpha du sommet ne fait qu'estomper les taches
  en haut de la bande et vers le moyeu des roues : en 1.21.11, les couches d'entité jettent un pixel d'après l'alpha de
  la texture seule, avant la couleur du sommet, si bien que la part couverte ne peut venir que de la texture.
  Au plus fort, la boue couvre 72 % d'une face et la poussière 45 % : le bois et la peinture se voient toujours. La
  neige couvre de la moitié (une trace) à 95 % (épaisse) des faces du haut.
- **Boue** (brun foncé) : une bande pleine sous 0,12 bloc, qui monte avec le niveau jusqu'à la hauteur des roues
  (de 35 % à 100 % de leur haut). Sur les roues, plus épaisse vers la jante, légère au moyeu et sur la moitié intérieure
  des rayons. Sur le cheval, les
  sabots et les canons d'abord, puis les jambes jusqu'aux genoux.
- **Poussière** (beige, ou ocre sur sable rouge) : plus légère et plus haute (jusqu'à 1,5 fois le haut des roues).
- **Neige** (blanc) : sur les faces tournées vers le haut qui ne sont sous rien.
- **Masque calculé au chargement** de chaque modèle (`CaravanPatinaMask`) : os des roues (`roue_*`) et leur hauteur,
  échelle des pixels, carte des hauteurs de la caisse (ce qui est à l'air libre), chaînes des jambes du cheval.
  Rien n'est stocké sur le disque, rien ne change dans les modèles ni dans les générateurs.
- La teinte brune de la boue de 1.46.0 n'est plus mise quand la patine est dessinée (la boue n'est pas peinte deux
  fois). Le mouillé de 1.46.0 ne change pas.
- **Distance** : jusqu'à `detailDistance` (40 blocs par défaut), comme la météo de 1.46.0.
- Le réglage client `mud` (1.46.0) masque toujours la boue ; `roofSnow` masque aussi la neige de la patine.

### Traces vivantes (client)

Particules vanilla, jusqu'à `effectsDistance`, multipliées par `particleChance`, divisées par deux en particules
« Réduites », aucune en « Minimales » ; coupées par `patinaParticles` ou `particles`.

- **Nuage de poussière** au trot et au galop sur un sol sec et meuble (sable, sable rouge, terre ou chemin secs,
  gravier), derrière chaque roue arrière et derrière les sabots : de grosses bouffées vanilla (« poof », un gris clair
  égal) qui montent lentement en restant derrière, et dedans des grains de poussière de la couleur du sol. Plus fourni
  au galop. (La poussière colorée seule changeait de teinte d'une bouffée à l'autre, rose ou verte sur une couleur
  pâle ; les bouffées « dust plume » étaient trop petites.)
- **Éclaboussures** sous la pluie, aux roues et aux sabots, au trot et au galop. Les éclaboussures d'un gué ou d'une
  flaque d'eau restent celles de 1.42.0 et 1.46.0.
- **Buée du cheval** : une bouffée aux naseaux toutes les 3 s environ à l'arrêt, plus souvent au trot et au galop.
  Dans un pays froid ou sous la neige à toute heure ; dans un pays frais (température sous 0,45 : taïga, montagne…) la
  nuit seulement. Jamais de jour dans un pays doux.
- **Paquets de neige** qui tombent du toit au galop (voir plus haut).

### Laver sa caravane

- **Clic droit** sur la caisse avec un **seau d'eau** ou une **éponge**, à pied, sans s'accroupir, sur une caravane
  sale (boue, poussière ou neige) : elle est lavée en 1,5 s. Éclaboussures et filets d'eau le long des flancs et aux
  jambes du cheval, son du seau ou de l'éponge, plouf. Le mouillé de 1.46.0 monte : la caisse sèche ensuite en 1 min.
- **Le seau reste plein.** Une **éponge sèche** revient **mouillée** (en survie).
- **Seul le propriétaire** lave sa caravane. L'éponge d'un autre joueur est refusée avec un message ; son seau fait ce
  qu'il fait d'habitude.
- **Caravane propre** : rien n'est intercepté. Le seau lave alors la bâche teinte, comme en 1.47.0 (sur une caravane sale
  et teinte : premier clic, la patine ; second clic, la bâche).

### Gardée avec la caravane

- La boue, la poussière, sa couleur et la neige sont gardées avec les caravanes du propriétaire, par type
  (`data/medievalships_caravanes.dat`, `patina149` : joueur → type → `"boue,poussière,rouge,neige"` en millièmes).
- Écrit au renvoi (et à toute disparition de la caravane : déchargement, arrêt du serveur), à la fin d'un lavage, et
  toutes les 30 s si un niveau a bougé de 0,02 ou plus. Remis quand le propriétaire invoque à nouveau ce type.
- Les rangées de `/caravane test` ne sont pas gardées. Avec `patina` à `false`, rien n'est écrit ni remis.

### Données et coût

- **Aucune nouvelle donnée suivie** de l'entité. La poussière (0–100) et sa couleur sont dans l'octet libre du nombre
  `WEATHER` de 1.46.0 (bits 24 à 31) ; la boue de la patine prend la place de la boue de 1.46.0.
- **Rien d'alloué par image** : trois commandes au plus par caravane (caisse : boue et poussière, neige ; cheval),
  gardées d'une image à l'autre, des tableaux réutilisés, les masques faits
  une fois par modèle. Les particules : couleurs et effets faits une fois par couleur de sol.
- **Couche cuite** : la couche de la caisse est calculée une fois par caravane et par niveau de patine, dans le repère de
  chaque groupe de faces (la boue reste collée à la caisse quand elle tangue, aux roues quand elles tournent). Chaque
  image, elle est seulement placée (chaque passe place ses quads : boue et poussière, ou neige). Elle est refaite quand
  un niveau change (au plus deux fois par seconde, plus souvent pendant un lavage). Les jambes du cheval, qui bougent à
  chaque image, sont calculées à chaque image.
- **Coût mesuré** (test en jeu de la CI, quatre variantes, solo et serveur dédié ; caravane royale boueuse, poussiéreuse
  et enneigée vue de près, environ 1 130 quads de patine, deux passes sur la caisse) : 128 à 234 µs par caravane et par
  image côté client (caisse et cheval ; 390 à 540 µs avant la couche cuite), 470 à 970 µs pour refaire la couche quand
  un niveau change ; côté serveur, 23 à 43 µs par caravane toutes les demi-secondes.

| Clé (`server.caravanes`) | Lu par | Défaut | Effet |
|---|---|---|---|
| `patina` | serveur et client | `true` | Boue et poussière selon le terrain, neige sur les faces du haut, traces ; `false` : météo de 1.46.0 telle quelle, rien de gardé. |
| `patinaSpeed` | serveur | `1.0` | Multiplie la vitesse à laquelle boue et poussière s'accumulent (0–5 ; 0 : plus rien ne s'ajoute). |
| `patinaWash` | serveur | `true` | Lavage au seau d'eau ou à l'éponge par le propriétaire. |
| `patinaParticles` | client | `true` | Nuage de poussière, éclaboussures de pluie, buée du cheval, paquets de neige. |

- **Outil** : `tools/caravanes/patine_149.py` (numpy, PIL) refait `patine_1.png` à `patine_8.png` (déterministe) ;
  `--preview fichier.png` montre les huit textures en boue sur un mur uni.
- **Code** : `core/caravan/CaravanPatina` (règles), `caravan/CaravanPatinaServer` (pas de météo, lavage, sauvegarde),
  `client/model/CaravanPatinaMask` (masque), `client/render/CaravanPatinaView` et `PatinaEmitter` (couche),
  `client/render/CaravanPatinaEffects` (traces).

### Tests (1.49.0)

- JUnit : `CaravanPatinaTest` (accumulation progressive et plafonnée par sol, terre et herbe mouillées, poussière du
  sable, du chemin et du gravier, couleur, `patinaSpeed`, boue qui couvre la poussière et tombe sur la route, rien à
  l'arrêt, lavage par la pluie, le gué et le seau, neige au galop, allures et buée, octet libre, sols par id,
  sauvegarde, réglages) ; `CaravanPatinaMaskTest` (sur les vrais modèles : quatre roues et leur hauteur, échelle des
  pixels, toit à l'air libre et plancher couvert, jambes du cheval, bandes et poids, couleurs).
- En jeu : `CaravanPatinaGameTest` (scénario `caravanes`, une bande à lui au sud de la plateforme). Une vraie course au
  galop, aux vraies touches : sable, boue, gué clair, neige sur le toit (poussière qui monte, nuage derrière les roues,
  boue qui monte et couvre la poussière, gué qui lave, neige qui tombe avec sa plaque et ses paquets, pas de buée de
  jour dans un pays doux). Renvoi puis nouvelle invocation : même patine. Propre, boueuse, poussiéreuse, enneigée
  (niveaux synchronisés, faces envoyées). Lavage par le vrai clic droit au seau (gardé plein) et à l'éponge (rendue
  mouillée). Buée la nuit dans une taïga, pas le jour. Coût mesuré. La patine est coupée pour les tests d'avant
  (leurs captures restent celles de 1.48.1), puis remise.
- Captures : `caravanes_149_propre`, `caravanes_149_boueuse`, `caravanes_149_boueuse_profil`,
  `caravanes_149_poussiereuse`, `caravanes_149_enneigee`, `caravanes_149_lavage`, `caravanes_149_poussiere_galop`,
  `caravanes_149_poussiere_galop_cote`, `caravanes_149_buee_nuit`.

### Ce qui n'est pas fait ou pas testé (1.49.0)

- Le refus de l'éponge d'un autre joueur n'est pas testé en jeu (un seul joueur dans le test).
- Les éclaboussures de pluie aux roues ne sont pas testées en jeu. La boue venue de la terre ou de l'herbe sous une vraie
  pluie, le lavage par la pluie et la poussière rouge ne sont vérifiés que par JUnit.
- Serveur dédié : le scénario en jeu tourne aussi sur le serveur dédié de la CI (`[dedie]`), avec les mêmes résultats ;
  rien n'y est propre au dédié (mêmes données que la météo de 1.46.0).

## Commandes

Permissions : celles de `/ship` (administrateur), sauf `/caravane renvoyer` sans argument (chacun pour soi).

| Commande | Effet |
|---|---|
| `/caravane invoquer <type> [joueur]` | Invoque la caravane `<type>` de `joueur` (vous par défaut) devant lui. |
| `/caravane renvoyer` | Renvoie votre caravane (tout joueur). |
| `/caravane renvoyer <joueur>` | Renvoie la caravane d'un joueur (admin). |
| `/caravane donner <joueur> <type>` | Donne l'objet d'invocation (comme `/give @p medievalships:caravane_<type>`). |
| `/caravane liste` | Les caravanes invoquées : type, propriétaire, position, passagers. |
| `/caravane test` | Les 10 caravanes en rang devant vous, pour tester (elles vous appartiennent toutes ; renvoyées ensemble). |
| `/caravane autoriser` | Votre liste de joueurs autorisés. |
| `/caravane autoriser <joueur> [propriétaire]` | Ajoute un joueur à la liste du propriétaire (vous par défaut). |
| `/caravane retirer <joueur> [propriétaire]` | L'en retire. |
| `/caravane destination [<x> <z> \| maison \| effacer]` | La destination de votre caravane (tout joueur ; voir « Le cheval connaît le chemin (1.47.0) »). |
| `/caravane carnet` | Votre carnet de route (1.47.0) : distance, temps de conduite, biomes, gués, lieux, bêtes, record de cœurs, progrès. |
| `/caravane armure [<style> \| auto \| aucune]` | L'armure de votre cheval (1.48.0, tout joueur) : seul, affiche le choix et les styles ; `<style>` (`royale`, `guerrier`… ou « Barde royale ») la met sur vos 10 caravanes ; `auto` : celle de chaque caravane ; `aucune` : cheval nu. Sauvegardé, montré tout de suite. |
| `/caravane camp` | Monte le camp de votre caravane à l'arrêt, ou le lève s'il est monté (1.49.0, tout joueur ; voir « Bivouac (1.49.0) »). |

`autoriser`/`retirer` sont réservés aux administrateurs, sauf si `playersMayAuthorize` est vrai (chacun gère alors sa
propre liste ; l'argument `[propriétaire]` reste admin). Les listes sont sauvegardées avec le monde
(`data/medievalships_caravanes.dat`).

## Qui peut monter

Toujours le propriétaire. Pour les autres joueurs, réglage serveur `caravanPassengers` :

- `"autorises"` (défaut) : même équipe de tableau de bord (`/team`) que le propriétaire, ou dans sa liste
  `/caravane autoriser`, ou admis par l'API (`PASSENGER_CHECK`) ;
- `"tous"` : tout le monde.

Dans les deux cas, un `FALSE` de l'API refuse (sauf au propriétaire).

## Réglages (`config/medievalships.json`)

```json
{
  "server": {
    "caravanPassengers": "autorises",
    "caravanes": {
      "maxSpeed": 0.26,
      "reverseSpeed": 0.06,
      "acceleration": 1.0,
      "renderDistance": 128,
      "animationDistance": 64,
      "detailDistance": 40,
      "effectsDistance": 32,
      "playersMayAuthorize": false,
      "particles": true,
      "particleChance": 1.0,
      "reins": true,
      "externalHorse": true,
      "gearMode": "paliers",
      "slowSpeed": 0.09,
      "mediumSpeed": 0.17,
      "speechBubbles": true,
      "gearHud": true,
      "attachments": true,
      "lanternHalos": true,
      "gaitParticles": true,
      "trunk": true,
      "trunkRows": 3,
      "autoDoor": true,
      "roadSpeed": 1.2,
      "roughSpeed": 0.7,
      "terrainHud": true,
      "followRoads": true,
      "spurs": 4,
      "spurBoost": 0.35,
      "spurSeconds": 2.5,
      "spurRecharge": 6.0,
      "solid": true,
      "swayScale": 1.8,
      "cameraRecenterSeconds": 4.0,
      "lodDistance": 28.0,
      "interiorCulling": true,
      "slopes": true,
      "slopeSlowdown": 0.4,
      "fords": true,
      "fordSpeed": 0.6,
      "wheelTracks": true,
      "wheelTrackSeconds": 40.0,
      "arrowsStick": true
    }
  }
}
```

| Clé | Lu par | Effet (bornes) |
|---|---|---|
| `maxSpeed` | serveur | Vitesse au galop, blocs/tick (0,05–0,6). |
| `reverseSpeed` | serveur | Vitesse en recul (0,01–0,2, jamais plus que `maxSpeed`). |
| `acceleration` | serveur | Multiplie accélération et freinage (0,2–4 ; 1 = chariot chargé). |
| `playersMayAuthorize` | serveur | Les joueurs gèrent leur propre liste `autoriser`/`retirer`. |
| `renderDistance` | client | Caravane et cheval dessinés jusqu'à cette distance (16–512). |
| `animationDistance` | client | Animations du cheval et des roues (au-delà : attelage immobile) (0–256). |
| `detailDistance` | client | Petits détails animés : lanternes, tissus, engrenages, détails d'armure (0–256). |
| `effectsDistance` | client | Particules de thème (0–128). |
| `particles`, `particleChance` | client | Particules oui/non, multiplicateur (0–2). |
| `reins` | client | Rênes dessinées des mains du conducteur au mors. |
| `externalHorse` | client | Utiliser le cheval du mod de chevaux s'il est installé ; `false` = toujours le cheval de secours. |
| `gearMode` | serveur | `"paliers"` (défaut) ou `"maintenir"` (touche tenue, ancien comportement). |
| `slowSpeed`, `mediumSpeed` | serveur | Vitesses des paliers lent et moyen (0,02–`maxSpeed`, croissantes) ; le rapide est `maxSpeed`. |
| `speechBubbles` | client | Bulle de parole du cocher. |
| `gearHud` | client | Les trois fers à cheval des paliers près de la barre d'action. |
| `attachments` | client | Pièces rapportées des descripteurs (lanternes, caisses…). |
| `lanternHalos` | client | Halo et scintillement des lumières des pièces. |
| `gaitParticles` | client | Poussière, gravier et éclaboussures sous les roues et les sabots aux paliers 2 et 3. |
| `trunk` | serveur | 1.43.0 : malle de voyage (Maj + clic droit, E à bord) ; `false` la coupe. |
| `trunkRows` | serveur | 1.43.0 : rangées de la malle (1–6, 9 cases chacune). |
| `autoDoor` | serveur | 1.43.0 : la porte arrière s'ouvre quand le propriétaire, à pied, s'approche de l'arrière de sa caravane arrêtée. |
| `roadSpeed` | serveur | 1.43.0 : multiplicateur de vitesse sur une route, tag `caravan_routes` (0,5–2). |
| `roughSpeed` | serveur | 1.43.0 : multiplicateur de vitesse sur un sol lent, tag `caravan_lent` (0,2–1,5). |
| `terrainHud` | client | 1.43.0 : signe du terrain (route / sol lent) à côté des fers. |
| `followRoads` | serveur | 1.44.0 : sur une route, sans gauche ni droite, le cheval suit la route tout seul. |
| `spurs` | serveur | 1.44.0 : éperons disponibles (0–8 ; 0 coupe les éperons). |
| `spurBoost` | serveur | 1.44.0 : vitesse en plus pendant un coup d'éperons (0,05–1 ; 0,35 = +35 %). |
| `spurSeconds` | serveur | 1.44.0 : durée d'un coup d'éperons, en secondes (0,5–10). |
| `spurRecharge` | serveur | 1.44.0 : secondes pour qu'un éperon revienne (1–60), un par un, jamais pendant un élan. |
| `solid` | serveur et client | 1.44.0 : caravanes solides (caisse et cheval) ; le serveur pour les animaux et objets, chaque client pour son joueur. |
| `swayScale` | client | 1.44.0 : multiplie roulis, tangage et rebond de la caisse à chaque allure (0–3 ; 1 = comme en 1.43.0). |
| `cameraRecenterSeconds` | client | 1.44.0 : secondes sans bouger la souris, caravane roulant, avant le retour de la caméra derrière elle (0–60 ; 0 = jamais). |
| `lodDistance` | client | 1.45.0 : au-delà, modèle `_lod` s'il existe et petites pièces sans lumière coupées (0–256 ; 0 = jamais). |
| `interiorCulling` | client | 1.45.0 : intérieur (`interieur`, pièces `interior`) non dessiné porte fermée vu de dehors. |
| `slopes` | serveur | 1.46.0 : pentes (ralentir en montée marquée, plafonner en descente, cheval qui tire, cocher qui freine). |
| `slopeSlowdown` | serveur | 1.46.0 : ralentissement sur une pente raide (0–0,6 ; 0,4 = 60 % de la vitesse). |
| `fords` | serveur | 1.46.0 : gués (plus lent dans un bloc d'eau, éclaboussures des roues, sillage, gouttes). |
| `fordSpeed` | serveur | 1.46.0 : vitesse dans un gué, tout l'attelage dans l'eau (0,2–1). |
| `wheelTracks` | client | 1.46.0 : ornières et empreintes de sabots sur sol meuble. |
| `wheelTrackSeconds` | client | 1.46.0 : durée de vie d'une ornière, en secondes (5–300). |
| `arrowsStick` | serveur | 1.46.0 : flèches et carreaux plantés dans la caisse (`false` : ils tombent au pied). |

Les sons suivent aussi la distance de rendu (moteur de sons des véhicules, profil `sound_profile` du descripteur).

## Fichiers attendus (modèles, armures, cheval de secours)

Tout est lu à l'exécution ; un fichier absent ou illisible donne un **substitut visible** et **une ligne de journal**,
jamais de plantage. `F3 + T` recharge les modèles.

| Quoi | Chemin |
|---|---|
| Caisse (Blockbench) | `assets/medievalships/models/entity/caravane_<id>.bbmodel` |
| Niveau de détail (1.45.0, facultatif) | `assets/medievalships/models/entity/caravane_<id>_lod.bbmodel` (absent : le modèle complet à toutes les distances) |
| Texture de la caisse | celles nommées dans le `.bbmodel` (`textures[i].name` → `assets/medievalships/textures/entity/<name>.png`), sinon `textures/entity/caravane_<id>.png` |
| Descripteur | `assets/medievalships/caravanes/caravane_<id>.json` (places, attelage, boîtes, ancres de sons, particules…) |
| Armure du cheval | `assets/medievalships/models/entity/caravane_armure_<id>.bbmodel` (+ ses textures, sinon `textures/entity/caravane_armure_<id>.png`) |
| Cheval de secours | `assets/medievalships/models/entity/caravane_cheval.bbmodel` (chemin réglable dans `chevaux.json`) |
| Icône d'objet | `assets/medievalships/textures/item/caravane_<id>.png` |
| Chevaux | `assets/medievalships/caravanes/chevaux.json` |

Substituts : sans `.bbmodel`, un chariot provisoire en bois ; sans descripteur, un descripteur provisoire aux dimensions
du gabarit (2,5 × 4,5 × 3,2, cinq places) ; sans cheval de secours, un cheval simple intégré au code (robes vanilla) ; sans
armure, le cheval nu.

### Caisse : os animés

Par nom de groupe (pivots du modèle) : `roue_av_g`, `roue_av_d`, `roue_ar_g`, `roue_ar_d` (rotation selon la distance
parcourue et le rayon du descripteur), `train_avant` (braquage = lacet cheval − lacet caisse), `caisse` (suspension,
cahots selon le sol : gravier, pavés, bois, sable), `brancards` (suivent le cheval), `lanterne_*` (balancement),
`banniere_*` (aucune sur les caravanes 1–5 depuis la 1.44.0), `tissu_*`, `rideau_*` (bordures : pivot sur le bord haut, vers l'extérieur, 1.48.1), `bagage_*` (tressautement), `engrenage_x_*`/`_y_`/`_z_` (rotation sur
l'axe), `piston_*` (va-et-vient sur Y), `cristal_*` (pulsation), `cheminee`, `aube_*`. Éléments `glow*` en pleine
lumière, `lit*` éclairés par les lanternes, avec leur scintillement (lumière de bloc 12 à 15).

### Armures

Contrat complet dans `docs/CARAVANES_CHEVAUX.md` (§1). Chaque **groupe de premier niveau** porte le nom exact de l'os
du cheval qu'il suit (`Skull`, `MainNeck1`, `BaseFront`, `FrontLeft`, `FrontRight`, `Middle`, `Base`, `FrontLeftShin`,
`FrontRightShin`, `Bone6`, `Bone13`, `HoofFrontLeft`, `HoofFrontRight`, `HoofBackLeft`, `HooftBackRight`…). Les éléments
sont écrits comme les cubes du fichier geo du cheval externe, dans son repère **tel qu'écrit** (pixels, cheval tourné
vers −X avant le lacet de `Main`, gauche en −Z), avant les rotations de repos des os. Le moteur applique à chaque groupe
la chaîne complète de son os (parents, pivots, rotations de repos, puis l'animation) ; sur le cheval externe, lu avec le
retournement de X de l'import Blockbench/GeckoLib, l'armure est retournée de même (normales comprises, dessin sans
élimination des faces arrière) ; le cheval de secours, écrit dans le même repère que les armures, les porte telles
quelles. Vérifié par les vecteurs de test du contrat (§1.9, barde royale 1.48.0 : `chanfrein_front`, `cou_g1`,
`bricole_coin_g`, `caparacon_g`) sur les deux chevaux. Les éléments `pan_*` (1.48.0) sont des pans de tissu qui flottent
avec l'allure autour de leur `origin` (§1.10). Un groupe au nom inconnu
suit la racine (une ligne de journal). Éléments `glow*` en pleine lumière.

## Chevaux : externe et de secours

`assets/medievalships/caravanes/chevaux.json` :

```json
{
  "externe": {
    "modele": "autonomous_colored_horses:geckolib/models/entity/swem_horse.geo.json",
    "animations": "autonomous_colored_horses:geckolib/animations/entity/swem_horse.animation.json",
    "echelle": 1.0,
    "allures": {"Walk": 0.038, "Trot": 0.148, "Canter": 0.209, "Gallop": 0.43, "WalkingBackwards": 0.035}
  },
  "secours": {"modele": "medievalships:models/entity/caravane_cheval.bbmodel", "echelle": 1.0},
  "robes": {"royale": "autonomous_colored_horses:textures/entity/horse/coats/5_v_brown.png", "...": "..."},
  "robes_secours": {"royale": "medievalships:textures/entity/caravane_cheval_bai.png", "...": "..."}
}
```

- **Cheval externe** : si le mod de chevaux est installé, son modèle et ses animations au format Bedrock/GeckoLib sont
  lus **à l'exécution depuis le mod** (aucun de ses fichiers n'est copié dans ce dépôt : ils ne sont pas sous licence
  libre). Notre propre chargeur (pas de GeckoLib) gère géométrie `minecraft:geometry` (os, cubes, pivots, rotations, UV
  en boîte ou par face, `inflate`, `mirror`), animations en clés de temps (`rotation`/`position`/`scale`, `loop`
  vrai/faux/`hold_on_last_frame`, interpolation linéaire et `catmullrom`, nombres, tableaux, et expressions constantes
  simples comme `"-0.5333-2"`). Robes : `robes.<id>`.
- **Cheval de secours** : quand le mod est absent, illisible, ou `externalHorse` vaut `false`. Modèle Blockbench
  `secours.modele` avec ses animations Blockbench ; texture `robes_secours.<id>`, sinon `secours.texture`, sinon celle du
  `.bbmodel`. S'il manque lui aussi, un cheval simple intégré au code est dessiné (robes vanilla).
- **Animations** (mêmes noms pour les deux chevaux) : `StandIdle` (+ de temps en temps `HeadShake`, `TailSwish`,
  `Sniff`), `Walk`, `Trot`, `Canter`, `Gallop`, `WalkingBackwards`, `TurnLeftCycle`/`TurnRightCycle` en virage à
  l'arrêt. Fondus entre allures ; vitesse de lecture proportionnelle à la vitesse réelle (`allures` = blocs/tick
  parcourus à la vitesse de lecture normale de chaque allure : pas de patinage). Une allure que `chevaux.json` ne donne pas
  est **mesurée sur le modèle** au chargement : vitesse moyenne d'un sabot pendant qu'il est au sol, ce qui annule son
  glissement net sur l'appui (cheval de secours de la révision 1.42.0 : marche 0,050, trot 0,084, petit galop 0,139,
  galop 0,230, recul 0,033 bloc/tick, tous dans le bon sens ; glissement net mesuré sous 4 % à chaque allure). Par
  sécurité, un cycle dessiné à l'envers (sabots qui glissent vers l'avant au sol) serait joué à rebours, avec une ligne
  de journal ; aucun sens n'est imposé en dur. Os `Saddle*` et `Wings*` masqués.
- **Rênes** : deux lanières fines des mains du conducteur (`reins` du descripteur) au mors du cheval (os `Head`/`Skull`),
  plus tendues avec la vitesse. Le conducteur a les bras tendus (mixin du modèle du joueur).
- Sons du cheval : événements vanilla `entity.horse.*`, référencés par les profils de sons.

## API (`fr.medievalships.api.CaravanApi`)

Côté serveur. Méthodes :

| Méthode | Effet |
|---|---|
| `summon(ServerPlayerEntity owner, CaravanType type)` | Comme l'objet : devant le joueur, place vérifiée ; renvoie la précédente. `null` si pas de place ou refus. |
| `summon(owner, type, ServerWorld world, Vec3d pos, float yaw)` | À une position précise (sans recherche de place). |
| `dismiss(UUID owner)` / `dismiss(ServerPlayerEntity)` | Renvoie la caravane (raison `api`). |
| `active(UUID owner)` / `active(ServerPlayerEntity)` | La caravane invoquée du joueur, ou `null`. |
| `all()` | Toutes les caravanes invoquées. |
| `board(caravan, player)` | Fait monter un joueur (sans vérifier l'autorisation). |
| `mayBoard(caravan, player)` | Les règles d'accès ci-dessus. |
| `authorize(server, owner, player, name)` / `revoke(server, owner, player)` | La liste `/caravane autoriser`. |
| `board(caravan, player, seat)` | 1.43.0 : sur une place précise (1–4 à l'intérieur, 0 = banquette, propriétaire seulement) ; `false` si elle est prise. |
| `trunk(server, owner)` | 1.43.0 : la malle d'un propriétaire (`SimpleInventory` de 54 cases, en direct, en ligne ou non) : lire, ajouter (`addStack`), retirer (`removeStack`). Les joueurs qui l'ont ouverte voient le changement aussitôt ; il est sauvegardé. Retirez un objet avant de le donner ailleurs (pas de duplication). |
| `trunkSize()` | 1.43.0 : cases affichées (`trunkRows` × 9 ; les cases plus loin s'affichent si elles contiennent quelque chose). |
| `openTrunk(caravan, player)` | 1.43.0 : ouvre la malle comme Maj + clic droit (mêmes contrôles) ; `false` (et le joueur sait pourquoi) sinon. |
| `mayUseTrunk(caravan, player)` | 1.43.0 : les contrôles de la malle (réglage, distance ou à bord, droit de monter), refaits à chaque tick écran ouvert. |

`CaravanType.byId("royale")` donne le type ; `CaravanEntity#owner()`, `#caravanType()`, `#spec()`, `#driver()`, `#forwardSpeed()`…

Événements (Fabric `Event`) :

| Événement | Quand |
|---|---|
| `SUMMONED (caravan, owner)` | Caravane invoquée (objet, commande, API). |
| `DISMISSED (caravan, owner, reason)` | Caravane partie, une fois : `renvoi`, `remplacee`, `deconnexion`, `api`, `kill`, `orpheline`, `dechargee`, `arret`, `supprimee`. |
| `MOUNTED (caravan, player, seat)` | Un joueur s'assoit (0 = banquette du conducteur, 1–4 à l'intérieur). |
| `PASSENGER_CHECK (caravan, player) → Boolean` | Qui peut monter en plus du propriétaire : un `FALSE` refuse, sinon un `TRUE` admet, sinon (`null`) les autres règles. |
| `SUMMON_CHECK (owner, type, world, x, y, z) → String` | Refuser une invocation : `null` = d'accord, un texte (français) = refus affiché au joueur. |

### Brancher un système de montures et de groupes

Nous n'avons pas le mod de montures du serveur ; voici comment il peut s'y brancher depuis son propre `ModInitializer` :

```java
// Les membres du groupe du propriétaire peuvent monter ; un joueur banni du groupe, jamais.
CaravanApi.PASSENGER_CHECK.register((caravan, player) -> {
    UUID owner = caravan.owner();
    if (Groupes.estBanni(owner, player.getUuid())) return Boolean.FALSE;
    return Groupes.memeGroupe(owner, player.getUuid()) ? Boolean.TRUE : null;
});

// Mêmes interdictions que les autres montures (combat, zones, temps de recharge).
CaravanApi.SUMMON_CHECK.register((owner, type, world, x, y, z) ->
    Montures.peutInvoquer(owner) ? null : "Vous ne pouvez pas invoquer de monture maintenant.");

// La caravane comme monture du menu des montures : invoquer / renvoyer.
Montures.enregistrer("caravane_royale",
    joueur -> CaravanApi.summon(joueur, CaravanType.byId("royale")) != null,
    joueur -> CaravanApi.dismiss(joueur));

// Une seule monture à la fois : renvoyer le cheval du mod quand une caravane arrive, et inversement.
CaravanApi.SUMMONED.register((caravan, owner) -> Montures.renvoyerAutres(owner, "caravane"));
Montures.QUAND_INVOQUEE.register(joueur -> CaravanApi.dismiss(joueur));

// Statistiques, journaux, quêtes.
CaravanApi.MOUNTED.register((caravan, player, seat) -> { /* ... */ });
CaravanApi.DISMISSED.register((caravan, owner, reason) -> { /* ... */ });
```

Les objets d'invocation sont des objets ordinaires : un marchand peut les vendre, une récompense les donner
(`/give <joueur> medievalships:caravane_<id>` ou `/caravane donner <joueur> <id>`).

## Descripteur (`caravanes/caravane_<id>.json`)

Format des équipes de modèles (voir le cahier des charges) : `seats` (5 × `{"pos": [x,y,z], "yaw": deg}`, index 0 =
banquette du conducteur), `hitch`, `shaft_length`, `horse_offset`, `reins`, `wheels.front_radius/rear_radius`, `boxes`
(collision de la caisse, blocs locaux : +Z avant, +X gauche), `dimensions`, `camera_focus`, `sound_anchors`, `lights`,
`particles` (`fumee|vapeur|magie|turquoise|braises|lucioles`, `rate` par seconde), `sound_profile`, `theme`. Une valeur
absente ou fausse prend la valeur du gabarit et le problème est écrit une fois dans le journal.

`doors` (1.43.0, facultatif) : les battants de la porte arrière, au plus 4.

```json
"doors": [{"bone": "porte_g", "axis": "y", "angle": -100}, {"bone": "porte_d", "axis": "y", "angle": 100}]
```

- `bone` : le groupe du `.bbmodel`, `porte` ou `porte_<suffixe>` (refusé sinon), une seule fois.
- `axis` : `x`, `y` ou `z` (défaut `y`, axe des gonds d'une porte verticale).
- `angle` : en degrés, la valeur qu'on taperait dans le champ de rotation de cet axe du groupe dans Blockbench pour le
  montrer **ouvert** (même convention et mêmes signes que les rotations du `.bbmodel`) ; défaut −100, borné à −180…180.
  Le moteur ajoute `angle × ouverture (0…1)` à la rotation de repos du groupe.

Entrée invalide : ignorée, avec un avertissement (`doors: …`) ; `doors` absent : pas de porte animée, sans avertissement.
`camera_focus` : depuis 1.43.0, seul son x est lu (voir « Caméra de pilotage »).

`dyeable` (1.47.0, facultatif) : ce que la teinture colore, une liste de motifs de noms d'éléments ou de groupes du
`.bbmodel` (`*` : n'importe quels caractères, casse ignorée ; `!motif` exclut, même dans un groupe déclaré) ; un groupe
qui correspond rend teignables tous ses éléments. Lue sur le modèle complet et sur le modèle de loin. Absente : la
caravane ne se teint pas (la teinture est refusée). Les générateurs (`tools/caravanes/caravane_decor.py`,
`tools/caravanes_b/caravane_base_b.py`) l'écrivent.

```json
"dyeable": ["toile_*", "tissu_*", "*rideau*", "!tringle*"]
```

### Pièces rapportées (`attachments`, 1.42.0)

Blocs et objets vanilla ou des mods installés, dessinés sur la caravane **à l'exécution depuis les registres du jeu**
(aucun fichier de mod n'est copié dans le dépôt). Les équipes de modèles remplissent les pièces de chaque caravane.

```json
"attachments": [
  {"bone": "caisse", "item": "minecraft:lantern", "fallback": null, "block": true, "state": {"hanging": "true"},
   "pos": [-20.8, 52, -46.4], "rot": [0, 45, 0], "scale": 1.0, "light": "chaude", "hang": true, "chain": 6},
  {"bone": "caisse", "item": "farmersdelight:cabbage_crate", "fallback": "minecraft:barrel", "pos": [9.6, 78.5, 32], "scale": 0.5}
]
```

| Clé | Sens |
|---|---|
| `bone` | Os du `.bbmodel` que la pièce suit (suspension, balancement, cahots) ; vide ou inconnu : le repère du modèle. |
| `item` | Id du bloc ou de l'objet (`minecraft:` par défaut). |
| `fallback` | Id dessiné quand `item` n'existe pas dans le jeu (mod absent) ; ni l'un ni l'autre : rien, sans erreur. |
| `block` | `true` (défaut) : dessiné comme son bloc (modèle de bloc) ; un bloc dessiné par une entité de bloc (coffre, cloche, pot décoré…) l'est comme son objet ; `false` : comme objet. |
| `state` | Propriétés de l'état du bloc (`"hanging": "true"`, `"facing": "east"`…) ; une pièce `hang` prend `hanging=true` d'elle-même. |
| `pos` | Pixels du `.bbmodel` (repère de ses éléments) : centre de la base d'un bloc, centre d'un objet, ou crochet d'une pièce suspendue. |
| `rot` | Degrés autour de X, Y, Z du `.bbmodel` (appliqués Z puis Y puis X, comme Blockbench). |
| `scale` | 1 = taille réelle du bloc ou de l'objet (0,01–4). |
| `light` | `chaude`, `ame` (ou `âme`), `violette`, `cuivre`, `aucune` (défaut) : halo additif face caméra autour de la flamme, avec scintillement, plus fort la nuit ; petites étincelles la nuit ; les éléments `lit*` de la caisse suivent le scintillement. |
| `hang` | Suspendue à son crochet en `pos` : pendule amorti et chaîne vanilla jusqu'au crochet (chaîne de cuivre pour une pièce en cuivre). Sur un os `lanterne_*`, c'est l'os qui balance. |
| `chain` | Longueur de la chaîne entre le crochet et le haut du bloc, en pixels (défaut 4, au plus 48). |
| `interior` | 1.45.0 : `true` pour une pièce à l'intérieur de la caisse, non dessinée porte fermée vue de dehors (`interiorCulling`) ; défaut `false`. |

64 pièces au plus par caravane. Ids **exacts en 1.21.11** (tous vérifiés en jeu par le gametest) :

- **Attention** : la chaîne s'appelle `minecraft:iron_chain` depuis 1.21.9 ; `minecraft:chain` n'existe plus. Un
  descripteur qui écrit encore `minecraft:chain` est suivi vers `minecraft:iron_chain`, mais écrivez le nouvel id.
- Lanternes : `lantern`, `soul_lantern`, `copper_lantern`, `exposed_copper_lantern`, `weathered_copper_lantern`,
  `oxidized_copper_lantern`, et leurs versions `waxed_` (`waxed_copper_lantern`, `waxed_exposed_copper_lantern`…).
- Chaînes : `iron_chain`, `copper_chain`, `exposed_copper_chain`, `weathered_copper_chain`, `oxidized_copper_chain`, et
  leurs versions `waxed_`.
- Paratonnerres : `lightning_rod`, `exposed_lightning_rod`, `weathered_lightning_rod`, `oxidized_lightning_rod`, et
  leurs versions `waxed_`.
- Lumières : `torch`, `soul_torch`, `copper_torch`, `sea_lantern`, `jack_o_lantern`, `end_rod`, `candle`.
- Décor : `bell`, `barrel`, `chest`, `decorated_pot`, `flower_pot`, `potted_*` (`potted_fern`…), `amethyst_cluster`,
  `bookshelf`, `chiseled_bookshelf`, étagères `*_shelf` (`oak_shelf`, `spruce_shelf`…), `spore_blossom`, `vine`,
  `cave_vines`, `hay_block` ; objet `glow_berries` (avec `"block": false`).
- Mods : leurs ids tels quels (par exemple `farmersdelight:cabbage_crate`), toujours avec un `fallback` vanilla.

### Modèles 1.43 : portes et intérieurs (caravanes 1–5)

Caravanes `royale`, `guerrier`, `druide`, `arcanique`, `ingenieur` (générateurs `tools/caravanes/`, ne pas retoucher les
fichiers produits à la main).

**Porte arrière animée.** Groupe `porte`, enfant de `caisse`, pivot sur l'axe des gonds (`[-6.0, 34.1, 43.2]` en pixels du
`.bbmodel` : bord gauche de l'embrasure, juste derrière la paroi), **fermée au repos**. Le groupe contient le battant (planches
peintes dehors, emboîture à trois traverses dedans), les pentures et leurs nœuds, la poignée, le médaillon et la tirette ;
les chambranles, le linteau, le seuil et les gonds fixes (mamelons et pattes scellés) restent dans `caisse`.
Le descripteur porte :

```json
"doors": [{"bone": "porte", "axis": "y", "angle": -100.0}]
```

Même valeur pour les cinq (l'`arcanique` n'a pas de lanterne de porte ; chez les autres, elle est côté gâche, hors du
débattement). Rotation autour de Y du pivot, en degrés : le battant s'ouvre vers l'extérieur (vers l'arrière, côté +X) sans rien
traverser de 0 à −100° (contrôlé à chaque génération, voir plus bas).

**Intérieurs.** Socle commun (`caravane_base.interior`) : tenture du thème sur lambris (texture `lambris`), tapis, banquettes
à façade et coussins, traversins, table, cimaises, corniches, montants et arceaux sous la toile, panne faîtière et lanterne
au faîte, fenêtres vues de l'intérieur (vitre claire, encadrement, tringle et rideaux, lambrequin), étagère au-dessus de la
porte arrière, revers de la porte avant. Aménagement par thème (`tools/caravanes/caravane_mobilier.py`, appelé par la
fonction `decor` de chaque générateur) :

| Caravane | Aménagement |
|---|---|
| `royale` | lambrequins de velours, console peinte à ceinture d'or (coussin, globe, tapis roulé), commode laquée (livres couchés, pot décoré), chandelier d'or sur la table, armoire peinte, torchère, livres et gobelets |
| `guerrier` | râtelier (épées, hache), mannequin en armure au tabard, panoplies (bouclier, lances) sur les montants, table d'armes (casque, masse d'armes, cape roulée), faisceau de lances, carte et dague, rouleaux et pierre à aiguiser |
| `druide` | herbes séchées sur perches, racines pendues au faîte, armoire à simples (mortier, bocaux), desserte à marmite et fougère (bocaux dessous), étagère à plantes, azalée en pot, planche à découper |
| `arcanique` | boule de cristal lumineuse, pupitre au grimoire et chandelles, table d'alchimie (fioles lumineuses, grimoires), bibliothèque, cristal lumineux sur piédestal, grappes d'améthyste |
| `ingenieur` | établi (étau, plan, marteau, engrenages, lampe de cuivre), table à dessin, panneau à outils, armoire de tôles, tonnelet, engrenage tournant (`engrenage_x_2`), plans épinglés |

Les pièces rapportées de l'intérieur sont vanilla, ou de mods avec un repli vanilla (`farmersdelight:cooking_pot` →
`minecraft:cauldron`, `farmersdelight:cutting_board` → `minecraft:oak_pressure_plate`) ; sans elles, le mobilier du modèle
suffit. Les volumes des quatre passagers assis restent vides (aucun meuble ni objet dedans).

**Finitions extérieures.** Potences arrière sur une large semelle de fer qui enveloppe le dos du poteau d'angle, bras sous
le chapiteau ; platines avant enfoncées de 0,02 ; corniche prolongée sous l'arc de la toile ; paroi arrière en trois pans
autour de l'embrasure. Aucune face coplanaire et aucun jour vus de la caméra de pilotage (arrière-haut).

| Caravane | Éléments 1.42 | Éléments 1.43 | Pièces rapportées |
|---|---|---|---|
| `royale` | 684 | 849 | 17 |
| `guerrier` | 686 | 852 | 13 |
| `druide` | 809 | 976 | 22 |
| `arcanique` | 808 | 973 | 17 |
| `ingenieur` | 665 | 817 | 11 |

**Contrôles.** `python3 tools/caravanes/generate_caravane_<id>.py` audite le modèle (zéro défaut) et les pièces rapportées ;
`python3 tools/caravanes/planches_143.py <id>` contrôle la porte (le battant balayé de 0 à l'angle ne traverse rien) et
les places (volumes des passagers vides), puis rend la planche (extérieur, caméra de pilotage, porte ouverte, vues depuis
les places, coupe de dessus) ; `--avant <dossier>` rend la même planche pour les modèles de la version précédente
d'un dossier (`caravane_<id>.bbmodel`, `.png`, `.json`), pour comparer.

### Modèles 1.44 : sans coffres, marches ni bannières (caravanes 1–5)

Depuis la 1.44.0, les caravanes `royale`, `guerrier`, `druide`, `arcanique` et `ingenieur` n'ont plus :

- **aucun coffre, malle ou bahut** à l'intérieur : le coffre d'or de la `royale` devient une console peinte (coussin et
  globe dessus, tapis roulé dessous) et son coffret deux livres couchés ; le coffre ferré du `guerrier` une table d'armes
  (casque, masse d'armes, cape roulée) ; le bahut du `druide` une desserte sur pieds (marmite, fougère, bocaux). Les
  façades des banquettes n'ont plus de poignées ;
- **aucune malle sur le toit ni coffre sur l'étal** : sur la galerie, caisses sans couvercle ni serrure surmontées de
  ballots de toile arrimés (`caravlib.bale`), couverture roulée en travers à la place du petit coffre de tête ; chez
  l'`ingenieur`, ballots sur les caisses à outils ; sur l'étal, un ballot (la couverture roulée du `druide` est dessus) ;
- **aucune marche, aucun escalier, aucune échelle** : marches du flanc +X, marchepied arrière sous la porte et marchepied
  avant du porche retirés. Sous le plancher, entre les roues, des caissons de bas de caisse en planches entre deux
  montants (ni serrure, ni ferrures) ferment le dessous ; seuil, longerons et ceinture restent ;
- **aucun drapeau** : bannières de flanc (os `banniere_g` / `banniere_d`), hampes et leurs pattes retirées, ainsi que
  les fanions rapportés du fronton (`furnish:*_bunting` de la `royale` et du `guerrier`). Le caisson haut de la travée
  qu'elles couvraient porte maintenant un **médaillon de flanc** (rosace du thème et médaillon peint au symbole du
  thème : lion, épées, arbre, roue runique, engrenage). Lambrequins, bâches et rideaux restent.

Aucune pièce rapportée de coffre (`minecraft:chest`, `trapped_chest`, `ender_chest` ou de mod) n'est déclarée. L'audit
de chaque générateur refuse désormais un os `banniere_*`. Porte (0 à −100°) et places contrôlées comme en 1.43.

| Caravane | Éléments 1.43 | Éléments 1.44 | Pièces rapportées 1.43 → 1.44 |
|---|---|---|---|
| `royale` | 849 | 810 | 17 → 14 |
| `guerrier` | 852 | 821 | 13 → 10 |
| `druide` | 976 | 930 | 22 |
| `arcanique` | 973 | 936 | 17 |
| `ingenieur` | 817 | 787 | 11 |

**Boîtes de collision collées à la géométrie** (`caravane_decor.collision_boxes`, même méthode que les caravanes
6–10) : la caisse est solide en 1.44 (on marche sur le toit avec les `boxes` du descripteur), donc aucune boîte n'est
plus haute ni plus large que ce qu'on voit, à 5 cm près. Les trois boîtes grossières de la 1.43 (dont celle du toit,
montée jusqu'au haut des bagages à 4,59 et aussi large que l'avant-toit) sont remplacées par :

- dessous de caisse et perron : ± 1,30, y 0 → 1,34 (plancher), z −2,66 → 2,84 ;
- roues : la boîte inscrite dans le haut de chaque paire, jusqu'à la jante (moyeux exclus) : arrière ± 1,72,
  y 0 → 1,34, z −2,33 → −0,92 ; avant ± 1,62, y 0 → 1,11, z 0,51 → 1,62 ;
- parois : ± 1,31, y 1,34 → 3,36, z −2,63 → 1,88 ; le porche reste ouvert sous l'auvent ;
- bord de l'avant-toit : ± 1,48, y 3,36 → 3,43 ; puis l'arc du toit en tranches de 6 cm (`ROOF_STEP`), chacune aussi
  large que l'arc à son sommet (± 1,39 à 3,49 … ± 0,23 à 3,89), de z −2,85 à 2,95 ; la galerie : ± 0,80, jusqu'à 3,98 ;
- objets du toit (caisses, ballots, rouleaux et leurs pièces rapportées solides, cristaux, chaudière et cheminée) :
  carte des hauteurs au pas de 10 cm (haut exact de chaque élément, même tourné, sur la verticale de la case),
  regroupée du plus haut au plus bas en rectangles de même hauteur à 6 cm près, une boîte au sommet de chacun ; pas de
  boîte de moins de 20 cm de côté (ni d'un carré de 20 cm), ni pour les lanternes, bougies, chaînes, cordes, toiles
  d'araignée ou pointes de cristal.

| Caravane | Boîtes (dont objets du toit) | Plus haute 1.43 → 1.44 | Distance de la caméra 1.43 → 1.44 |
|---|---|---|---|
| `royale` | 37 (23) | 4,59 → 4,62 (ballot arrière) | 9,23 → 8,12 |
| `guerrier` | 37 (23) | 4,59 → 4,62 (ballot arrière) | 9,23 → 8,12 |
| `druide` | 35 (21) | 4,59 → 4,62 (ballot arrière) | 9,23 → 8,12 |
| `arcanique` | 49 (35) | 4,59 → 5,81 (fût du grand cristal avant) | 9,23 → 9,37 |
| `ingenieur` | 28 (14) | 4,59 → 5,01 (cheminée) | 9,23 → 8,26 |

### Modèles 1.45 : intérieur, niveau de détail, faces cachées (caravanes 1–5)

Contrat de la 1.45.0 (ce qu'en fait le moteur : « Optimisation (1.45.0) »), appliqué par les générateurs de
`tools/caravanes/` à `royale`, `guerrier`, `druide`, `arcanique` et `ingenieur` :

- **Groupe `interieur`** : enfant de `caisse`, même pivot (neutre, jamais animé). L'habitacle et l'aménagement du thème
  (`caravane_base.amenagement`) y sont construits : doublage des parois, plafond, banquettes, tapis, mobilier,
  étagères, lanterne intérieure (`lanterne_int`). Ses éléments sont nommés `lit_*` (éclairés par la lanterne ; les
  `glow*` et `cut_*` gardent leur nom). Les pièces rapportées déclarées pendant l'aménagement portent
  `"interior": true` (`royale` 4, `guerrier` 1, `druide` 12, `arcanique` 6, `ingenieur` 3).
- **Doublage éclairé** : les parois extérieures sont amincies de 0,032 (construction) côté intérieur et doublées par six
  plaques `lit_doublage_*` du groupe `interieur` (deux flancs, avant, trois pans arrière), aux mêmes UV que l'ancienne
  face intérieure (lambris aligné sur le monde). La face intérieure de la paroi et la face collée du doublage sont
  déclarées cachées (`Box.hide` : hors du résolveur, jamais écrites). Le niveau de détail garde les parois pleines.
- **Faces cachées retirées**, dans le modèle complet et dans le niveau de détail : `_cull` (une boîte du même repère et
  du même os animé contient la face) puis `cull_more` après le résolveur (union exacte de plusieurs boîtes, ou une
  boîte tournée qui contient la face et la tranche de 0,002 devant elle). Une face cachée n'est pas écrite (clé absente
  de `faces` : la face opposée reste simple face), une ouverture voulue garde `"texture": null` (en 1.44 les faces
  cachées étaient écrites ainsi), un élément sans aucune face n'est pas écrit. Une boîte du groupe `interieur` peut
  cacher une face extérieure : elle n'est omise que caméra dehors porte fermée, la coque est alors close. L'audit
  `COQUE` le vérifie à chaque génération (modèle sans le groupe `interieur`, 8 vues : 0 trou).
- **Niveau de détail** `models/entity/caravane_<id>_lod.bbmodel` (et sa copie dans `blockbench/`) : le même générateur
  reconstruit la caravane avec `caravlib.LOD = True` (prismes octogonaux d'un seul cube ; roues de 21 cubes : jante de
  12 tronçons au même point bas, rayons en 4 barres diamétrales vrillées, fond, moyeu, chapeau ; toile en lattes trois
  fois plus larges ; pignons en colonnes de largeur variable ; fenêtres : vitre au nu du cadre complet, un cadre, un
  appui ; jupes de galerie d'une pièce), puis retire le groupe `interieur`, les éléments de moins de 2 px sur leur
  deuxième plus petit côté (`LOD_MIN_PX`) et les petits accessoires (`LOD_DROP` : ressorts, meneaux, socles et
  chapiteaux des poteaux, équerres, platines, volutes, frettes, cordes, sangles des rouleaux, bagues de cheminée, une
  liane sur deux…), résout et retire ses faces cachées. Mêmes os (tous, vides compris : mêmes noms d'os animés), même
  texture (même nom, même ordre, sans image embarquée : le moteur lit le `.png`). Le générateur refuse un niveau de
  détail à plus de 35 % des éléments du complet, troué ou aux os animés différents, et dessine sa planche
  `<OUT>/caravane_<id>_lod.png` (complet et niveau de détail, de près et à ~30 blocs).
- **Rendu** : bois (occlusion peinte au-dessus des joints, clous de part et d'autre des abouts, nœuds cernés, usure
  claire des arêtes), fer (rivets en quinconce), toile (points de couture, recouvrement ombré des lés), porte (clous
  des traverses, pied sali), fenêtres en vitrail au plomb (croisée de 2 px dans l'axe des meneaux du modèle complet,
  résille de losanges, rideaux à embrasse, étagère et flacons), lanternes (suie, reflet, barreaux de la cage), rayons
  biseautés (`spoke`), chapeaux de moyeu boulonnés (`hub_cap`), corbeaux de bois sculpté sous les chapiteaux des
  poteaux intermédiaires (`corbeau_flanc_*`, 8 par caravane). Toujours ni coffre, ni marche, ni drapeau. Descripteurs
  inchangés à part `"interior"` : mêmes `dimensions`, boîtes de collision, places et cadrage de la caméra de pilotage.
  Porte (0 à −100°) et places contrôlées comme en 1.43 (`planches_143.py`, 0 problème).

| Caravane | Éléments 1.44 → 1.45 | LOD (part) | Faces dessinées 1.44 → 1.45 (LOD) | Clés retirées (complet / LOD) |
|---|---|---|---|---|
| `royale` | 810 → 822 | 258 (31,4 %) | 4 168 → 4 010 (1 319) | 777 / 194 |
| `guerrier` | 821 → 833 | 260 (31,2 %) | 4 245 → 4 085 (1 321) | 778 / 194 |
| `druide` | 930 → 942 | 313 (33,2 %) | 4 253 → 4 097 (1 378) | 785 / 195 |
| `arcanique` | 936 → 948 | 297 (31,3 %) | 4 786 → 4 621 (1 521) | 957 / 226 |
| `ingenieur` | 787 → 798 | 276 (34,6 %) | 4 075 → 3 878 (1 412) | 805 / 219 |

### Modèles 1.48 : finitions du thème, roues et dessous (caravanes 1–5)

Les générateurs de `tools/caravanes/` ajoutent à `royale`, `guerrier`, `druide`, `arcanique` et `ingenieur` des
finitions dans leur thème, sans toucher à ce qui fait marcher la caravane : mêmes os (animés ou non) et pivots, même
porte, mêmes places, mêmes boîtes de collision, même cadrage de la caméra de pilotage, groupe `interieur`, neige sur
les boîtes du toit, lanternes éteintes le jour et teinture (toile, lambrequins, rideaux) comme en 1.47. Toujours ni
coffre, ni marche, ni drapeau.

- **Module `caravane_finitions.py`**, appelé par `caravane_base.build` après le décor du thème (`communes` puis
  `theme`). Règle de conception, la même que le reste des générateurs : faces parallèles à 0,02 au moins, objets posés
  enfoncés de 0,02 dans leur support, rien qui ne fasse bouger une pièce existante par le résolveur (contrôlé : aucun
  des éléments 1.47 n'est déplacé ni retiré).
- **Communes aux cinq** : flèche sous la caisse entre l'essieu arrière et le train avant (os `essieu_ar`, frette de
  fer) ; frein arrière (deux sabots contre l'arrière des bandages, traverse, suspentes qui montent dans la ceinture
  arrière) et sa manivelle à l'angle arrière +x (vis, bras, poignée) ; tonnelet d'eau cerclé couché sur deux consoles
  de fer à l'arrière côté -x (hors du débattement de la porte), robinet de laiton ; corde lovée pendue à une cheville
  sur le flanc -x.
- **Roues** (`caravlib.wheel`) : rayons effilés au pied renforcé sur le premier tiers (légèrement vrillés : faces
  voisines jamais parallèles) avec filet du métal du thème et sabot de fer ; jantes cerclées (flanc peint `rim` : bois
  du thème, bandage de fer clouté, boue) et moyeux frettés (`hub_u` / `hub_v` : deux frettes de fer rivetées près des
  bouts, bague du thème au milieu), aussi dans les roues du niveau de détail (`wheel_lod`).
- **Peinture** (texture peinte par le générateur, aucune image extérieure) : bois bas salis à la hauteur où ils sont
  posés (ceintures, lisses basses, caissons : poussière qui monte du plancher, boue sous la caisse, éclaboussures ;
  ombre de l'avant-toit en haut des parois), toile tendue sur ses arceaux et affaissée entre eux (`sag`), panneaux du
  thème (rinceaux dorés de la `royale`, croix de Saint-André rivetées du `guerrier`, cercle de runes du `druide`, étoiles
  et constellations brodées sur la toile et croissant de l'`arcanique`, plaque rivetée à engrenage de l'`ingenieur`),
  porte cloutée de fer du `guerrier`. Nouvelles matières : `beam_bas`, `planks_bas`, `rim`, `hub_u`, `hub_v`, `bark`,
  `champignon`, `cut_flowers_r`, `cut_coil`.
- **`royale`** : couronne d'or sur l'arc du fronton (bandeau, cinq fleurons, bonnet, globe et croix) ; jardinières
  peintes et dorées sous l'étal, fleuries de rouge, blanc et or ; poêle, louche et marmite de cuivre pendues sous la
  tablette de l'étal.
- **`guerrier`** : bande de fer rivetée sur les deux flancs ; panoplies (écu clouté sur deux lances croisées) dans la
  travée haute de chaque flanc ; ustensiles de fer sous l'étal.
- **`druide`** : rameaux d'écorce qui montent sur les flancs de l'arc du fronton (brindille dressée, touffes de
  feuilles) ; polypores sur les caissons de bas de caisse ; trois champignons sur la galerie (hors de l'aplomb des
  bagages : aucune nouvelle boîte de collision) ; bottes d'herbes qui sèchent sous le fronton ; jardinières moussues.
- **`arcanique`** : croissant de lune et étoile dorés sur une tige au sommet de l'arc du fronton ; runes lumineuses
  (`glow_rune_moyeu_*`) sur les chapeaux de moyeu ; pas de jardinières (les caissons bas gardent leurs runes).
- **`ingenieur`** : conduite de cuivre basse sur le flanc -x (coudes dans la paroi, colliers), vanne à volant et son
  manomètre ; clé, marteau et lime pendus sous la tablette de l'étal.
- **Niveau de détail** : les nouvelles pièces y suivent les règles de la 1.45 (prismes d'un seul cube, pièces de
  moins de 2 px retirées) ; ce qui n'y tiendrait plus n'y est pas construit, pour que rien ne flotte (ustensiles
  pendus à une queue ou une chaîne, manivelle du frein, coudes et colliers de la conduite, volant de la vanne,
  touffes de la brindille). Y restent : tonnelet, flèche, sabots du frein, jardinières, couronne (bandeau et
  bonnet), runes de moyeu, champignons, corps de la vanne et manomètre, corde et écus (plaqués devant la
  paroi, sans leur cheville ni leurs lances).
- **Contrôles** à chaque génération : audit à 0 défaut (complet, coque sans l'intérieur, niveau de détail), porte et
  places (`planches_143.py`, 0 problème), descripteurs identiques à ceux de la 1.47 (seule la mise en forme de la
  liste `dyeable` change, une entrée par ligne). Texture 1024×1024 inchangée : l'atlas utilise 768 lignes au lieu de
  688. Captures en jeu avant / après (3/4 avant, profil, 3/4 arrière basse, nuit) : test `caravanes`
  (`CaravanLooksAGameTest`), images `caravanes_148a_*`.

| Caravane | Éléments 1.47 → 1.48 | Faces dessinées 1.47 → 1.48 (rapport) | LOD éléments 1.47 → 1.48 | LOD faces 1.47 → 1.48 (part du complet) |
|---|---|---|---|---|
| `royale` | 822 → 922 | 4 010 → 4 493 (×1,12) | 258 → 278 | 1 319 → 1 407 (31,3 %) |
| `guerrier` | 833 → 921 | 4 085 → 4 536 (×1,11) | 260 → 272 | 1 321 → 1 378 (30,4 %) |
| `druide` | 942 → 1 056 | 4 097 → 4 588 (×1,12) | 313 → 339 | 1 378 → 1 478 (32,2 %) |
| `arcanique` | 948 → 1 028 | 4 621 → 5 042 (×1,09) | 297 → 311 | 1 521 → 1 596 (31,7 %) |
| `ingenieur` | 798 → 882 | 3 878 → 4 312 (×1,11) | 276 → 288 | 1 412 → 1 478 (34,3 %) |

### Modèles 1.43 : portes et intérieurs (caravanes 6–10)

Générés par `tools/caravanes_b/` (`caravane_base_b.py` pour la structure commune, `generate_caravane_<id>.py` pour le
thème) : on régénère, on ne retouche jamais les `.bbmodel`, descripteurs ni textures à la main.

**Porte arrière animée** (`rear_door`). Groupe `porte`, enfant de `caisse`, fermé au repos. Le pivot est sur l'axe des
gonds, du côté gauche (+X, x = 0,32 bloc, `opts["door_hinge"] = -1` pour la droite). L'axe est 4,4 cm en arrière de la
face extérieure du vantail (pentures coudées), si bien que la porte s'ouvre vers l'extérieur sans toucher les
chambranles. Le groupe contient le vantail, les pentures et leurs nœuds, la poignée, la platine, la serrure, le loquet
intérieur et le décor du thème. Les gonds, battées et chambranles restent dans `caisse`. Le descripteur déclare la
même ouverture pour les cinq caravanes :

```json
"doors": [{"bone": "porte", "axis": "y", "angle": -100.0}]
```

Le vantail ouvert se rabat un peu au-delà de l'équerre contre la paroi arrière. `planches_b.py interieur` vérifie le
débattement de 0 à −100° par pas de 5° : le vantail ne traverse ni la caisse, ni les lanternes, ni les pièces
rapportées. Le brasero suspendu des chasseurs de dragons a été déplacé à droite de la porte (x = −0,64) pour
rester hors de ce débattement. Décor du vantail par thème :

- industrielle : hublot à bague de laiton ;
- ruines : masque de pierre moussu à joyau turquoise ;
- corsaire : hublot à bague dorée ;
- archimage : médaillon à cercle de runes lumineux ;
- chasseur de dragons : écu tendu d'écailles, fasce de fer et umbo d'os.

**Intérieur commun** (`interior`, avec `cabin` pour les banquettes) :

- tapis d'allée de la porte arrière à la porte avant ;
- doublage (lambris d'appui, cimaise, tenture) sur toutes les faces intérieures des parois ;
- tableaux de fenêtre dans le plan de la vitre ;
- banquettes rembourrées sous les quatre places (coussins et dossiers) ;
- lanterne au plafond au-dessus de l'arrière (os `lanterne_k`). C'est une pièce rapportée comme les lanternes du
  thème, ou une lanterne du modèle ;
- rideaux intérieurs des fenêtres arrière sur tringle (pattes de fer vissées dans le bandeau) ;
- deux étagères ouvertes dans les angles avant (1.44, à la place des bahuts ; `corner_shelf`) : fond, joues, socle,
  deux tablettes et dessus mouluré ; linge plié et coussin, pot couvert et caissette, rouleau d'étoffe. Le thème pose
  ses objets sur le dessus (y = 2,42).

Le thème meuble ensuite l'arrière par `opts["interior_fn"]`. Zones à respecter :

- allée libre : |x| < 0,42 ;
- volumes des passagers 1 à 4 libres (jambes, buste, tête : `cl.seat_zones`, vérifiés par `planches_b.py interieur`) ;
- mobilier haut contre les flancs à z < −0,57 seulement ;
- contre la paroi arrière, rien au-dessus de 1,96 devant les fenêtres.

Options de `cb.build` :

| Option | Défaut | Sens |
|---|---|---|
| `door_hinge` | `1` | Côté des gonds : 1 = gauche (+X), −1 = droite. |
| `door_angle` | `100` | Ouverture en degrés ; `angle` de `doors` = −`door_hinge` × `door_angle`. |
| `door_deco` | — | `f(m, os, d)` : décor du thème sur le vantail (`d` = cotes du vantail). |
| `door_mat`, `door_in` | `door`, `porte_ar` | Faces extérieure et intérieure du vantail. |
| `hinge_mat`, `handle_mat` | `iron_s`, `trim_s` | Pentures et gonds ; poignée et serrure. |
| `amenagement` | vrai | Intérieur commun (faux : caisse vide comme en 1.42). |
| `interior_fn` | — | `f(m, S, cs, B)` : mobilier du thème. |
| `lining`, `carpet`, `carpet_edge` | `lambris`, `tapis`, `beam_h` | Doublage, tapis et chant du tapis. |
| `glass_in` | `glass` | Face intérieure des vitres. |
| `reveals` | vrai | Tableaux de fenêtre (ferment les jours entre la vitre et les panneaux). |
| `front_glow` | faux | Ancien fond peint éclairé derrière la porte avant (1.42). |
| `interior_lantern_k`, `interior_lantern_z` | `6`, `−1,1` | Numéro de l'os `lanterne_k` et position z de la lanterne du plafond. |
| `interior_lantern_kw`, `interior_chain`, `rose_mat` | — | Lanterne du modèle, longueur de chaîne, rosace du plafond. |
| `shelf_back`, `cupboard_h` | `planks_v`, `2,38` | Fond (face visible) et hauteur des étagères d'angle. |
| `shelf_linen`, `shelf_pot`, `shelf_roll` | `linen`, `barrel_side`, `fabric` | Garniture des étagères d'angle. |
| `side_barrel` | vrai | Tonneau d'eau sous le plancher du flanc droit (1.44, à la place du coffre suspendu). |
| `lug_bale` | `toile_ballot` | Étoffe des ballots du toit (bagage `ballot`, 1.44, à la place de la malle) : par défaut une toile de jute neutre (trame, couture), commune aux cinq thèmes. |
| `bench_front`, `bench_wood`, `bench_trim`, `cushion_mat` | `banc`, `beam_v`, `trim_s`, `cushion` | Banquettes. |
| `drape_in` | `cut_drape` | Rideaux intérieurs des fenêtres arrière. |

**Mobilier par caravane**. Les éléments sont ceux du `.bbmodel` (1.42 → 1.43 → 1.44).

| Caravane | Mobilier du modèle | Pièces rapportées (repli) | Éléments |
|---|---|---|---|
| industrielle | établi à étau, engrenages, panneau à outils ; réservoir de cuivre, tuyauterie, vannes, manomètres ; caisses empilées | `copper_lantern` (`lantern`) | 904 → 1014 → 1003 |
| ruines | sarcophage à gisant, niche à urnes et crânes, jarres, amphore, masque de pierre, console, toiles d'araignée | `soul_lantern` (`lantern`), `skeleton_skull`, `cyan_candle` (`candle`), `cobweb`, `furnish:cyan_amphora` (`decorated_pot`) | 805 → 919 → 908 |
| corsaire | table à cartes (carte, boussole, longue-vue), carte murale, tonneaux de rhum à robinet, étagère à bouteilles, tonnelet du butin (bourse ouverte pleine de pièces d'or), filet à flotteurs | `candle`, `barrel`, `skeleton_skull` | 797 → 919 → 907 |
| archimage | bibliothèque à corniche, pupitre et grimoire, candélabre, fioles lumineuses, cercle de runes, globe ; plafond étoilé | `purple_candle` (`candle`), `amethyst_cluster`, `furnish:book_pile` (`bookshelf`) | 890 → 1007 → 999 |
| chasseur de dragons | arbalète murale, tonnelet de carreaux, crâne de dragon sur écu, caisse d'écailles ; peau d'écailles tendue, tonneau de lances, collier de crocs | `dragon_head`, `bone_block`, `skeleton_skull`, `red_candle` (`candle`) | 898 → 1038 → 1022 |

La lanterne du plafond reprend la lanterne du thème : `copper_lantern` pour l'industrielle, `soul_lantern` pour les
ruines, `lantern` pour le corsaire et les chasseurs de dragons, lanterne violette du modèle pour l'archimage. Pour les
chasseurs de dragons, c'est l'os `lanterne_7`, car le brasero occupe `lanterne_6`. Chaque caravane reste complète
sans aucun mod : chaque id de mod a un repli vanilla.

Ces ids sont des ids vanilla de 1.21.11, mais ne sont pas dans la liste vérifiée par le gametest :
`skeleton_skull`, `dragon_head`, `bone_block`, `cobweb`, `cyan_candle`, `purple_candle`, `red_candle`. Les ids
Furnish ont été relevés dans le jar du mod ; seul le nom est référencé et aucun fichier du mod n'est dans le dépôt.

Convention des crânes et têtes rapportés : `rot` y = 90 tourne la face vers −X (objet du flanc gauche tourné vers
l'allée), −90 vers +X, 180 vers +Z.

**1.44 : coffres, escaliers et drapeaux retirés** (demande des joueurs). Plus aucun coffre, malle, bahut ni coffre au
trésor dans les caravanes 6 à 10, ni dans le modèle ni en pièce rapportée (`minecraft:chest`, `trapped_chest`,
`ender_chest` ou coffre de mod), dedans comme dehors ; plus aucune marche, escalier ni échelle sur la caisse ; plus
aucun drapeau, bannière, étendard ni fanion. Rien n'a laissé de trou ni d'objet qui flotte :

| Caravane | Toit | Intérieur | Sous la caisse |
|---|---|---|---|
| industrielle | ballot de jute (au lieu de la malle de tôle) ; caisse sous la caisse de pommes de terre (au lieu de la malle) | étagères d'angle | bloc moteur (inchangé) |
| ruines | ballot de jute sous l'amphore (au lieu du reliquaire cerclé) | étagères d'angle | tonneau d'eau (au lieu du coffre) |
| corsaire | ballot de jute coiffé d'un rouleau de cordage (au lieu de la malle au trésor et du coffre vanilla rapporté) ; caisse sous la marmite | tonnelet du butin (au lieu du coffre au trésor), étagères d'angle | tonneau d'eau (au lieu du coffre) |
| archimage | ballot d'étoffe sous la pile de livres, caisse sous les bougies (au lieu des malles cerclées d'or) | étagères d'angle | tonneau d'eau (au lieu du coffre) |
| chasseur de dragons | caisse sous la marmite (au lieu de la malle) | tonnelet de carreaux (au lieu du coffre à carreaux), étagères d'angle | — |

- **Ballots** (bagage `ballot`) : balle de jute cousue (`toile_ballot`), dessus bombé, oreilles nouées aux deux
  bouts, arrimée par les cordes ou chaînes de la pile (deux liens de corde si elle ne l'est pas). Les sacs, caisses,
  tonneaux et couvertures roulées du toit restent.
- **Escaliers** : l'escalier de quatre marches sous la porte latérale gauche et celui sous la porte arrière sont
  retirés. Le bas de caisse boulonné (flancs) et le bas de caisse arrière, déjà en place derrière eux, ferment le
  dessous des portes ; la lisse sert de seuil. Les portes restent (la porte arrière s'ouvre toujours de 0 à −100°).
- **Drapeaux** : les deux grandes bannières des flancs (os `banniere_0` et `banniere_1`, avec leur tringle dorée, ses
  pommeaux et ses pattes) sont retirées des cinq caravanes, ainsi que le mât du toit et son fanion (os `banniere_2`) du
  corsaire et des chasseurs de dragons. Les bannières ne couvraient que les panneaux encadrés des flancs : on voit
  maintenant leur décor peint du thème (bordages filetés d'or, pierre à glyphes, runes, écailles, tôles rivetées),
  leurs cadres moulurés et leurs clous. Les lambrequins, la bâche et les rideaux restent. Le moteur anime encore les
  os `banniere_*` d'un modèle qui en aurait ; leur absence ne change rien d'autre.
- **Tonneau d'eau** (`side_barrel`) : couché entre les roues sous le flanc droit, engagé sous le bas de caisse et dans
  le caisson, deux étriers de fer, robinet de laiton vers l'arrière.
- **Cadrage** : les cotes `dimensions` (8,969 × 4,859) et `camera_focus` du descripteur restent celles de la 1.43,
  escaliers compris (`cb.FRAME_DIMS`) : la largeur cadre la caméra de pilotage (`CaravanCamera`), la longueur la place
  demandée à l'invocation. Même élévation (31°) ; la distance suit les nouvelles boîtes et raccourcit un peu.
- **Boîtes de collision collées à la géométrie** (`cb.collision_boxes`) : la caisse est solide en 1.44 (on marche sur
  le toit avec les `boxes`), donc aucune boîte n'est plus haute ni plus large que ce qu'on voit, à 5 cm près (il n'y a
  plus de boîte du pont au sommet du chargement, ni de boîte de caisse aussi large que l'avant-toit jusqu'au faîtage) :
  - dessous de caisse et perron jusqu'au bas de caisse boulonné : ± 1,28, y 0 → 1,42, z −2,66 → 2,35 ;
  - roues : la boîte inscrite dans le haut de chaque paire (coin sur le bandage), jusqu'à la jante (± 1,61, moyeux
    exclus) : arrière y 0 → 1,42, z −2,17 → −0,73 ; avant y 0 → 1,09, z 0,76 → 1,84 ;
  - parois (panneaux et moulures) : ± 1,14, y 1,42 → 3,10, z −2,45 → 1,45 ; le perron reste ouvert sous l'auvent ;
  - bord de l'avant-toit : ± 1,36, y 3,10 → 3,17 ; puis l'arc du toit en tranches de 6 cm (`ROOF_STEP`), chacune aussi
    large que l'arc à son sommet (± 1,27 à 3,23 … ± 0,22 à 3,59), de z −2,75 (arrière de l'avant-toit) à 2,12 (bout
    de l'auvent) : on n'enfonce jamais de plus de 6 cm dans la toile ;
  - objets du toit (bagages et leurs pièces rapportées solides, chaudière et cheminée, cristaux, crâne de dragon) :
    carte des hauteurs au pas de 10 cm (haut exact de chaque élément, même tourné, sur la verticale de la case),
    regroupée du plus haut au plus bas en rectangles de même hauteur à 6 cm près, une boîte au sommet de chacun ; pas
    de boîte de moins de 20 cm de côté (cornes, crêtes, tiges), ni pour les toiles d'araignée, bougies, lanternes,
    chaînes, paratonnerres et cordes.

  | Caravane | Boîtes (dont objets du toit) | Plus haute 1.43 → 1.44 | Distance de la caméra 1.43 → 1.44 |
  |---|---|---|---|
  | industrielle | 47 (35) | 4,95 → 4,95 (cheminée) | 8,37 → 7,95 |
  | ruines | 31 (19) | 4,41 → 4,41 (cristal) | 7,68 → 7,22 |
  | corsaire | 34 (22) | 4,82 → 4,22 (tonnelet rapporté à l'avant du toit) | 8,22 → 7,62 |
  | archimage | 30 (18) | 4,22 → 4,19 (globe) | 7,50 → 7,40 |
  | chasseur de dragons | 37 (25) | 4,89 → 4,47 (cornes du crâne) | 8,35 → 7,90 |
- **Rien ne flotte** : `planches_b.py flottants` (aussi écrit sur la planche `interieur`) cherche les groupes d'éléments
  et de pièces rapportées qui ne touchent pas la caravane, à 3,5 cm près (le résolveur tient les plans découpés à
  1/32 de bloc des faces voisines). Une pièce suspendue tient par sa chaîne, une lanterne posée par son socle, une
  vitre par son encadrement. Il a trouvé, dès la 1.43, les tringles des rideaux de la porte avant et des fenêtres
  arrière, à quelques centimètres de la paroi : elles ont maintenant des pattes de fer. Il a aussi trouvé, chez
  l'archimage (lanternes du modèle), les bandes des bouts du lambrequin avant : elles sont accrochées au fleuron de la
  potence par un crochet doré. Résultat : aucun flottant sur les cinq caravanes.

Planches de contrôle :

```bash
CARAVANES_B_OUT=<dossier> CARAVANES_B_AVANT=<apercus 1.42> python3 tools/caravanes_b/planches_b.py interieur [id …]
```

Pour chaque caravane, la planche montre :

- la vue de pilotage, porte fermée puis ouverte ;
- le 3/4 arrière haut ;
- l'intérieur par la porte, à hauteur d'homme ;
- la coupe de dessus avec les quatre passagers ;
- trois vues depuis les places assises.

Elle donne aussi le résultat du débattement de la porte et des volumes des passagers. `avant_apres` compare avec les
aperçus 1.42.

### Modèles 1.45 : intérieur à part, LOD, faces cachées et finitions (caravanes 6–10)

Les générateurs `tools/caravanes_b/` produisent, pour chaque caravane, le modèle complet et son niveau de détail,
dans le contrat de la 1.45 (voir « Optimisation (1.45.0) »). Rien de ce qui a été retiré en 1.44 ne revient (ni
coffres, ni marches, ni drapeaux). La vue de pilotage ne change pas : `dimensions` et `camera_focus` sont les mêmes
qu'en 1.44.

- **Groupe `interieur`** (`cb.build`) : un os `interieur` (enfant de `caisse`, même pivot, sans rotation) porte tout ce
  qui ne se voit que de l'intérieur. On y trouve les banquettes, leurs coussins et dossiers, le tapis et la rosace du
  plafond, la lanterne du plafond (os `lanterne_6`, `lanterne_7` chez les chasseurs), les rideaux arrière, les
  étagères d'angle et le mobilier du thème. Ses pièces rapportées portent `"interior": true` dans le descripteur
  (5 chez le corsaire : la lanterne du plafond, deux chandelles, un tonnelet et un crâne).
- **Éclairage intérieur** : les éléments de ce groupe s'appellent `lit_*` (sauf les `glow_*` et les plans `cut_*`). Le
  moteur les éclaire à la lumière de la lanterne intérieure, avec son scintillement.
- **Faces cachées** : une face entièrement recouverte par une autre boîte pleine du même repère, qui la dépasse (collée
  ou enfouie), n'est plus écrite. Sa clé est absente de `faces`, et la face opposée reste simple. Une ouverture voulue
  garde `"texture": null`.
- **LOD** (`models/entity/caravane_<id>_lod.bbmodel`, `cl.lod_json`) : même repère, mêmes os et même atlas (une seule
  texture, au même rang). Il ne contient ni l'intérieur (l'os `interieur` reste, vide) ni les éléments de moins de
  2 px de côté. Les faces cachées sont recalculées sur ce seul ensemble : une face que masquait un détail retiré
  redevient visible.
  - Le choix se fait sur ce qu'on voit de loin (`cl.visible_pixels`). Le modèle complet est rendu en tampon
    d'identifiants, alpha de l'atlas compris, depuis 16 points de vue (8 directions, 10° et 32° de haut) à 25 blocs,
    à la densité de pixels d'un écran 1080p (champ vertical de 70°).
  - Toutes les vitres et lumières vues sont gardées. Viennent ensuite les éléments les plus vus, jusqu'à 35 % du
    nombre d'éléments du modèle complet.
- **Finitions** :
  - roues : rais biseautés (arête claire, flanc ombré, ombre de la jante et du moyeu), flancs de jante peints (ombre
    du bandage, joints, cheville), bandage boulonné à arête polie et bande de roulement usée par la route, moyeu à
    deux cercles de fer peints. Les rais de fer de l'industrielle ont le même biseau, en fer (`rai_fer`) ;
  - fenêtres éclairées : lumière chaude plus vive en haut (lanterne du plafond), banquette dans l'ombre, rideaux tirés
    sur les côtés, bandeau de vitrail en losanges, croisillons qui portent leur ombre sur le verre, reflet en biais ;
  - fer : joints de plaques et rivets bombés (reflet, ombre portée) ;
  - vitre des lanternes du modèle (aperçus, lanternes `glow_lamp`) : flamme en goutte sur sa mèche, suie sous le
    chapeau, reflet. Les lanternes violettes de l'archimage ont une cage (deux barreaux par face, de part et d'autre
    de la flamme, et une ceinture autour des montants) ;
  - patin de frein devant chaque roue arrière (bois à semelle de fer, desserré, à 6 cm du bandage) et son levier de
    fer jusque sous le bas de caisse ;
  - deux frettes de fer sur chaque limon des brancards.
- **Boîtes de collision** : elles sont recalculées sur la géométrie finale (`cb.collision_boxes`). Les nouveautés sont
  sous la caisse ou sur les brancards, et ne changent pas les boîtes.

  | Caravane | Éléments 1.44 → 1.45 | LOD | Faces cachées retirées (complet / LOD) | Pixels changés à 30 blocs |
  |---|---|---|---|---|
  | industrielle | 1003 → 1011 | 353 (34,9 %) | 542 / 78 | 7,1 – 8,4 % |
  | ruines | 908 → 916 | 320 (34,9 %) | 546 / 83 | 7,3 – 9,9 % |
  | corsaire | 907 → 915 | 320 (35,0 %) | 543 / 69 | 4,7 – 6,4 % |
  | archimage | 999 → 1042 | 364 (34,9 %) | 725 / 124 | 7,4 – 11,1 % |
  | chasseur de dragons | 1022 → 1030 | 360 (35,0 %) | 560 / 101 | 3,8 – 5,2 % |

  Les pixels changés (écart > 40 sur 255) se trouvent surtout sur les arêtes fines : bas de caisse, galons, petites
  ferrures et rouages de l'industrielle. La silhouette, les roues, les vitres et leurs rideaux et les garnitures
  dorées restent en place. Les audits sont à zéro. La porte balaie de 0 à −100° sans rien traverser. Les volumes des
  passagers restent libres, et rien ne flotte.

Planche du LOD :

```bash
CARAVANES_B_OUT=<dossier> python3 tools/caravanes_b/planches_b.py lod [id …]
```

Pour chaque caravane, la planche montre le modèle complet (pièces rapportées comprises), le LOD (pièces rapportées
extérieures) et l'écart en rouge. Les vues sont faites à 30 et 20 blocs, à la densité d'un écran 1080p, et agrandies
deux fois.

### Modèles 1.48 : un thème plus affirmé pour chaque caravane (caravanes 6–10)

Les générateurs `tools/caravanes_b/` donnent à chaque caravane des détails de son thème, dans le contrat de la 1.45
(intérieur à part, LOD, faces cachées). Rien de ce qui a été retiré en 1.44 ne revient : ni coffres, ni marches, ni
drapeaux. Ne changent pas :

- la vue de pilotage (`dimensions`, `camera_focus`) ;
- les os, les pivots animés, `doors`, `seats` et `dyeable` ;
- les lanternes et leurs `lights` ;
- les boîtes de collision du corps.

**Commun** (`caravane_base_b.py`, `carlib_b.py`) :

- roues : rais galbés (`taper` : un pied plus large sur le premier tiers depuis le moyeu) et frette intérieure du
  moyeu (`inner_band_mat`) ;
- dessous (`underside`, option `fleche`) : flèche ferrée de trois frettes entre les deux trains, deux tirants jusqu'à
  l'essieu arrière, seau à graisse pendu à son crochet. L'industrielle garde son dessous mécanique (`fleche=False`) ;
- `panel_ornament` (`cl.begin`) : l'ornement des panneaux encadrés est propre au thème et remplace le losange.
  Il n'agit pas chez le chasseur, dont les panneaux sont en écailles ;
- `window_box` : jardinière sous une fenêtre de flanc, posée sous l'appui sur deux consoles. Les plantes sont des plans
  croisés `cut_*`, qui ne cachent que le bas de la vitre ;
- peintres découpés `p_cut_fougere_f`, `p_cut_herbes_f`, `p_cut_lierre_f`.

**Par caravane** :

- **Industrielle** :
  - plaques rivetées à engrenage et flamme sur les panneaux ;
  - cornières de tôle rivetées aux quatre poteaux d'angle ;
  - conduite de vapeur en cuivre le long du flanc droit : colonne montante, coude et brides de laiton, colliers,
    volant de vanne, sifflet qui fume (nouvelle particule `vapeur` à sa bouche) ;
  - râtelier d'outils (pelle à charbon, pioche) sur le panneau arrière gauche ;
  - bas de caisse en tôle.
- **Ruines** :
  - glyphe ancien en méandre, incrusté de turquoise, sur les panneaux ;
  - mousse sur les embouts des arceaux ;
  - pinacles de pierre ébréchés et moussus aux quatre coins du toit ;
  - lierre aux poteaux d'angle ;
  - jardinières de pierre (fougères, herbes fleuries) sous trois fenêtres.
- **Corsaire** :
  - rose des vents dorée à nord rouge sur les panneaux ;
  - roue de gouvernail (bois clair, poignées et moyeu dorés) sur le panneau arrière gauche ;
  - ancre dorée (jas de bois cerclé, organeau, corde) sur le panneau arrière droit ;
  - cloche de poupe en laiton au-dessus de la porte arrière (au-dessus du vantail ouvert) ;
  - bas de caisse en bordages.
- **Archimage** :
  - croissant de lune doré et étoiles sur les panneaux ;
  - tourelle de mage au milieu du toit, à la place du casier à parchemins (même os `bagage_3`). Elle a une tour à
    runes percée de quatre fenêtres violettes lumineuses, des pilastres et une corniche dorés, une flèche à gradins de
    toile étoilée, une aiguille et un cristal lumineux. Son sommet est à 4,125, sous le haut actuel du modèle ;
  - deux carillons de cristaux lumineux sous l'avant-toit arrière ;
  - jardinières de lavande et de fougères (consoles dorées) sous les trois fenêtres.
- **Chasseur de dragons** :
  - grandes épines d'os, à pointe de corne, recourbées vers l'arrière sur les embouts des deux arceaux arrière (pas
    sur l'arceau avant, que domine le crâne) ;
  - serre de trois griffes aux quatre coins des rives ;
  - bas de caisse en écailles ;
  - frettes de moyeu en os.

**Deuxième passe** (plus visible sous les angles de jeu : trois quarts avant, profil, arrière bas) :

- Commun :
  - larmier saillant au-dessus de chaque fenêtre de flanc (`window()`, option `hood`) : corniche dorée, fronton en
    retrait, deux consoles ;
  - bois plus chaud et plus veiné (`_plank_boards`, `_heavy_grain`) : veines sombres plus nombreuses, filets clairs,
    arête haute des lames éclaircie ;
  - palettes de bois réchauffées chez l'industrielle, la corsaire et le chasseur.
- Une pièce-signature par thème, sur le panneau d0..ZRA des flancs ou sur le toit :
  - industrielle : grand volant denté de laiton (12 dents, 6 rayons) à gauche, un plus petit (10 dents, 5 rayons) à
    droite ;
  - ruines : brèche de pierre aux lèvres moussues d'où jaillit un éventail de six cristaux turquoise lumineux, adossés
    au flanc ;
  - corsaire : sabord agrandi (0,46 × 0,44), caronade plus grosse à bourrelet doré, mantelet relevé, rouge dedans ;
  - archimage : lunette d'astronome à l'avant gauche du toit (colonne dorée sur semelles croisées, tube de toile
    étoilée cerclé d'or, pare-soleil, lentille lumineuse ; sommet à 4,11) ;
  - chasseur : écu en losange d'écailles cerclé d'os, corne d'os en umbo, deux lances de chasse croisées derrière.
- Pas faits :
  - consoles sous l'avant-toit : le lambrequin les cacherait ;
  - volets : il reste moins de 6 cm de part et d'autre des fenêtres ;
  - boue au bas des parois : le peintre ne sait pas quelle face est en bas.

**Mesures** (avant : 0b205342a, 1.47.0 ; après : les deux passes) :

| Caravane | Quads du complet | Éléments | Quads du LOD (part du complet) | Éléments du LOD | Atlas |
|---|---|---|---|---|---|
| industrielle | 5344 → 6287 (× 1,18) | 1011 → 1174 | 1910 → 2264 (36,0 %) | 353 → 410 | 1024 × 1024 |
| ruines | 4765 → 5487 (× 1,15) | 916 → 1065 | 1712 → 1996 (36,4 %) | 320 → 372 | 1024 × 1024 |
| corsaire | 4762 → 5538 (× 1,16) | 915 → 1053 | 1721 → 2014 (36,4 %) | 320 → 368 | 1024 × 1024 |
| archimage | 5352 → 6025 (× 1,13) | 1042 → 1176 | 1935 → 2227 (37,0 %) | 364 → 411 | 1024 × 1024 |
| chasseur de dragons | 5433 → 6253 (× 1,15) | 1030 → 1172 | 1904 → 2216 (35,4 %) | 360 → 410 | 1024 × 1024 |

La première passe seule donnait × 1,10 à × 1,13.

- Budget de la 1.48 tenu : complet ≤ 1,3 × 1.47 et LOD ≤ 45 % du complet. Le LOD garde les mêmes os, portes, lanternes
  et la même texture.
- Les audits sont à zéro : aucune face coplanaire, aucun trou, aucune pièce trop fine.
- Descripteurs :
  - identiques à la 1.47 sauf deux points ;
  - les boîtes des objets du toit, recalculées sur la géométrie, changent chez l'archimage et chez les ruines.
    Archimage : la tourelle remplace le casier (3 boîtes), la lunette ajoute une boîte (30 → 31). Ruines : les 2 boîtes
    du rouleau de gauche sont un peu plus étroites ;
  - l'industrielle a une particule `vapeur` de plus.

**Vues en jeu** : `CaravanLooksBGameTest`, dans le scénario `caravanes`, utilise une bande à part, au sud du terrain.
Pour chaque caravane, il fait cinq captures à 6–7 blocs :

- `caravanes_148_b_<id>_avant` : trois quarts avant gauche ;
- `…_profil` : profil gauche ;
- `…_arriere_basse` : trois quarts arrière droit, vu bas ;
- `…_neige` : vu d'au-dessus, la neige posée. Le test vérifie que la neige se pose sur le toit ;
- `…_nuit` : de nuit, quelqu'un à bord. Le test vérifie que les lanternes sont allumées.

Il compte les 25 captures. Les captures « avant » ont été faites avec les modèles de la 1.47 sur la branche
`feat/caravanes-148-visuel-b` (commit e749e4154). Les captures « après » ont été faites après la première passe
(commit 8f1c9b097), puis après la deuxième (commit 54261a2f8). Elles remplacent les précédentes sur les branches
`test-results-<variante>-feat-caravanes-148-visuel-b`. Les quatre variantes (vanilla, lithium, decor,
sodium) sont vertes, en solo comme en serveur dédié.

## Tests

- JUnit : `CaravanMotionTest` (cinématique, attelage, pentes, murs, eau, place libre), `CaravanSpecTest` (descripteurs),
  `BedrockGeoTest` / `CaravanModelTest` (chargeur Bedrock sur un petit cheval de test écrit pour le dépôt, os animés de la
  caisse, armures). `ExternalHorseLocalTest` lit le vrai fichier du mod de chevaux en local seulement
  (`-Dmedievalships.test.swem=<dossier assets/autonomous_colored_horses>`), sauté sinon.
- JUnit 1.42.0 : `CaravanGearsTest` (appuis, recul tenu, appui verrouillé, mode « maintenir », vitesses des paliers,
  réactions et phrases, phrases dans les deux langues, à-coup, pendule, geste du cocher, lecture des pièces),
  `HorseReactionsTest` (contact de chaque sabot une fois par foulée au pas, au trot et au galop ; réactions sur
  l'encolure, la tête et la queue seulement, cabrage à 30 % au plus, `SlowDown` plafonné au galop ; grattage après une
  longue attente).
- En jeu : `CaravanGameTest` (scénario `caravanes` de `ShipClientGameTest`) : montée et descente de palier par de vrais
  appuis, recul tenu, mode « maintenir », bulle au-dessus du cocher, réaction du cheval déclenchée, sons du cocher
  demandés, pas des sabots joués, fers à cheval du HUD, trois appuis jusqu'au galop (cabrage), pièces du descripteur de
  test (`src/gametest/resources/medievalships_test/caravane_pieces_test.json` : lanternes vanilla, un objet de mod
  absent et son repli, un objet sans rien ; la caisse de Farmer's Delight est dessinée par le mod dans la variante
  `decor`, par son repli ailleurs) et ids vanilla. Captures : `caravanes_6_bulle`, `caravanes_7_hud`,
  `caravanes_8_lanterne_nuit`.
- JUnit 1.43.0 : `CaravanDoorTest` (lecture de `doors` : valeurs par défaut, entrées refusées, quatre battants au plus,
  aucun avertissement sur les dix descripteurs ; battement amorti, butée frappée en mouvement, rebond, jamais au-delà de
  l'ouverture ; règles d'ouverture), `CaravanRigDoorTest` (le battant tourne de `angle × ouverture` autour de ses gonds
  avec sa lanterne ; battant absent ignoré ; modèle sans porte), `CaravanRoadsTest` (multiplicateurs, moyenne roues /
  cheval, signe du HUD, contenu des deux tags, vitesses atteintes : chemin × 1,2, sable × 0,7, bornes des réglages),
  `CaravanCameraTest` (pour les dix descripteurs et le gabarit : angle entre 31° et 32° ; à 50°, 70°, 90° et 110° de
  champ, la route à 8 blocs devant le cheval visible par-dessus le toit au zoom par défaut et plus loin ; caisse entière
  dans le cadre, de plus près que le cadrage des navires ; tête du cheval
  dans le cadre ; la caméra des navires cachait la route).
- En jeu 1.43.0 (`CaravanTrunkGameTest`, dans le scénario `caravanes`, solo et serveur dédié) : caméra de pilotage
  (mesurée sur la vraie caméra : angle ≤ 32°, route à 8 blocs visible par-dessus le toit, distance et largeur à l'écran journalisées), E assis ouvre la malle, Maj + vrai clic droit l'ouvre (titre, rangées),
  porte ouverte pendant ce temps (état serveur, battement côté client ; angle de l'os si le modèle a des battants),
  objets rangés par l'écran et par l'API vus aussitôt, joueur non autorisé refusé (et trop loin, et retiré de la liste),
  fermeture au renvoi avec la pile du curseur rendue et rien au sol, malle retrouvée avec une autre caravane et relue
  depuis sa forme sauvegardée (composants compris), porte ouverte pour le propriétaire derrière la caravane et pour un
  passager qui s'assoit à l'intérieur, vitesse mesurée sur chemin > herbe > sable et signe du HUD ; en solo, la malle est
  aussi retrouvée après le redémarrage du monde. Captures : `caravanes_9_camera_cheval`, `caravanes_10_porte_arriere`,
  `caravanes_11_interieur_avant`, `caravanes_11_interieur_arriere`, `caravanes_12_malle`, `caravanes_13_route_hud`.
- JUnit 1.44.0 : `CaravanRoadFollowTest` (choix sur grilles : tout droit, carrefour, T ; ligne droite de largeur 1 et 3 ;
  virage à 90° de largeur 1, 3 et 5 dans les deux sens ; les dix caravanes aux trois paliers ; ralentissement dans un
  virage serré au galop ; courbe douce de rayon 30 ; tout droit à travers un carrefour ; barre d'un T ; bout de route ;
  pas de départ à côté d'une route ; gauche/droite reprennent la main et le suivi revient après 10 ticks ; braquage
  borné), `CaravanSpursTest` (élan, rien sous le galop, 4 éperons puis refus, coups trop rapprochés, retour un par un,
  vitesses réelles de l'attelage dans les deux modes, bornes des réglages, geste du cocher, réaction du cheval).
- En jeu 1.44.0 (`CaravanDriveGameTest`, dans le scénario `caravanes`, solo et serveur dédié) : Sprint sous le galop
  sans effet ; au galop, un coup d'éperons dépasse le galop (pic > 1,3 ×, moyenne > 1,25 ×) ; molettes du HUD,
  réactions et sons côté client ; quatre éperons puis refus (vitesse 75–95 % d'avant) ; un éperon revient à l'arrêt ;
  mode « maintenir » ; route de `dirt_path` en L lancée sans direction : le cheval prend le virage et reste sur la route
  (part sur le chemin > 85 %, cap final ≈ 90°), la touche droite reprend la main puis le suivi revient ; route en T :
  il tourne sur la barre. Captures : `caravanes_14_eperons_hud`, `caravanes_15_suivi_virage`, `caravanes_16_suivi_hud`.
- JUnit 1.44.0 : `CaravanHullTest` (pour les dix descripteurs, les cellules couvrent les boîtes de la caisse et du
  cheval et rien à 0,6 du flanc ni au-dessus du toit ; un marcheur s'arrête contre le flanc de la royale ; un attelage
  qui roule pousse devant et de côté, du bon côté, hors du flanc sans traîner, jamais plus de 0,6 par tick, un mouton
  sous la tête sort du poitrail ; debout sur le toit, remonté dessus, pas sur le dos du cheval ; aucune place de descente
  dans la caisse ou contre le cheval, droit ou tourné à ±35°), `PilotCameraFreeLookTest` (la souris seule tourne la
  caméra, l'angle suit le cap, hauteur bornée ; à l'arrêt elle reste ; en roulant, retour progressif après le délai, sans
  dépasser, par le plus court ; 0 = jamais ; les navires gardent le clic), `CaravanRigSwayTest` (à 1,8 : tangage et roulis
  du galop × 1,6 à 2, rebond du trot × 1,6, roulis au trot, léger balancement au pas, un peu de lacet ; à 1 : sans lacet,
  comme en 1.43.0 ; rien à l'arrêt).
- En jeu 1.44.0 (`CaravanSolidGameTest`, dans le scénario `caravanes`, solo et serveur dédié, avec la royale) : le
  joueur qui marche vers le flanc avec la vraie touche s'arrête contre lui (vu aussi par le serveur) ; debout sur le
  toit, en survie, il y reste pendant qu'elle roule plus de 3 blocs, emporté, sans être déconnecté pour vol ; Maj le fait
  descendre du banc à côté, hors de la caisse et du cheval ; l'attelage lancé sur lui l'écarte de son chemin (et un
  villageois aussi, côté serveur) sans le traverser ; en conduisant, la souris seule (sans clic) tourne la caméra, le
  joueur ne tourne pas, l'angle reste à l'arrêt et revient progressivement derrière après le délai en roulant. Captures :
  `caravanes_14_flanc`, `caravanes_15_toit`, `caravanes_16_pousse`, `caravanes_17_camera_souris`,
  `caravanes_18_tangage_trot`.
- JUnit 1.45.0 :
  - `BbModelHiddenFaceTest` : face absente cachée, face sans texture trouée.
  - `CaravanRigidGroupTest` : pour les dix modèles, à l'arrêt, en roulant, porte ouverte, de loin, avec un os caché,
    avec un os porté bougé à la main, par texture, caisse en miroir, les groupes rigides donnent les mêmes faces dans le
    même ordre que le chemin face par face ; un puits ordinaire les reçoit toujours une à une.
  - `CaravanHullCacheTest` : pour les dix descripteurs tournés, mêmes petites boîtes, mêmes poussées et même
    profondeur avec et sans cache, pour 1 200 corps tirés au hasard autour de chaque caravane.
- En jeu 1.45.0 (`CaravanPerfGameTest`, dans le scénario `caravanes`, solo) :
  - Les dix caravanes en rang, vues de 13 et de 40 blocs, de jour et de nuit. Chaque fois, mesure du dessin de 1.44.0
    puis de 1.45.0 : temps du fil de rendu par image (moyenne, 95e centile), faces, pièces, caravanes en `_lod`, sans
    ou avec leur intérieur.
  - Captures des deux façons, animations figées, comparées pixel par pixel : moins de 0,5 % de pixels différents à
    13 blocs, porte arrière ouverte, et assis à l'intérieur (avec une pièce `interior` de test).
  - Portes fermées vues de dehors : intérieurs laissés de côté. Porte ouverte : intérieur dessiné. Assis à l'intérieur,
    porte refermée : intérieur dessiné.
  - Serveur : coût d'un tick de caravane (part vanilla, mouvement, poussées) et des collisions, à l'arrêt puis en
    roulant parmi 20 moutons, boîtes de 1.44.0 puis en cache.
  - Captures : `caravanes_19_perf_pres_jour_avant/_apres`, `caravanes_19_perf_loin_jour_avant/_apres`,
    `caravanes_19_perf_porte_ouverte_avant/_apres`, `caravanes_19_perf_siege_avant/_apres`.
- JUnit 1.46.0 :
  - `CaravanChatterSituationTest` : 45 phrases et plus, dans les deux langues et en français ; choix de la situation
    par biome ; délais, priorités, attente de 15 s ; jamais pendant un palier, un air ou un sifflet ; cœur et repas sans
    cocher ; nom du cheval.
  - `CaravanWeatherTest` : neige qui monte en 2 min et fond en 3 min, séchage en 1 min, boue après 48 blocs, lavée par
    l'eau et la pluie, sol boueux par bloc.
  - `CaravanLanternsTest` : seuils de lumière, pas de clignotement, nuit à l'horloge, allumage une par une en 1 s,
    lanterne intérieure, `lanternsAuto` à `false`.
  - `CaravanRoofSnowTest` : neige sur le dessus des boîtes hautes seulement, jamais au-delà d'un bord, 0 à 2 px,
    irrégulière.
  - `CaravanHandGestureTest` : main à la bouche 1,1 s, geste d'allumage, air.
  - `CaravanShadesTest` : pour les dix modèles et leur `_lod`, mêmes faces avec ou sans groupes rigides ; verre des
    lanternes éteint, boue des roues, lanterne intérieure.
- En jeu 1.46.0 (`CaravanLifeGameTest`, dans le scénario `caravanes`, solo et serveur dédié) :
  - Lanternes éteintes à midi (la royale, et une caravane de l'archimage à côté). À 13 000 : allumage (cause crépuscule, bras levé, phrase du crépuscule, sons du briquet).
    Lanterne intérieure allumée seulement quand quelqu'un est assis dedans. Éteintes à l'aube. Toujours allumées avec
    `lanternsAuto` à `false`.
  - Pluie : phrase de pluie remarquée, bulle de la phrase forcée, texte en français, caisse mouillée.
  - Neige simulée sur le toit (faces de neige envoyées), mouillée et boueuse, puis séchage.
  - Repas (`CaravanChatterEvents.meal`) mis en attente ; nom du cheval synchronisé et dit dans la bulle.
  - Main à la bouche au sifflet (troisième personne).
  - Captures : `caravanes_19_lanternes_jour`, `caravanes_19_lanternes_nuit` (lanternes vanilla accrochées de la royale),
    `caravanes_19_lanternes_verre_jour`, `caravanes_19_lanternes_verre_nuit` (lanternes à verre de l'archimage),
    `caravanes_18_parole_pluie`, `caravanes_20_neige_toit`, `caravanes_20_mouillee_boueuse`, `caravanes_21_geste_sifflet`.
- Non testé automatiquement (1.46.0) : les vrais événements du lien (l'API du cheval compagnon n'est pas encore
  branchée) ; les pays, villages, monstres et kilomètres en vrai trajet (couverts par JUnit) ; le geste en première
  personne (pas fait) ; la boue venue d'un vrai sol boueux en jeu (simulée).
  - `HorseBondTest` : seuils, cœurs, progression, jamais à la baisse, seuils invalides remplacés, bonus à 2, 3, 4 et 5
    cœurs et leurs réglages.
  - `HorseCareTest` :
    - aliments ;
    - éperons rendus (un, tous, l'éperon doré dépensé d'abord puis perdu à l'usage, aucun sans éperons) ;
    - éperon de plus et recharge plus rapide avec le lien ;
    - caresse qui calme après un refus ;
    - délais ;
    - noms nettoyés ;
    - un clic sur le cheval ou sur la caisse (de côté, de face, de derrière, attelage tourné), trop loin.
  - `HorseFearTest` : la nuit seulement, en marche seulement, une fois par monstre, délai, monstre le plus proche,
    oubli, écart (60 % au plus bas, jamais d'arrêt, un à la fois), angle du regard.
  - `HorseCareAnimTest` : animations propres ou procédurales, enveloppe, le repas baisse le mors et ne bouge que les
    os de l'encolure, oreilles en avant ou couchées, regard à gauche et à droite, geste de la caresse du cocher.
- En jeu 1.46.0 (`CaravanBondGameTest`, dans le scénario `caravanes`) :
  - En survie, une carotte donnée par le vrai clic droit sur le cheval : mangée, un éperon revient, le lien monte. Côté
    client, le cheval mange.
  - Trop tôt : rien n'est mangé, la carotte reste.
  - Une carotte sur la caisse : on monte comme avant.
  - Une botte de foin rend tous les éperons ; une carotte dorée, tous plus l'éperon doré, vu sur le HUD.
  - Une étiquette renommée nomme le cheval, nom lu côté client ; `/caravane nom`, `/caravane cheval`, l'API.
  - La touche G sur la banquette : le lien monte, le geste du cocher et la réponse du cheval côté client ; trop tôt,
    rien.
  - Trois cœurs : un éperon de plus (serveur et client), cœurs du HUD et éclat du nouveau, sifflet +16.
  - Un husk près de l'attelage en marche : rien de jour ; la nuit, frayeur et regard vers lui (à gauche).
  - Une explosion à 4 blocs : écart vu côté client, ralentissement bref sans arrêt.
  - Cinq cœurs : le cheval salue son propriétaire qui revient.
  - Les événements de `CaravanBond` sont reçus.
  - Captures : `caravanes_146_cheval_mange`, `caravanes_146_coeurs_hud`.
- Non testé automatiquement (1.46.0) :
  - la caresse qui calme après un vrai refus d'éperon en jeu (couverte par JUnit) ;
  - le cheval externe (mod sous licence fermée, absent de la CI ; vérifié en local par le rendu de ses animations) ;
  - le salut et la frayeur vus par un autre client ;
  - l'écoute réelle des sons.
  - `CaravanSlopeTest` : plat, montée et descente régulières, bornes, téléportation ; descente de un sur trois au galop
    freinée sous le plafond sans à-coup ; côtes de un sur trois, un sur deux et un sur un gravies jusqu'en haut avec et
    sans pentes (la 1.45 franchit, la 1.46 aussi).
  - `CaravanFordTest` : profondeur (sec, gué, profond), part de l'attelage dans l'eau, vitesse, gouttes ; un gué de
    30 blocs traversé plus lentement, l'eau profonde arrête toujours.
  - `CaravanTracksTest` : file bornée (la plus ancienne remplacée), effacement et nettoyage, segments d'une roue et
    coupures, orientation des empreintes.
  - `CaravanArrowsTest` : flèche au flanc arrêtée, boîte la plus proche d'abord, flèche plantée qui suit la pose, texte
    synchronisé (borné, entrées abîmées sautées).
- En jeu 1.46.0 (`CaravanTerrainGameTest`, dans le scénario `caravanes`, solo et serveur dédié, sur une bande à part à
  côté de la plateforme) :
  - Butte de un sur trois, 6 blocs de haut, prise au galop avec les vraies touches : galop inchangé sur le plat ; montée
    plus lente, cheval qui tire et souffle ; descente plafonnée, cocher qui freine, grincement joué ; jamais arrêtée.
  - Gué (fossé d'un bloc d'eau en travers de la piste) : traversé, plus lent, éclaboussures, sillage, sons d'eau, roues
    qui gouttent après ; ornières et empreintes posées sur le sable et la neige, dessinées.
  - Flèches : la flèche du cocher traverse sa caravane ; trois flèches au flanc plantées, synchronisées, vues par le
    client, qui suivent la caisse quand elle roule ; une ramassée ; les deux autres tombent au renvoi ; une boule de neige
    brisée ; une flèche au cheval tombée à ses pieds.
  - Coût serveur des pentes et gués par tick de caravane, à côté de celui du mouvement.
  - Captures : `caravanes_20_descente_frein` (et `_cote`, la caméra tournée sur le côté), `caravanes_21_gue` (et
    `_cote`), `caravanes_22_fleches`, `caravanes_23_ornieres`, `caravanes_24_montee` (et `_cote`).
- JUnit 1.47.0 : `CaravanDyesTest` (les 16 teintures, le mélange qui garde la trame, l'alpha, jamais au-delà du blanc),
  `HorseFineryTest` (un plumet, trois fleurs, des grelots ; ordre de retrait des cisailles ; forme enregistrée relue),
  `CaravanJournalTest` (distance pas à pas sans les téléports, biomes une fois chacun, gués, arrivées, bêtes, record,
  lignes en français, relu du JSON), `CaravanMilestonesTest` (conditions des progrès ; fichiers livrés : parent,
  critère, icône, titres français dans les deux langues), `CaravanDyeMaskTest` (motifs, groupes, règle du centre du
  texel ; chacune des dix caravanes trouve ses tissus sur son modèle et son modèle de loin ; la parure posée sur les os
  du cheval de secours, le plumet au-dessus de la tête).
- En jeu 1.47.0 (`CaravanFineryGameTest`, dans le scénario `caravanes`), par de vrais clics droits en survie : teinture
  rouge sur la caisse (rouge côté serveur et lu par le client, texture teinte faite et dessinée, teinture consommée),
  la même refusée, seau d'eau (lavée, seau gardé) ; plume, teinture bleue, trois fleurs (la quatrième refusée), cloche
  sur le cheval (parure lue par le client, pièces dessinées) ; grelots qui tintent en roulant, distance et biome du
  carnet ; cisailles (grelots rendus) ; nom, crochets `CaravanJournalEvents`, progrès accordés ; `/caravane carnet` ;
  les dix caravanes chacune de sa couleur. Captures : `caravanes_147_parure`, `caravanes_147_teintes`.
- Non testé automatiquement (1.47.0) : l'écoute réelle des grelots (seule leur lecture est vérifiée), la parure sur le
  cheval externe (mod sous licence fermée, absent de la CI ; même mécanisme que les armures), le rendu jugé à l'œil sur
  capture.
- JUnit 1.47.0 : `CaravanCargoRulesTest` (places derrière la caisse pour une à quatre vaches et pour des chevaux sur
  deux rangées, sur les dix descripteurs, sous la distance élastique ; vitesse qui suit l'allure ; plafond de palier :
  appui annulé, galop ramené au trot, recul intact ; places : joueurs d'abord, jamais la banquette pour une bête ; qui
  peut monter ; retour des laisses au propriétaire ; clic sur la porte arrière sur les dix descripteurs et places de
  descente ; enfants choisis et leur place hors de la caisse ; au moins dix phrases).
- En jeu 1.47.0 (`CaravanCargoGameTest`, dans le scénario `caravanes`, en survie, vrais clics, sur une bande à part) :
  chien tenu en laisse monté par Maj + clic droit (place intérieure, assis côté serveur et côté client, laisse rendue,
  `MOB_BOARDED`) ; vache refusée (trop grande) ; villageois monté ; descente à la porte arrière ; vache attachée par le
  clic droit (laisse gardée, `ANIMAL_TIED`), à sa place derrière à l'arrêt, reprise par un clic sur elle, rattachée ;
  conduite : troisième appui refusé (trot), vache derrière l'arrière à sa place (au trot, 0,17 bloc par tick : à 1,15 bloc
  de sa place au plus, jamais ramenée, CI des quatre variantes, solo et serveur dédié), HUD avec un cadenas ; renvoi, le
  propriétaire près : laisse rendue ; renvoi, le propriétaire loin : une laisse au sol ; laisses comptées à chaque étape ;
  villageois à bord déposé au renvoi et quand le propriétaire s'éloigne ; village (têtes tournées, enfants qui courent,
  aucun blessé, fleur du golem à 5 cœurs, plus personne ne court hors du village). Captures : `caravanes_147_chien_assis`,
  `caravanes_147_vache_attachee`, `caravanes_147_village`.
- JUnit 1.48.1 : `CaravanLanternLightTest` (trois points de lumière pour chacune des dix caravanes, air seul, ordre des
  cases essayées, registre des cases posées et nettoyage des cases orphelines, réglages bornés, Nether et End toujours
  sombres, fenêtres) ; `CaravanShadesTest` (fenêtres des dix caravanes et de leurs `_lod` rangées sans changer l'image,
  éteintes de jour, allumées la nuit).
- En jeu 1.48.1 (`CaravanLanternLightGameTest`, dans le scénario `caravanes`, solo et serveur dédié) : caravane royale
  arrêtée sans cocher, invoquée de jour éteinte tout de suite, fenêtres dessinées éteintes ; à minuit, allumée, avec puis
  sans les blocs de lumière ; trois blocs de niveau 13, sol des deux flancs à 10 ou plus côté serveur et côté client ;
  observateurs jamais déclenchés ; verre, toile d'araignée et neige gardés, lumière deux blocs plus haut ; planches
  posées par un joueur gardées ; lumières qui suivent la caravane sans rien laisser derrière ; corsaire invoqué la nuit
  allumé tout de suite, vu allumé par le client ; midi : éteinte, plus aucun bloc ; sous un toit à midi : allumée ;
  orage à midi : allumée ; renvoi la nuit : plus aucun bloc ni case notée ; bloc laissé « par un plantage » repris par
  le nettoyage. Captures : `caravanes_22_eteintes_jour`, `caravanes_22_lumiere_nuit_avant`,
  `caravanes_22_lumiere_nuit_apres`, `caravanes_22_lumiere_nuit_corsaire`.
- Non testé automatiquement (1.48.1) : un vrai plantage du serveur (le test pose une case notée lui-même) ; le Nether
  et l'End en jeu (JUnit seulement) ; `doDaylightCycle` à `false` en jeu (l'heure est fixée par `time set`, que la règle
  lit de la même façon) ; un mod de protection réel ; une grotte naturelle (le toit de pierre du test en tient lieu) ;
  les dix caravanes en jeu (deux en jeu, les dix en JUnit).
- Non testé automatiquement (1.47.0) : un vrai village (le test force « dans un village », `CaravanCargo.testVillage`) ;
  un autre joueur qui prend la place d'une bête ; plusieurs bêtes ou des chevaux attachés en jeu (JUnit seulement) ; la
  bête qui retrouve sa caravane après un déchargement de chunk.
- Non testé automatiquement (1.46.0) : la disparition d'une flèche plantée après la minute vanilla (le test ne tient pas
  une minute) ; tridents, carreaux et œufs (même chemin que flèches et boules de neige) ; l'écoute réelle du grincement
  (seule sa lecture est vérifiée) ; l'allure du cheval qui tire et du cocher qui freine, jugée sur capture.
- Non testé automatiquement (1.45.0) :
  - un vrai groupe `interieur` et un vrai `_lod` : aucun modèle du dépôt n'en a encore ; le code a été essayé avec une
    pièce `interior` de test et par JUnit ;
  - le passage au `_lod` vu à l'œil ;
  - un mod de shaders (Iris coupe déjà le tri par champ de `RenderCulling`).
- Non testé automatiquement (1.44.0) : un **autre** joueur poussé ou porté vu depuis un autre client (le gametest n'a
  qu'un client ; chaque client fait son joueur), les flèches (non traitées), le tangage jugé à l'œil seulement (capture).
- Non testé automatiquement : la bulle vue par un **autre** client (le gametest n'a qu'un client ; elle est dessinée
  par le renderer de l'entité, donc pour tout joueur proche), l'écoute réelle des sons (seule leur demande est
  vérifiée), les réactions sur le cheval externe (mod sous licence fermée, absent de la CI), ces effets sur serveur
  dédié (tous côté client, à partir de données synchronisées).
