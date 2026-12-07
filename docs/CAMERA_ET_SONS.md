# Caméra de pilotage et sons des véhicules (1.42.0)

Deux briques **communes à tous les véhicules pilotables** (les 22 navires aujourd'hui, les caravanes ensuite), entièrement
**côté client**, sans aucun paquet réseau :

* la **caméra de pilotage** (`client/vehicle/VehicleCamera`, calculs dans `core/PilotCameraRig` et `core/VehicleFraming`) ;
* le **moteur sonore** (`client/vehicle/VehicleSounds`, calculs dans `core/VehicleSoundProfile` et `core/VehicleSoundMixer`).

Elles ne connaissent ni les navires ni les caravanes : elles lisent l'interface `fr.medievalships.vehicle.PilotedVehicle`
(voir « API » plus bas). `ShipEntity` l'implémente, donc les 20 navires et les 2 navires fantômes en profitent tous. Les
sons eux-mêmes (fichiers, profils) sont décrits dans [SONS_VEHICULES.md](SONS_VEHICULES.md).

## Caméra de pilotage

### Quand elle s'active

* En prenant **la barre** (siège du pilote, `isDriver`), si `pilotCamera.enabled` est vrai. Un **passager** garde les vues
  habituelles de Minecraft, sa molette change l'objet en main comme d'habitude.
* La perspective du joueur est **mémorisée** (1re personne, 3e de dos ou de face), la caméra passe en 3e personne de dos
  et glisse en **0,8 s** (`enterSeconds`) depuis les yeux du joueur jusqu'à sa place derrière le véhicule.
* En quittant la barre, elle revient en **0,6 s** (`exitSeconds`) vers les yeux (ou vers la vue de 3e personne d'origine),
  puis la perspective mémorisée est **rendue telle quelle**.

### Placement

* **Derrière et au-dessus** du véhicule, regard vers son centre visuel (`cameraFocus`, un peu au-dessus du pont) : la
  hauteur vaut la moitié de la distance horizontale (élévation de 26,6°).
* La **distance** est calculée à partir des **dimensions** du véhicule (`vehicleDimensions`) : c'est la plus courte qui fait
  tenir toute sa boîte (coque, mâts, voiles) dans 88 % de l'écran au champ de vision et au format réels du joueur, plus
  1,5 bloc. Calibrée sur la table de référence (voir plus bas) ; un champ de vision plus large rapproche la caméra.
* Elle **suit** le cap avec un léger retard (ressort amorti critique : jamais de dépassement, même rendu à 30 ou à
  240 images/s), la houle du navire est filtrée (le centre suivi ne tangue pas).

### Souris et molette (à la barre seulement)

| Geste | Effet |
|---|---|
| **Clic gauche maintenu + souris** | la caméra **tourne autour** du véhicule (tout autour, de −8° à 85° en hauteur) ; ni le joueur ni le véhicule ne tournent ; les touches de déplacement pilotent toujours |
| **Clic gauche court** (< 0,35 s, souris quasi immobile) | rendu au jeu : frapper, casser, viser comme d'habitude |
| **Relâcher le clic** | la caméra reste où elle est pendant **1,5 s** (`returnDelaySeconds`), puis revient **progressivement** derrière le véhicule |
| **Molette** | **zoom** (×1,12 par cran) entre `zoomMin` et `zoomMax` fois la distance de cadrage (jamais plus près que 2,5 blocs) ; l'objet en main ne change pas |
| Souris sans clic | inchangé : le joueur regarde où il veut (la caméra ne suit pas son regard) |

Le clic gauche d'origine (attaque, `PilotHudOverlay`, `DeckClient`, armes de siège…) n'est donc jamais perdu : le clic
court lui est rendu par le même chemin que la souris (`KeyBinding.onKeyPressed`). Le clic droit n'est pas touché.

### Collisions

* **Blocs seulement** : quatre rayons autour du rayon central, du centre visuel vers la caméra (forme visuelle des blocs,
  les liquides ne comptent pas). Le véhicule lui-même et les entités ne bloquent jamais la caméra.
* Devant un mur la caméra se rapproche vite (sans jamais traverser), puis repart **en douceur** quand la vue se dégage.
  `collisions: false` désactive le test.

### F5

Le mode de pilotage n'existe qu'en **3e personne de dos**. À la barre, F5 fait le tour habituel :

1. caméra de pilotage (3e personne de dos) ;
2. F5 : 3e personne **de face** de Minecraft (la caméra de pilotage s'efface, rien n'est perdu) ;
3. F5 : **1re personne** de Minecraft (viser, utiliser le pont) ;
4. F5 : retour à la caméra de pilotage, recalée derrière le véhicule.

Pendant les étapes 2 et 3 la souris, la molette et les clics retrouvent leur comportement normal. Quelle que soit la vue
choisie à la barre, quitter la barre rend la perspective **d'avant** la prise de barre.

### Sorties immédiates (sans transition)

| Situation | Effet |
|---|---|
| Déconnexion | caméra coupée, perspective d'origine rendue (au prochain monde, rien ne reste) |
| Téléportation (barre quittée loin du véhicule) | coupure nette, pas de glissade à travers le monde |
| Changement de dimension / de monde | idem |
| Mort du joueur | idem |
| Caméra sur une autre entité (spectateur) | idem |
| Véhicule disparu (détruit, déchargé, `/kill`) | idem, ses sons s'arrêtent aussi |
| Passage direct à un autre véhicule | la caméra repart sur le nouveau |
| `enabled` passé à faux | coupure nette |

### Réglages

Section `server` de `config/medievalships.json` du **client** (lue au lancement du jeu ; en solo `/ship reload`
l'applique aussitôt). Toute valeur hors bornes est ramenée dans les bornes, une valeur illisible reprend sa valeur par
défaut.

```json
"pilotCamera": {"enabled": true, "distanceScale": 1.0, "heightScale": 1.0, "returnDelaySeconds": 1.5,
                "orbitSensitivity": 1.0, "zoomMin": 0.45, "zoomMax": 2.2, "collisions": true, "turnLag": 1.0,
                "enterSeconds": 0.8, "exitSeconds": 0.6}
```

| Clé | Défaut | Bornes | Effet |
|---|---|---|---|
| `enabled` | `true` | | caméra de pilotage active |
| `distanceScale` | 1,0 | 0,3 – 3 | multiplie la distance de cadrage |
| `heightScale` | 1,0 | 0 – 3 | multiplie la hauteur (0 : à hauteur du centre visuel) |
| `returnDelaySeconds` | 1,5 | 0 – 10 | attente avant le retour derrière le véhicule |
| `orbitSensitivity` | 1,0 | 0,1 – 5 | vitesse de rotation à la souris (0,15° par point × réglage) |
| `zoomMin` | 0,45 | 0,2 – 1 | zoom avant maximal (fraction de la distance de cadrage) |
| `zoomMax` | 2,2 | 1 – 4 | zoom arrière maximal |
| `collisions` | `true` | | la caméra évite les blocs |
| `turnLag` | 1,0 | 0 – 3 | retard de la caméra dans les virages (0 : collée au cap) |
| `enterSeconds` | 0,8 | 0 – 3 | durée de la transition d'entrée |
| `exitSeconds` | 0,6 | 0 – 3 | durée de la transition de sortie (0 : coupure nette) |

1.44.0 (voir `docs/CARAVANES.md`, « Caméra à la souris ») :

| Clé | Défaut | Effet |
|---|---|---|
| `mouseOrbitCaravans` | `true` | en conduisant une caravane, la souris seule (sans clic) tourne la caméra ; retour derrière après `caravanes.cameraRecenterSeconds` en roulant |
| `mouseOrbitShips` | `false` | la même chose à la barre d'un navire ; `false` : clic gauche maintenu, comme ci-dessus |

### Table de cadrage

Champ de vision 70°, écran 16:9, réglages par défaut. Dimensions L × l × h en blocs (boîte du modèle Blockbench, mâts et
voiles compris) ; D = distance horizontale, H = hauteur au-dessus du centre visuel, R = distance réelle caméra – centre ;
zoom = bornes de la molette.

| Véhicule | L | l | h | D | H | R | Zoom |
|---|---|---|---|---|---|---|---|
| rowboat | 5,5 | 6,9 | 1,5 | 6,7 | 3,4 | 7,5 | 3,4 – 16,5 |
| trade_sloop | 21,3 | 4,9 | 14,3 | 21,9 | 11,0 | 24,5 | 11,0 – 53,9 |
| ghost_sloop | = trade_sloop | | | | | | |
| steam_paddleboat | 24,1 | 12,3 | 11,1 | 22,8 | 11,4 | 25,5 | 11,5 – 56,0 |
| galley | 25,5 | 12,8 | 15,0 | 25,2 | 12,6 | 28,2 | 12,7 – 62,0 |
| hot_air_balloon | 13,5 | 13,5 | 21,1 | 23,8 | 11,9 | 26,7 | 12,0 – 58,6 |
| steampunk_airship | 26,4 | 11,1 | 18,8 | 27,3 | 13,6 | 30,5 | 13,7 – 67,0 |
| medieval_galley | 29,4 | 12,8 | 14,6 | 27,9 | 13,9 | 31,2 | 14,0 – 68,6 |
| ghost_viking | = medieval_galley | | | | | | |
| elven_sailboat | 31,5 | 6,1 | 19,7 | 31,3 | 15,6 | 35,0 | 15,7 – 76,9 |
| rustic_skiff | 38,9 | 11,6 | 25,5 | 38,7 | 19,3 | 43,2 | 19,5 – 95,1 |
| galleon | 44,8 | 10,4 | 27,0 | 43,5 | 21,7 | 48,6 | 21,9 – 106,9 |
| gear_steamship | 49,2 | 12,4 | 19,2 | 43,9 | 22,0 | 49,1 | 22,1 – 108,0 |
| dragon_junk | 45,6 | 13,6 | 30,2 | 45,2 | 22,6 | 50,6 | 22,8 – 111,2 |
| blue_frigate | 47,2 | 15,3 | 31,4 | 46,8 | 23,4 | 52,3 | 23,5 – 115,1 |
| fortress_ship | 49,4 | 14,6 | 28,5 | 47,4 | 23,7 | 53,0 | 23,8 – 116,6 |
| royal_lion_ship | 53,0 | 24,1 | 31,8 | 51,1 | 25,6 | 57,2 | 25,7 – 125,8 |
| old_corsair | 56,6 | 14,6 | 34,1 | 54,6 | 27,3 | 61,0 | 27,5 – 134,3 |
| crystal_airship | 57,3 | 22,5 | 40,9 | 57,6 | 28,8 | 64,4 | 29,0 – 141,6 |
| sky_leviathan | 67,1 | 25,1 | 49,1 | 67,6 | 33,8 | 75,6 | 34,0 – 166,2 |
| warship | 71,0 | 15,7 | 42,2 | 67,9 | 34,0 | 75,9 | 34,2 – 167,1 |
| nautilus | 96,2 | 16,7 | 15,5 | 76,6 | 38,3 | 85,6 | 38,5 – 188,4 |
| **caravane** (cheval compris) | 9 | 2,6 | 3,4 | 9,1 | 4,5 | 10,2 | 4,6 – 22,3 |

Calibrage : la formule redonne la table de référence à moins de 15 % près (test `VehicleFramingTest`) :

| Boîte (L × l × h) | 5 × 2 × 1,5 | 8 × 3 × 3 | 12 × 4 × 8 | 18 × 6 × 12 | 22 × 7 × 16 | 28 × 8 × 20 | 35 × 10 × 26 | 45 × 12 × 32 |
|---|---|---|---|---|---|---|---|---|
| D | 5,5 | 8,2 | 12,9 | 18,7 | 23,0 | 28,8 | 36,0 | 45,4 |
| H | 2,8 | 4,1 | 6,5 | 9,3 | 11,5 | 14,4 | 18,0 | 22,7 |

Les dimensions des navires viennent de leur modèle (`ShipModels.bounds`, recalculées au rechargement des ressources) ;
sans modèle chargé, de leur géométrie (`ShipGeometry`). Une ressource modifiée change donc le cadrage sans toucher au code.

## Moteur sonore

### Principe

* **Un contrôleur par véhicule** proche (créé quand il entre dans la portée, fermé quand il en sort, quand il disparaît ou
  au changement de monde : ses sons s'arrêtent **aussitôt**).
* **Une seule instance par couche en boucle** : volume et hauteur suivis à chaque tick, jamais deux fois la même boucle ;
  si le jeu coupe une instance (trop de sons, rechargement), une nouvelle la remplace 3 ticks plus tard. Une boucle dont
  la condition `when` tombe s'éteint par fondu (`fade_ticks`), et se relance quand elle redevient vraie.
* Couches **ponctuelles** (`random`) : une progression avance chaque tick de `rate` ; un son part quand elle atteint une
  cible tirée dans `interval` (en ticks). Un véhicule rapide craque donc plus souvent.
* **Choc** : quand `lastImpact()` signale une collision plus forte que `impact.min`, le son de choc joue une fois, d'autant
  plus fort que le choc est violent. Pour les navires, le choc est déduit côté client du **renversement brusque** de la
  vitesse synchronisée (aucun paquet).
* Tous les sons sont dans la catégorie **Créatures amicales** (`NEUTRAL`) de Minecraft, comme les rames des barques
  vanilla, et multipliés par `vehicleSounds.volume`.
* **Profil absent = silence**, sans erreur. Un événement inconnu de Minecraft est signalé **une fois** dans le journal puis
  ignoré (réessayé de temps en temps, au cas où un pack de ressources l'ajoute).

### Portée

Portée effective = la plus petite de `cull_distance` (profil) et `maxDistance` (réglage), mesurée **au bord** du véhicule
(distance au centre moins la moitié de sa taille), avec 4 blocs d'hystérésis pour ne pas couper et relancer à la limite.
Le conducteur est toujours dans la portée de son véhicule.

### L'écoute du pilote

À la barre, la caméra peut être à 80 blocs de la coque : Minecraft placerait alors l'auditeur à la caméra et le pilote
entendrait son navire au loin. Avec `driverHearsFromSeat` (par défaut), chaque son du véhicule conduit est **décalé de
l'écart caméra – yeux** : le pilote l'entend exactement comme depuis **son siège** (même volume, même côté), quelle que
soit la distance ou l'orbite de la caméra. Les autres véhicules restent entendus normalement depuis la caméra.

### Entrées des courbes

| Entrée | Valeur |
|---|---|
| `speed` | \|vitesse\| / vitesse maximale, 0 à 1 |
| `turn` | \|vitesse de rotation\| / 4° par tick, 0 à 1 |
| `accel` | variation lissée de la vitesse, **−1 à 1** (négatif = ralentit) ; « accélère » au-dessus de 0,15, « ralentit » sous −0,15, croisière entre les deux |
| `rough` | mer ou sol agité, 0 à 1 (navires : pluie et orage au-dessus du véhicule) |

### Format des profils

`assets/<espace>/vehicles/sounds/<id>.json` (espace `medievalships` si `soundProfile()` n'en donne pas). Les profils
réels et leur affectation sont décrits dans [SONS_VEHICULES.md](SONS_VEHICULES.md). Ce que le lecteur accepte :

```json
{
  "include": ["navire_moyen"],
  "cull_distance": 56,
  "layers": [
    {"id": "clapotis", "kind": "loop", "sound": "medievalships:vehicle.water.lap_loop", "anchor": "waterline",
     "volume": {"base": 0.5, "speed": [[0, 0.6], [1, 1.2]], "rough": [[0, 1], [1, 1.6]]},
     "pitch": {"base": 1.0, "speed": [[0, 0.9], [1, 1.1]]}, "fade_ticks": 20},
    {"id": "craquement", "kind": "random", "sound": "medievalships:vehicle.wood.creak_small", "anchor": "hull",
     "interval": [60, 220], "spread": [3, 1, 8], "rate": {"base": 0.6, "turn": [[0, 1], [1, 3]]},
     "volume": {"base": 0.3, "jitter": 0.15}, "pitch": {"base": 1.0, "jitter": 0.1},
     "when": {"min_speed": 0.05, "moving": true}},
    {"id": "sabots", "kind": "random", "sound": "@surface_step", "anchor": "hooves", "interval": [6, 10]}
  ],
  "impact": {"sound": "medievalships:vehicle.impact.wood_medium", "anchor": "bow", "min": 0.1}
}
```

| Champ | Lecture |
|---|---|
| `include` | liste de profils dont les **couches** sont ajoutées d'abord (récursif, 8 niveaux au plus, cycles coupés avec un avertissement) ; une couche du même `id` plus loin **remplace** la précédente |
| `cull_distance` | portée en blocs (48 par défaut) ; **propre à chaque profil**, jamais héritée d'un `include` |
| `impact` | son de choc (`sound`, `anchor` = `bow` par défaut, `min` = 0,1, `volume`, `pitch`) ; **propre à chaque profil** |
| `id` | identifiant de couche (`couche_<n>` si absent) |
| `kind` | `loop` ou `random` (par défaut : `random` si `interval` est donné, sinon `loop`) |
| `sound` | événement (`espace:nom`, joué par `SoundEvent.of`, aucune déclaration Java) ou jeton `@surface_step` (sabots : bruit de pas du bloc sous l'ancre) / `@surface_step_heavy` (roues : même son, plus grave et plus fort) ; un jeton n'est permis que sur une couche `random` |
| `anchor` | ancre nommée du véhicule (`hull` par défaut) ; ancre inconnue du véhicule → `hull`, puis l'origine |
| `volume`, `pitch`, `rate` | `base` × produit des courbes `speed`, `turn`, `accel`, `rough` (points `[x, y]` interpolés, bornés aux extrémités ; un nombre seul = constante) ; `jitter` = variation aléatoire ± à chaque son |
| `interval` | `[min, max]` en ticks entre deux sons (60 – 200 par défaut) |
| `spread` | décalage aléatoire ± x, y, z (repère du véhicule, 64 au plus) autour de l'ancre |
| `fade_ticks` | fondu des boucles (10 par défaut, 400 au plus) |
| `when` | `min_speed` / `max_speed`, `min_turn` / `max_turn`, `min_rough` / `max_rough`, `moving` (`true` = en mouvement), `accelerating` (`true` = accélère, **`false` = ralentit**, absent = indifférent) |

Un champ illisible est ignoré avec un avertissement dans le journal (`[sons des véhicules] …`) ; une couche sans son est
écartée ; jamais d'exception.

### Réglages

```json
"vehicleSounds": {"enabled": true, "volume": 1.0, "maxDistance": 96.0, "driverHearsFromSeat": true}
```

| Clé | Défaut | Bornes | Effet |
|---|---|---|---|
| `enabled` | `true` | | sons des véhicules actifs (faux : tout se tait aussitôt) |
| `volume` | 1,0 | 0 – 2 | volume général des véhicules (en plus du curseur « Créatures amicales ») |
| `maxDistance` | 96 | 8 – 256 | portée maximale, quel que soit le profil |
| `driverHearsFromSeat` | `true` | | le pilote entend son véhicule depuis son siège (voir plus haut) |

## API (pour les autres véhicules)

Un véhicule n'a qu'à implémenter `fr.medievalships.vehicle.PilotedVehicle` sur son entité : caméra et sons le prennent en
charge **automatiquement** (rien à enregistrer, rien à appeler).

```java
VehicleDimensions vehicleDimensions();            // L x l x h du véhicule entier (constant par type)
Vec3d cameraFocus(float tickDelta);               // centre visuel suivi par la caméra (monde, interpolé)
float headingYaw(float tickDelta);                // cap (degrés) ; la caméra revient derrière
boolean isDriver(Entity entity);                  // le conducteur (pas les passagers)
double forwardSpeed();                            // blocs/tick, signé
double topSpeed();                                // blocs/tick
float turnRate();                                 // degrés/tick, + = à gauche
@Nullable String soundProfile();                  // id du profil, null = silencieux
@Nullable Vec3d soundAnchor(String name);         // ancre en repère local, null = inconnue
Vec3d localToWorld(Vec3d local, float tickDelta); // repère local -> monde
default float roughness();                        // 0..1
default float[] lastImpact();                     // {force 0..1, heure du monde}, {0, -1} sans choc
default boolean onLand();
```

Côté client, utiles aux autres équipes :

* `VehicleCamera.drivenBy(Entity joueur)` : le `PilotedVehicle` que ce joueur conduit, ou `null` ;
* `VehicleCamera.phase()` / `VehicleCamera.snapshot()` : état de la caméra (`OFF`, `ENTER`, `ACTIVE`, `EXIT`) ;
* `VehicleCamera.inputActive(client)` : la caméra capte en ce moment le clic gauche et la molette ;
* `VehicleSounds.snapshot(idEntité)` : contrôleurs, boucles vivantes, sons joués (tests) ;
* `VehicleFraming.compute(l, w, h)` : distance, hauteur et bornes de zoom pour une boîte (sans Minecraft) ;
* `ShipVehicleInfo.info(type)`, `framing(type)`, `anchor(type, nom)`, `soundProfile(type)` : les valeurs des navires.

## Cas limites

* **Fenêtre sans focus, écran ouvert** (inventaire, chat, carte) : la caméra ne capte ni clic ni molette ; elle reste en
  place.
* **Clic maintenu au moment où l'on quitte la barre** : l'orbite s'arrête, rien n'est rejoué.
* **Véhicule très grand dans un passage étroit** : la caméra se rapproche jusqu'à 0,6 bloc du centre visuel au pire ;
  dès que la vue se dégage elle repart en douceur.
* **Changement brusque du centre suivi** (téléportation du véhicule) : la caméra se recale d'un coup au lieu de traverser
  le monde.
* **Profil cassé ou absent, événement inconnu** : silence partiel ou total, avertissements dans le journal, jamais de
  plantage.
* **Pas de carte son** (serveurs de test) : les boucles sont comptées comme vivantes tant que le jeu ne les a pas
  refusées ; aucune relance en boucle.
* **Multijoueur** : chaque client a sa caméra et ses sons, rien ne transite par le réseau ; un serveur dédié n'exécute
  aucun de ces codes.

## Tests

* JUnit (`./gradlew test`) : `VehicleFramingTest` (table de référence, croissance, champ de vision, zoom),
  `PilotCameraRigTest` (ressort sans dépassement et indépendant des images/s, orbite, délai et retour progressif, bornes,
  molette, collisions, transitions), `ShipVehicleInfoTest` (dimensions des 22 navires depuis leurs modèles, ancres dans
  le modèle, affectation des profils, réglages), `VehicleSoundProfileTest` (courbes, inclusions, cycles, profils cassés,
  conditions), `VehicleSoundMixerTest` (une instance par boucle, remplacement, fondus, chocs, volume),
  `VehicleSoundEngineProfilesTest` (les 16 profils réels lus sans avertissement, sons et ancres connus, 8 minutes de
  pilotage simulées sans boucle doublée).
* En jeu (`-PgametestOnly=vehicules`, aussi dans le parcours complet) : barque, galère et navire de guerre — caméra
  derrière et au-dessus à la distance de la table, orbite au clic gauche maintenu sans tourner le joueur ni le navire
  (qui avance toujours), retour progressif après le délai, clic court rendu au jeu, molette bornée sans changer d'objet,
  F5, sortie et perspective rendue, passager en vue normale, véhicule supprimé sous le pilote, un contrôleur sonore et
  une instance par boucle, sons coupés hors de portée et relancés au retour.
* **Non vérifiable ici** : l'écoute réelle (aucune sortie audio sur les machines de test : seuls le nombre d'instances,
  les volumes et les positions sont contrôlés), le confort de la caméra à la souris sur une vraie session.
