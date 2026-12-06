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
  arrière / gauche / droite : AZERTY comme QWERTY). Le cheval mène, la caravane suit à l'attelage (articulation bornée à
  ±35°, train avant braqué). Accélération et freinage progressifs ; allures pas / trot / petit galop / galop selon la
  vitesse (0,26 bloc/tick au plus par défaut), recul lent. Monte les marches d'un bloc, les dalles et les pentes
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
      "externalHorse": true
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
lumière, `lit*` éclairés par les lanternes.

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

## Tests

- JUnit : `CaravanMotionTest` (cinématique, attelage, pentes, murs, eau, place libre), `CaravanSpecTest` (descripteurs),
  `BedrockGeoTest` / `CaravanModelTest` (chargeur Bedrock sur un petit cheval de test écrit pour le dépôt, os animés de la
  caisse, armures). `ExternalHorseLocalTest` lit le vrai fichier du mod de chevaux en local seulement
  (`-Dmedievalships.test.swem=<dossier assets/autonomous_colored_horses>`), sauté sinon.
- En jeu : `CaravanGameTest` (scénario `caravanes` de `ShipClientGameTest`).
