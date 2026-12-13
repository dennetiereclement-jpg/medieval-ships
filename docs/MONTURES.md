# Montures (1.50.0)

Vingt montures steampunk personnelles : dix animaux mécaniques ou à vapeur, que l'on chevauche, et dix véhicules
terrestres, attelés ou autonomes (vapeur, moteur, vent). Chacune est décrite par une **fiche** JSON et un **modèle**
Blockbench ; le socle décrit ici les rend jouables, quelles qu'elles soient, pourvu qu'elles respectent le contrat
ci-dessous. Aucune n'apparaît naturellement, aucune ne vole.

| Animaux | Véhicules |
|---|---|
| `cheval_mecanique` Cheval mécanique impérial | `charrette_voyage` Petite charrette de voyage |
| `sanglier_mecanique` Sanglier mécanique | `chariot_bache` Chariot bâché |
| `loup_vapeur` Loup à vapeur | `diligence_imperiale` Diligence impériale |
| `ours_mecanique` Ours mécanique | `chariot_grue` Chariot de manutention |
| `raptor_mecanique` Raptor mécanique | `fourgon_blinde` Transport blindé impérial |
| `smilodon_vapeur` Tigre à dents de sabre à vapeur | `locomobile` Locomobile à vapeur |
| `coureur_vapeur` Grand coureur à vapeur | `moto_vapeur` Moto à vapeur |
| `triceratops_mecanique` Tricératops mécanique | `chariot_marchand` Chariot marchand |
| `chameau_vapeur` Chameau à vapeur | `traineau_mecanique` Traîneau mécanique |
| `tortue_mecanique` Tortue mécanique | `chariot_voile` Chariot à voile |

## Utilisation (1.50.0)

- **Acquérir** une monture : le premier usage de son objet d'invocation (`medievalships:monture_<id>`, onglet de créatif
  « Montures »), `/monture donner <joueur> <id>`, ou l'API (`MontureApi.give`). Les acquisitions sont gardées par joueur,
  côté serveur (`data/medievalships_montures.dat` du monde).
- **Invoquer** : clic droit avec l'objet, `/monture invoquer <id>`, ou le bouton « Invoquer » du journal. La monture
  apparaît devant le joueur, sur un sol ferme et dégagé (jamais dans un mur ni dans l'eau profonde). L'objet n'est pas
  dépensé ; un second clic droit (ou accroupi) la renvoie.
- **Monter** : clic droit sur sa monture. Le propriétaire s'assoit à la place du conducteur (`seat_0`) ; un autre joueur
  autorisé (ou un villageois, comme dans les caravanes) prend une place passager libre ; les passagers ne conduisent pas.
- **Conduire** : exactement comme une caravane. Avancer / Reculer donnent l'allure (par paliers ou touche tenue, selon le
  réglage des caravanes), Gauche / Droite tournent, Sauter fait un petit saut aux animaux agiles (pas aux lourds ni aux
  véhicules), Maj fait descendre, debout et libre à côté. La caméra de pilotage des caravanes se place derrière et au-dessus,
  tourne à 360° au clic gauche maintenu, zoome à la molette, avec ses transitions ; la caméra normale revient en
  descendant.
- **Renvoyer** : `/monture renvoyer`, le journal, l'objet. Les passagers descendent à côté ; la monture, ses animaux et
  ses effets disparaissent.
- **Une seule monture active par joueur, caravanes comprises** : invoquer une monture renvoie la caravane du joueur, et
  invoquer une caravane renvoie sa monture.
- **Elle disparaît** au renvoi, à la déconnexion de son propriétaire, à sa mort, à son changement de dimension, à l'arrêt du
  serveur. Elle n'est jamais sauvegardée avec le monde ; une monture retrouvée sans être la monture active de son
  propriétaire (un double, un chunk rechargé) disparaît d'elle-même au premier tick.

### Le journal des montures

`/monture` (ou la touche « Journal des montures », **non attribuée par défaut**, à régler dans *Options → Commandes*) ouvre
notre journal : les montures acquises, avec leur icône, leur nom, leur description, leur vitesse et leurs places, un bouton
« Invoquer » (ou « Renvoyer » pour celle qui est sortie), plusieurs pages s'il y en a beaucoup. Une monture acquise dont la
fiche n'est pas (encore) sur le serveur est marquée « Pas encore disponible sur ce serveur ». Sans l'icône livrée, le
journal montre une selle.

## Commandes (1.50.0)

| Commande | Qui | Effet |
|---|---|---|
| `/monture` | tous | Ouvre le journal des montures. |
| `/monture invoquer <id>` | tous | Invoque une monture acquise devant soi. |
| `/monture renvoyer [joueur]` | tous (le joueur : admin) | Renvoie sa monture (celle d'un autre joueur). |
| `/monture liste` | tous | Ses montures et la monture active ; pour un admin, aussi les fiches lues et les montures sorties. |
| `/monture donner <joueur> <id>` | admin | Ajoute une monture au journal d'un joueur et lui remet son objet d'invocation. |
| `/monture retirer <joueur> <id>` | admin | La retire (et la renvoie si elle était sortie). |
| `/monture essai <id>` | admin | Invoque n'importe quelle monture sans la posséder (essais, captures). |

Les permissions d'administrateur sont celles de `/caravane` (`ShipPermissions.isAdmin`).

## Architecture (1.50.0)

**Une seule entité, `medievalships:monture` (`MontureEntity`), pilotée par la fiche.** Elle couvre les trois sortes : un
animal (on le chevauche), un véhicule attelé (le véhicule et ses animaux) et un véhicule autonome. C'est le choix des
caravanes (`CaravanEntity` porte son cheval) et pour les mêmes raisons :

- un attelé et ses animaux forment **une seule entité** : les animaux sont dessinés et animés aux `positions` de la fiche,
  avec leur propre modèle et leur propre allure ; ils comptent dans les collisions, ne se détachent jamais et disparaissent
  avec le véhicule, sans entités annexes à synchroniser ni à nettoyer ;
- une nouvelle monture n'est **qu'une fiche et un modèle** : aucun code par monture, aucun enregistrement d'entité de plus ;
- le réseau reste léger : la fiche est désignée par son id, et l'entité synchronise neuf valeurs (fiche, propriétaire,
  places occupées, cap, vitesse, vitesse de pointe, régime du moteur, choc) ; tout le reste (pas des pattes, roues, vapeur,
  bôme) se déduit sur chaque client de la vitesse et de la distance parcourue, identique pour tous les joueurs.

**Le code commun des caravanes est réutilisé tel quel**, sans changer leur comportement : l'interface `PilotedVehicle` (la
caméra de pilotage, `onLand()` vrai : le comportement des caravanes), `CaravanSeating` (qui s'assoit où), `CaravanGears`
(les paliers d'allure), `CaravanTerrain` et `CaravanMotion` (sol, blocs, pas), le verrou des touches `CaravanInputLatch`,
le moteur de sons des véhicules (`VehicleSounds` et ses profils), le rendu `BbModel` / `MeshEmitter` des caravanes, et les
événements de `CaravanApi`. Les seules retouches au code partagé : `PilotedVehicle.cameraKind()` (par défaut le type
d'entité, donc rien ne change pour les caravanes et les navires) que `VehicleCamera` prend comme clé de son cadrage, pour
que chaque fiche ait le sien ; la section `montures` des réglages du serveur.

Le cœur, sans Minecraft (testé par JUnit), est dans `core/monture` :

| Classe | Rôle |
|---|---|
| `MontureFiche` | Le schéma de la fiche (§ contrat), ses bornes, ses valeurs par défaut, ses remarques. |
| `MontureModelInfo` | Ce que dit un modèle : places (`seat_*`), attelage (`hitch_*`), fumée (`smoke_*`), roues et leur rayon, encombrement. |
| `MontureFallbackModel` | Le modèle de secours lisible d'une fiche dont le modèle manque (une silhouette en blocs vanilla, tous les os). |
| `MontureMotion` | Le mouvement : boîtes de collision (monture et animaux), pas, gravité, petit saut, vapeur, moteur, vent, terrain, pivot. |
| `MontureWind` | Le vent du monde du chariot à voile (direction qui tourne, force avec la pluie et l'orage), calculé à l'identique partout. |
| `MontureSettings` | Les réglages. |
| `MontureLedger`, `MontureAcquisitions` | Les montures actives (une par joueur) et les acquisitions. |

L'animation procédurale est dans `client/model/MontureRig` (pure, testée elle aussi), le rendu dans
`client/render/MontureRenderer` et `MontureModels`, les effets du client (pas, cris, souffle, mécanique, fumée) dans
`client/monture/MontureClientFx`, le journal dans `MontureJournalScreen`. Côté serveur : `monture/MontureFiches` (lecture),
`MontureManager` (invoquer, renvoyer, une seule active, anti-duplication), `MontureData` (le journal sauvegardé),
`MontureItem`, `Montures` (enregistrements et événements), `command/MontureCommands`, `api/MontureApi`.

### Lecture des fiches et des modèles

Les fiches `data/<espace>/montures/*.json` sont lues au démarrage dans les ressources de chaque mod chargé, puis au
lancement du monde et à chaque `/reload` par le gestionnaire de ressources du serveur (un **pack de données peut remplacer
une fiche**) ; le serveur les envoie aux clients. Une fiche invalide est écartée avec une ligne au journal ; une valeur hors
bornes est ramenée dans les bornes avec une remarque (au journal du serveur ; `/monture liste` en donne le nombre à un
admin).

Les modèles `assets/<espace>/models/entity/<modele>.bbmodel` (le champ `modele` de la fiche, par exemple
`medievalships:montures/loup_vapeur`) sont lus par le serveur (places, attelage, encombrement) et par le client (le
dessin). Un modèle absent ou illisible donne le **modèle de secours** de `MontureFallbackModel`, à la taille de la fiche,
avec tous les os, et une ligne au journal. Les textures du modèle sont cherchées, pour chaque texture nommée `<n>` :
`<espace>:textures/entity/montures/<n>.png`, puis `<espace>:textures/entity/<n>.png`, puis la texture de la monture
`textures/entity/montures/<id>.png`, puis un bloc de fer. Un modèle `<modele>_lod.bbmodel`, s'il existe, sert au loin.

### Animation procédurale (par le nom des os)

`MontureRig` anime les os d'après leur nom (§ contrat), calé sur la vitesse réelle et la distance parcourue, sans
allocation par image, avec des angles bornés (rien ne doit traverser le corps : les équipes placent les pivots, le rig
borne) :

- **animaux** : pattes (`leg_*` et `_low`) au pas, à la course (cycle et amplitude selon l'allure : quadrupède, bipède,
  lourd, rampant) et au repos ; cou et tête qui suivent le pas et le virage, mâchoire, oreilles ; queue en chaîne
  (`tail` ⊃ `tail_2` ⊃ `tail_3`) ; respiration de `body` ; ailes du coureur (`wing_*`) repliées, qui battent un peu à la
  course ;
- **mécanismes** : `gear_x/y/z_*` qui tournent selon la vitesse (au ralenti à l'arrêt), `piston_*`, `glow_*` en pleine
  lumière qui pulse et s'intensifie à l'accélération (comme les lanternes et les lueurs d'armure), `lantern_*`, `chain_*`
  et `crate` en pendule, `cloth_*` qui ondule, roues (`wheel_*`) qui tournent selon la distance et leur rayon, `steer_*`,
  `handlebar` et `fork` qui braquent, suspension de `body`, `crane` qui se balance dans les virages, `boom` et `sail`
  orientés au vent, la moto qui s'incline en virage ;
- au-delà de `distanceAnimation` la monture est figée, au-delà de `distanceDetails` seuls les membres bougent, au-delà de
  `distanceLod` le modèle `_lod` est dessiné s'il existe.

### Propulsion et terrain

- **Animal et attelé** : les vitesses de la fiche (`pas`, `course`, `acceleration`, `virage`, `recul`), allure lente et
  allure rapide comme les caravanes. Un animal tourne autour de son centre, un véhicule autour de son essieu arrière (un
  véhicule long reste cohérent dans les virages) ; un attelé ou un traîneau, tirés par leurs animaux, peuvent aussi tourner
  lentement à l'arrêt, pas un véhicule autonome. Les animaux attelés restent devant, inclinés de ±15° au plus dans les
  virages.
- **Vapeur** : la pression monte en `vapeurMontee` secondes, l'accélération est progressive ; fumée et sifflet.
- **Moteur** : nerveux, maniable ; le son du moteur monte en hauteur et en volume avec le régime.
- **Vent** : un vent global (direction qui fait un grand tour en `ventRotationMinutes`, force qui varie et forcit avec la
  pluie et l'orage). La vitesse dépend de l'angle entre le cap et le vent (pleine vent arrière, bonne au largue, nulle vent
  debout) ; le moteur d'appoint à manivelle garantit au moins `moteurAppoint` blocs par seconde (2 au minimum) : le chariot
  n'est jamais bloqué.
- **Traîneau** (`terrain` dans la fiche) : neige, bloc de neige, neige poudreuse, glace, glace compactée, glace bleue et
  glace givrée sous les patins donnent `neige` ou `glace` (la vitesse pleine) ; tout le reste donne `ailleurs`.
- **Collisions** : ni noclip ni bloc cassé ; la monture monte `pas_hauteur`, tombe par gravité, ne vole jamais (pas de
  saut infini).

## Allures (1.51.0)

Les dix animaux et les animaux des attelés marchent avec le même moteur (`MontureAllure`, Java pur, sans allocation par
image, appelé par `MontureRig`) ; les véhicules gardent leur animation (`poseVehicle`).

**La foulée vient des pattes.** La phase de l'allure avance du chemin des pieds divisé par la foulée ; la foulée est le
balayage d'un pied posé divisé par sa part d'appui, et ce balayage est la course que la patte peut vraiment faire au sol :
lue dans le modèle (pivots `leg_*` à l'épaule ou à la hanche, `leg_*_low` au coude, au genou ou au jarret, bas des pieds),
sans dépasser les bornes vérifiées (±35° la patte, ±45° le genou), corps un peu accroupi comme l'allure le veut. Aucune
dimension n'est écrite dans le code : si une équipe déplace un pivot, la foulée suit. Un pied posé recule donc sous le
corps exactement à la vitesse du sol (les essais mesurent un glissement de 0 à 3 % du chemin au pas, au trot et au galop,
10 % au plus pour les postérieurs du loup au galop). En virage, chaque pied balaie le chemin du sol sous lui (une bête qui
tourne sur place piétine ; un animal attelé tourne autour de son véhicule).

**La table des allures** (une ligne par famille ; une fiche inconnue prend la famille de son champ `allure` :
`quadrupede` → cheval, `lourd` → lourd, `bipede` → oiseau, `rampant` → tortue) :

| Famille | Fiches | Pas | Trot | Galop |
|---|---|---|---|---|
| cheval | `cheval_mecanique` | quatre temps, séquence latérale | diagonales, courte suspension | croisé, quatre battues, suspension, nez qui pompe |
| sanglier | `sanglier_mecanique` | quatre temps, pattes courtes | diagonales vives | croisé |
| canidé | `loup_vapeur` | quatre temps | diagonales | rotatoire bondissant, deux suspensions, dos qui fléchit |
| félin | `smilodon_vapeur` | bas, appuis longs | diagonales | rotatoire bondissant, dos très souple |
| ours | `ours_mecanique` | lourd, le corps roule | sans suspension | pesant |
| lourd | `triceratops_mecanique` | lourd, appuis très longs | sans suspension | pesant, presque sans suspension |
| chameau | `chameau_vapeur` | quatre temps | **amble** : les deux pattes d'un même côté ensemble, roulis | croisé |
| oiseau | `raptor_mecanique`, `coureur_vapeur` | bipède, genou vers l'arrière | course | course avec suspension |
| tortue | `tortue_mecanique` | rame en diagonale, pattes qui s'écartent en l'air | idem, plus vite | idem |

Les quatre colonnes (pas, trot, petit galop, galop) se mélangent selon la vitesse : les décalages des pattes glissent
d'une allure à l'autre, la pose ne saute jamais.

**Les pieds** ont une mémoire d'une image à l'autre : posé, un pied est collé au sol ; levé, il décrit son arc (le genou se
plie d'abord, se déplie avant la pose) jusqu'au point de pose suivant. À l'arrêt, le dernier pas se finit, puis les pieds
restés de travers se replacent un à un et les pattes reviennent au repos ; au départ, l'allure reprend sans à-coup ; en
reculant, les pieds se posent derrière (au pas). Le pli de chaque patte se fait dans le sens du modèle (un genou déjà plié
garde son sens ; une patte droite plie vers l'arrière à l'avant, comme le carpe du cheval, vers l'avant à l'arrière, comme
le jarret). Aucune articulation ne tourne plus vite qu'une vraie (3000°/s en appui, 2400°/s en l'air).

**Le corps** suit les pieds posés (hauteur, tangage, roulis ajustés pour que les hanches restent à portée), s'accroupit un
peu en marche, amortit aux allures courues (les jarrets plient au milieu de l'appui), tangue au galop bondissant, roule au
pas lourd et à l'amble, garde sa hauteur pendant la suspension du trot, se penche dans les virages et selon
l'accélération ; en saut, les pattes se replient et la réception comprime. Le cou compense le tangage (la tête garde
l'horizon), hoche au rythme de l'allure ; la queue suit.

**Les bruits de pas** (`MontureClientFx`) tombent sur les appuis réels : la fonction pure `MontureAllure.touchdowns` donne
les pieds posés entre deux phases, sur la phase même que le rendu utilise (l'entité la compte pour la monture et pour son
animal attelé) : quatre bruits par cycle au pas d'un quadrupède, deux au trot et à l'amble (deux pieds posés ensemble font
un bruit un peu plus fort), quatre battues au galop, deux pour un bipède ; plus fort aux allures vives, plus grave et plus
fort pour les lourds. Les réglages `montures.sons` et `montures.volume` s'appliquent toujours.

**Limites.** Pas de pente : le moteur ne connaît que le cap de l'entité, le corps reste horizontal (les pieds touchent le
plan de l'entité). Le raptor et la tortue ont une cadence vive à la course (leur course praticable est courte : bornes des
genoux et long pied du raptor). Au pas, un pied peut se soulever d'un pixel ou deux aux extrémités de sa course (il touche
alors par la pince ou par le talon).

## Le contrat pour les modèles et les fiches (1.50.0)

Rappels et précisions de ce que le socle lit (le contrat complet est celui du lot) :

- **Orientation** : l'avant du modèle est vers **-Z** de Blockbench ; les positions de la fiche (`attelage.positions`) sont
  en blocs dans ce même repère.
- **`seat_n`** : le repère est la **surface d'assise** (là où le bassin du passager se pose) ; `seat_0` est le conducteur.
  Le nombre de places est celui de la fiche (`places`, au plus 5) ; s'il manque des repères, les places manquantes sont
  rangées deux par deux derrière le conducteur.
- **`hitch_n`** : la position du n-ième animal attelé, si la fiche ne la donne pas.
- **`smoke_n`** : la sortie de la fumée et de la vapeur (`fumee` de la fiche : `vapeur` blanche, `noire` ou `charbon`
  épaisse, toute autre valeur une fumée grise ; `aucune` : rien).
- **Roues** : le rayon d'une roue `wheel_*` est la demi-hauteur de ses cubes ; elle roule autour de son axe X.
- **`camera`** de la fiche : `distance` est la distance de la caméra de pilotage, `hauteur` sa hauteur au-dessus du point
  visé ; les deux sont multipliées par les réglages `cameraDistance` et `cameraHauteur`.
- **Sons** de la fiche : `pas` (à chaque appui, deux par cycle de pas ; sinon le son de pas du bloc), `cri` (de temps en
  temps), `souffle` (plus fréquent à la course), `meca` (une couche mécanique). Des événements vanilla ou du mod.

Les montures d'essai du socle (`_essai_animal`, `_essai_attele`, `_essai_autonome`, dans les ressources du test en jeu
seulement) sont des exemples complets de fiche et de modèle.

## API (1.50.0) : `fr.medievalships.api.MontureApi`

Côté serveur, documentée comme celle des caravanes.

| Méthode | Effet |
|---|---|
| `give(player, id)`, `give(server, uuid, id)` | Ajoute une monture au journal ; vrai si elle n'y était pas (`ACQUIRED`, source `api`). |
| `revoke(server, uuid, id)` | La retire du journal (et la renvoie si elle était sortie). |
| `owns(server, uuid, id)`, `owned(server, uuid)` | Le joueur l'a-t-il ? Ses montures. |
| `ids()` | Les ids des fiches lues. |
| `item(id)` | L'objet d'invocation d'une monture (à vendre, à donner). |
| `summon(owner, id)` | L'invoque devant le joueur (sans vérifier qu'il la possède) ; la monture ou null. |
| `dismiss(owner)` | Renvoie sa monture. |
| `active(owner)`, `all()` | Sa monture sortie ; toutes les montures sorties. |

| Événement | Quand |
|---|---|
| `SUMMONED (mount, owner)` | Une monture vient d'apparaître. |
| `DISMISSED (mount, owner, reason)` | Elle a disparu, une fois par monture : `renvoi`, `remplacee`, `caravane`, `deconnexion`, `mort`, `dimension`, `api`, `retiree`, `kill`, `orpheline`, `dechargee`, `arret`, `desactivees`, `supprimee`. |
| `ACQUIRED (server, player, id, source)` | Une monture entre au journal : `objet`, `commande` ou `api`. |
| `CAN_SUMMON (owner, id, world, x, y, z)` | Veto avant d'invoquer : null permet, un texte refuse avec ce message. |
| `PASSENGER_CHECK (mount, player)` | Qui monte comme passager : null sans avis, vrai ou faux. |

### Brancher un marchand, des quêtes, un mod de montures

```java
// Un marchand vend la moto : une fois le prix payé dans la monnaie de votre serveur (votre code), il remet l'objet
// d'invocation ; le premier clic droit l'ajoutera au journal du joueur.
player.giveItemStack(MontureApi.item("moto_vapeur"));

// Ou directement dans le journal, sans objet (une boutique en ligne de commande, un PNJ) :
if (MontureApi.give(player, "loup_vapeur")) {
    player.sendMessage(Text.literal("Le Loup à vapeur rejoint votre journal des montures (/monture)."), false);
}

// Une quête offre une monture en récompense et l'invoque tout de suite :
if (MontureApi.give(player, "chameau_vapeur")) {
    MontureApi.summon(player, "chameau_vapeur");
}

// Pas de monture pendant une course, ni dans une zone protégée :
MontureApi.CAN_SUMMON.register((owner, id, world, x, y, z) -> enCourse(owner) ? "Pas de monture pendant la course." : null);

// Un journal de quêtes qui note les acquisitions :
MontureApi.ACQUIRED.register((server, uuid, id, source) -> quetes.noter(uuid, "monture:" + id));
```

Un mod qui ajoute ses propres montures n'a besoin d'aucun code : il livre `data/<son espace>/montures/<id>.json` et son
modèle selon le contrat ; l'objet d'invocation `medievalships:monture_<id>` est créé au démarrage pour chaque fiche
présente dans les mods chargés (le nom vient de la clé de langue `item.medievalships.monture_<id>`).

Un serveur qui préfère que les montures s'achètent seulement (et non par le simple usage d'un objet trouvé) met
`acquisitionParObjet` à `false` : l'objet n'invoque alors que les montures déjà au journal.

## Réglages (1.50.0)

Dans `config/medievalships.json`, section `server` → `montures`. Le mouvement est réglé par le serveur ; l'affichage, les
sons et les particules par chaque client, de son propre fichier, comme les caravanes.

| Réglage | Défaut | Effet |
|---|---|---|
| `actives` | `true` | Les montures utilisables (false : ni invocation ni journal ; celles qui sont sorties sont renvoyées). |
| `vitesseGlobale` | `1.0` | Facteur de toutes les vitesses des fiches (0,25 à 2). |
| `vitesseMax` | `12.0` | Plafond des vitesses, en blocs par seconde (au plus 12). |
| `vitesses` | `{}` | Par monture, des valeurs qui remplacent la fiche : `{"loup_vapeur": {"course": 9.0, "virage": 6.0}}` (`pas`, `course`, `acceleration`, `virage`, `recul`). |
| `modeConduite` | `"caravanes"` | Les touches : comme le réglage des caravanes, `"paliers"` ou `"maintenir"`. |
| `sauter` | `true` | Le petit saut des animaux agiles. |
| `acquisitionParObjet` | `true` | Le premier usage d'un objet ajoute la monture au journal. |
| `cameraDistance`, `cameraHauteur` | `1.0` | Facteurs de la caméra de pilotage donnée par les fiches. |
| `sons`, `volume` | `true`, `1.0` | Les sons des fiches (pas, cris, souffle, mécanique) et leur volume (0 à 2). |
| `particules`, `particulesParSeconde` | `true`, `16` | La vapeur et la fumée aux repères `smoke_*`, et leur plafond par monture (au plus 80). |
| `distanceRendu` | `128` | Distance de dessin (blocs). |
| `distanceAnimation`, `distanceDetails`, `distanceLod` | `64`, `40`, `48` | Animée ; détails animés ; modèle `_lod` au-delà. |
| `ventForce`, `ventRotationMinutes` | `1.0`, `20` | La force du vent (0 à 2) et le temps d'un grand tour de sa direction. |
| `moteurAppoint` | `2.0` | La vitesse du moteur d'appoint du chariot à voile (2 à 6 blocs par seconde). |
| `vapeurMontee` | `6.0` | Le temps de montée en pression d'un véhicule à vapeur (secondes). |

## Sons (1.50.0)

Deux couches, sans aucun son téléchargé :

- **les sons de la fiche**, joués par le client : pas à chaque appui (au rythme de l'allure ; le son de pas du bloc si la
  fiche n'en donne pas), souffle (plus fréquent à la course), cri de temps en temps, une couche mécanique ; les intervalles
  varient pour que rien ne boucle de façon pénible ;
- **une couche mécanique** par le moteur de sons des véhicules, avec six profils (`assets/medievalships/vehicles/sounds/`) :
  `monture_animal` (engrenages, cliquetis, sifflement de vapeur), `monture_attele` (roues au pas, au trot, au galop, sol,
  essieux, bois, chaînes de l'attelage, lanterne), `monture_traineau` (patins sur le sol, frottement, bois, chaînes),
  `monture_vapeur` (roues, engrenages, pistons et chaudière dont la hauteur monte avec la vitesse, échappement, pression,
  sifflet rare), `monture_moteur` (moteur dont la hauteur et le volume suivent le régime, pistons, échappement, passages),
  `monture_vent` (roues, voile qui faseye et claque, cordages, mât, manivelle du moteur d'appoint). Ils réutilisent les
  sons des véhicules existants et la synthèse maison (`tools/audio/`), et passent `tools/audio/check_profiles.py`.

## Test en jeu (1.50.0)

`MontureGameTest` (seul avec la valeur ONLY `"montures"`, et à la fin du scénario complet) parcourt **toutes les fiches
présentes** : les montures d'essai sur la branche du socle, les vingt une fois livrées. Pour chacune : invoquée au sol,
captures de profil, de trois-quarts et de nuit, montée par un vrai clic droit, caméra derrière et au-dessus, avancer avec
les vraies touches (capture en mouvement et en vue de pilotage), tourner, reculer, un passager à son repère, Maj pour
descendre, `/monture renvoyer` ; poussée contre un mur, elle s'arrête sans le traverser ni le casser. Puis : le traîneau plus
rapide sur la neige que sur la pierre, le chariot à voile plus rapide vent arrière que vent debout et jamais bloqué, une
seule monture active avec une caravane, une monture en double qui disparaît, l'objet d'invocation (acquis au premier usage,
non dépensé), le journal, les commandes, le changement de dimension. Captures : `montures_<id>_1_profil`,
`_2_trois_quarts`, `_3_mouvement`, `_4_pilotage`, `_5_nuit`, et `montures_journal`. Sur le serveur dédié du scénario
complet, chaque monture est seulement invoquée, montée, conduite et renvoyée (le temps du job).

## Limites (1.50.0)

- Les montures ne nagent pas : elles s'arrêtent au bord de l'eau profonde (et d'un à-pic), et ne s'y invoquent pas.
- Pas de vol, même pour le coureur : ses ailes ne sont qu'animées.
- Les passagers ne conduisent jamais ; un animal n'a qu'une place sauf si sa fiche en donne plus.
- L'icône d'un objet d'invocation est celle livrée par l'équipe de la monture (`textures/item/montures/<id>.png`) : sans
  elle, l'inventaire montre la texture manquante (le journal, lui, montre une selle).
- Les montures ne sont jamais sauvegardées : après un redémarrage du serveur, on les invoque de nouveau (le journal, lui, est
  sauvegardé).
