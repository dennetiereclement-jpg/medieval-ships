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
      "gaitParticles": true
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

Les sons suivent aussi la distance de rendu (moteur de sons des véhicules, profil `sound_profile` du descripteur).

## Fichiers attendus (modèles, armures, cheval de secours)

Tout est lu à l'exécution ; un fichier absent ou illisible donne un **substitut visible** et **une ligne de journal**,
jamais de plantage. `F3 + T` recharge les modèles.

| Quoi | Chemin |
|---|---|
| Caisse (Blockbench) | `assets/medievalships/models/entity/caravane_<id>.bbmodel` |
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
`banniere_*`, `tissu_*`, `rideau_*` (ondulation), `bagage_*` (tressautement), `engrenage_x_*`/`_y_`/`_z_` (rotation sur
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
quelles. Vérifié par les quatre vecteurs de test du contrat (§1.9, armure royale : `chanfrein_front`, `crinet_g1`,
`collier_oblique_g`, `caparacon_g`) sur les deux chevaux. Un groupe au nom inconnu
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

### Modèles 1.43 : portes et intérieurs (caravanes 6–10)

Générés par `tools/caravanes_b/` (`caravane_base_b.py` pour la structure commune, `generate_caravane_<id>.py` pour le
thème) : on régénère, on ne retouche jamais les `.bbmodel`, descripteurs ni textures à la main.

**Porte arrière animée** (`rear_door`). Groupe `porte`, enfant de `caisse`, fermé au repos. Le pivot est sur l'axe des
gonds, du côté gauche (+X, x = 0,32 bloc, `opts["door_hinge"] = -1` pour la droite). L'axe est 4,4 cm en arrière de la
face extérieure du vantail (pentures coudées), si bien que la porte s'ouvre vers l'extérieur sans toucher les
chambranles. Le groupe contient le vantail, les pentures et leurs nœuds, la poignée, la platine, la serrure, le loquet
intérieur et le décor du thème. Les gonds, battées, chambranles et marches restent dans `caisse`. Le descripteur
déclare la même ouverture pour les cinq caravanes :

```json
"doors": [{"bone": "porte", "axis": "y", "angle": -100.0}]
```

Le vantail ouvert se rabat un peu au-delà de l'équerre contre la paroi arrière. `planches_b.py interieur` vérifie le
débattement de 0 à −100° par pas de 5° : le vantail ne traverse ni la caisse, ni les lanternes, ni les marches, ni les
pièces rapportées. Le brasero suspendu des chasseurs de dragons a été déplacé à droite de la porte (x = −0,64) pour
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
- rideaux intérieurs des fenêtres arrière sur tringle ;
- deux bahuts dans les angles avant.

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
| `cupboard_front`, `cupboard_h` | `porte_ar`, `2,38` | Façade et hauteur des bahuts. |
| `bench_front`, `bench_wood`, `bench_trim`, `cushion_mat` | `banc`, `beam_v`, `trim_s`, `cushion` | Banquettes. |
| `drape_in` | `cut_drape` | Rideaux intérieurs des fenêtres arrière. |

**Mobilier par caravane**. Les éléments sont ceux du `.bbmodel` (1.42 → 1.43).

| Caravane | Mobilier du modèle | Pièces rapportées (repli) | Éléments |
|---|---|---|---|
| industrielle | établi à étau, engrenages, panneau à outils ; réservoir de cuivre, tuyauterie, vannes, manomètres ; caisses empilées | `copper_lantern` (`lantern`) | 904 → 1014 |
| ruines | sarcophage à gisant, niche à urnes et crânes, jarres, amphore, masque de pierre, console, toiles d'araignée | `soul_lantern` (`lantern`), `skeleton_skull`, `cyan_candle` (`candle`), `cobweb`, `furnish:cyan_amphora` (`decorated_pot`) | 805 → 919 |
| corsaire | table à cartes (carte, boussole, longue-vue), carte murale, tonneaux de rhum à robinet, étagère à bouteilles, coffre au trésor ouvert, filet à flotteurs | `candle`, `barrel`, `skeleton_skull` | 797 → 919 |
| archimage | bibliothèque à corniche, pupitre et grimoire, candélabre, fioles lumineuses, cercle de runes, globe ; plafond étoilé | `purple_candle` (`candle`), `amethyst_cluster`, `furnish:book_pile` (`bookshelf`) | 890 → 1007 |
| chasseur de dragons | arbalète murale, coffre à carreaux, crâne de dragon sur écu, caisse d'écailles ; peau d'écailles tendue, tonneau de lances, collier de crocs | `dragon_head`, `bone_block`, `skeleton_skull`, `red_candle` (`candle`) | 898 → 1038 |

La lanterne du plafond reprend la lanterne du thème : `copper_lantern` pour l'industrielle, `soul_lantern` pour les
ruines, `lantern` pour le corsaire et les chasseurs de dragons, lanterne violette du modèle pour l'archimage. Pour les
chasseurs de dragons, c'est l'os `lanterne_7`, car le brasero occupe `lanterne_6`. Chaque caravane reste complète
sans aucun mod : chaque id de mod a un repli vanilla.

Ces ids sont des ids vanilla de 1.21.11, mais ne sont pas dans la liste vérifiée par le gametest :
`skeleton_skull`, `dragon_head`, `bone_block`, `cobweb`, `cyan_candle`, `purple_candle`, `red_candle`. Les ids
Furnish ont été relevés dans le jar du mod ; seul le nom est référencé et aucun fichier du mod n'est dans le dépôt.

Convention des crânes et têtes rapportés : `rot` y = 90 tourne la face vers −X (objet du flanc gauche tourné vers
l'allée), −90 vers +X, 180 vers +Z.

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
- Non testé automatiquement : la bulle vue par un **autre** client (le gametest n'a qu'un client ; elle est dessinée
  par le renderer de l'entité, donc pour tout joueur proche), l'écoute réelle des sons (seule leur demande est
  vérifiée), les réactions sur le cheval externe (mod sous licence fermée, absent de la CI), ces effets sur serveur
  dédié (tous côté client, à partir de données synchronisées).
