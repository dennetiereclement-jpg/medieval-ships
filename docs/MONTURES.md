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

L'animation procédurale est dans `client/model/MontureRig` (pure, testée elle aussi ; les pendules des choses pendues dans
`MontureBalancier`, 1.54.0), le rendu dans `client/render/MontureRenderer` et `MontureModels`, les effets du client (pas,
cris, souffle, mécanique, fumée) dans `client/monture/MontureClientFx`, le journal dans `MontureJournalScreen`. Côté
serveur : `monture/MontureFiches` (lecture),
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
  lumière qui pulse et s'intensifie à l'accélération (comme les lanternes et les lueurs d'armure ; 1.54.10 : 0,95 de leur
  couleur au moins, mécanique à l'arrêt, 0,82 avant), `lantern_*`, `chain_*`
  et `crate` en pendule, `swing_*` en vrai pendule amorti (1.54.0, § Les choses pendues), `cloth_*` qui ondule, roues
  (`wheel_*`) qui tournent selon la distance et leur rayon, `steer_*`, `handlebar` et `fork` qui braquent, suspension de
  `body`, `crane` qui se balance dans les virages, `boom` et `sail`
  orientés au vent (1.54.10 : selon la `voile` de la fiche, § Le contrat), la moto qui s'incline en virage ;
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

**Limites (1.51.0).** Pas de pente : le moteur ne connaît que le cap de l'entité, le corps reste horizontal (les pieds
touchent le plan de l'entité). Le raptor et la tortue ont une cadence vive à la course (leur course praticable est courte :
bornes des genoux et long pied du raptor). Au pas, un pied peut se soulever d'un pixel ou deux aux extrémités de sa course
(il touche alors par la pince ou par le talon). Voir 1.52.0 ci-dessous.

## Allures sur le vrai sol (1.52.0)

Le moteur des allures (`MontureAllure`, Java pur) pose désormais les animaux sur le sol du monde. Tout vient du modèle et
de la fiche (`MontureModelInfo`, pivots `leg_*`, bas des pieds) : aucune dimension n'est écrite dans le code, les modèles
retravaillés en parallèle suivent d'eux-mêmes. Les véhicules (`poseVehicle`), les anciennes caravanes et la caméra de
pilotage ne changent pas : sans mesure (`MontureRig.State.terrain` faux, la valeur par défaut), la pose est identique à
celle de 1.51 (un essai le vérifie image par image).

**Le sol sous chaque pied.** À chaque image, avant d'avancer les pieds, le rendu (`MontureRenderer`) mesure le sol pour la
monture et pour chaque animal attelé (`Moteur.measure`) : le dessus des boîtes de collision des blocs
(`CaravanTerrain.ground`), de 2,5 blocs sous la monture à 1,2 bloc au-dessus. Sous un pied posé, c'est le plus haut sol de
son empreinte (pince, talon, côtés) ; pour un pied levé, c'est l'endroit où il va se poser, et aussi le plus haut sol du
chemin qui lui reste ; et le sol au même endroit de l'autre côté de la monture (ce qui dit si le sol penche de côté).
Plus bas que la fenêtre (un à-pic, le bas d'un escalier), la patte pend et le corps se pose sur les
autres.

**Le corps prend la pente.** Un plan passe au mieux par les pieds (moindres carrés) : le corps en prend le tangage (±30° au
plus) et le roulis (±12°, jamais plus que la pente de côté mesurée : un pied seul sur une marche devant lui, une
diagonale de pieds à des hauteurs différentes, ne font pas pencher le corps de côté), lissés dans le monde (une marche montée d'un coup ne fait pas sauter le corps : ses pieds le
portent). Le corps se place au-dessus de ce plan assez haut pour que le pied le plus haut s'y pose en pliant le genou
jusqu'à sa borne, sinon assez bas pour que le plus bas l'atteigne, la patte tendue : plutôt un pied qui flotte qu'un pied
dans le bloc. Seuls
comptent les pieds qui portent et ceux qui vont se poser (un pied levé au début de son pas ne retient pas le corps en
l'air, sauf s'il monte une marche). Quand trois pieds au moins portent et ne tiennent pas tous dans ce jeu, le corps
penche davantage, ou moins, jusqu'à ce qu'ils tiennent. Le pli possible du genou et la portée de chaque patte sont lus
sur le modèle : des pattes plus longues ou un corps plus court changent ces bornes d'eux-mêmes. Le rendu applique ce tangage et ce roulis avant l'échelle de la fiche (`Moteur.terrainPose`) ; la selle les suit
(`MontureAllure.terrainShift`, côté client).

**Chaque pied sur le vrai sol.** Les cibles des pieds sont données dans le repère du sol puis passées dans celui du modèle :
chaque patte s'allonge ou se plie pour poser son pied à la hauteur mesurée. Un pied qui se poserait à cheval sur le bord
d'une marche avance ou recule un peu pour être tout entier d'un côté. Un pied levé passe au-dessus du nez des marches (il
monte au plus haut de ce qui lui reste à franchir, redescend une fois le bord passé). Les pattes des modèles qui ne sont
pas filles du corps (smilodon, tricératops, chameau, coureur, tortue) suivent maintenant le corps quand il penche.

**Cadences.** Un plafond de cadence selon la taille (`MontureAllure.cadenceMax` : la longueur des pattes et du corps, un
pendule) : au-delà, le pas s'allonge, puis l'appui raccourcit, tant que les pieds ne glissent pas. Le raptor et la tortue
ne galopent plus à 5 Hz. Mesures (pas / trot / galop, Hz) : cheval 2,1 / 1,9 / 2,0 ; sanglier 2,5 / 2,4 / 2,5 ; loup
2,7 / 2,6 / 2,6 ; smilodon 2,1 / 2,1 / 2,0 ; ours 2,2 / 2,1 / 2,2 ; tricératops 2,0 / 2,0 / 2,0 ; chameau 2,4 / 2,4 / 2,5 ;
raptor 2,2 / 2,2 / 2,2 ; coureur 3,0 / 2,7 / 2,5 ; tortue 2,7 / 2,7 / 2,7. Le loup et le coureur dépassent un peu leur
plafond : leurs pattes ne peuvent pas allonger le pas davantage sans glisser. Glissement d'un pied posé : 0,6 à 3,1 % du
chemin. La bande où un pied peut se soulever en fin de course est réduite (de 6 à 3,5 % de la hauteur de la patte).

**Mouvements secondaires**, indépendants du nombre d'images par seconde (`Pieds`, avancés une fois par image) : la queue
et les oreilles sont des ressorts amortis (en retard sur l'allure, rejetées au freinage, rebond à l'arrêt) ; la tête
compense en plus la moitié de la pente du sol (le regard reste horizontal) ; le souffle au repos est plus vif et plus
profond après un galop (l'essoufflement monte au galop et avec l'élan de la vie de la monture, retombe en un quart de
minute) ; après un long arrêt, le poids passe doucement d'une patte à l'autre (le corps glisse d'un côté puis de
l'autre au-dessus des pattes plutôt que de rouler : une patte tendue plierait beaucoup pour une hanche qui baisse d'un rien).

**Bruits de pas.** Chaque pied posé sonne sur le bloc qui est sous lui (le bruit de pas du bloc, un événement du jeu), en
plus de la voix `pas` de la fiche une fois par battue. Volume et hauteur suivent le poids de l'animal
(`MontureAllure.weight` : sa famille et ses pattes) : l'ours et le tricératops sourds et lourds, le raptor et le coureur
légers et vifs.

**Ce que les essais mesurent** (`MontureTerrainTest`, sol simulé, l'entité qui monte d'un demi-bloc par tick comme sur le
serveur) : sur des dalles, 90 % des pieds posés sont entre −1,2 et +2,4 px du vrai sol pour les dix animaux, au pas et au
trot (sans mesure : jusqu'à 8 px au-dessus), sans roulis ; le même résultat à 30 et à 144 images par seconde ; sur une marche de côté,
le corps roule du bon côté (pieds bas jusqu'à 5 px au-dessus du sol : le roulis est borné, un genou ne plie que de 45°) ;
sur un sol plat mesuré, rien ne change.

**Limites (1.52.0).** Les bornes des articulations (±35° la patte, ±45° le genou) limitent ce qu'une patte peut rattraper.
Sur un bloc entier posé devant elle, 90 % des pieds restent à moins de 2 à 11 px du sol selon l'animal et l'allure ; un
escalier (45°) est plus raide que ce que les pattes peuvent suivre : le corps penche de 30°, mais des pieds restent jusqu'à
14 px dans les marches ou au-dessus pendant la montée, et en descendant au trot la monture tombe de marche en marche
(l'entité est en l'air, les pattes se replient). 1.54.8 : sur l'escalier, les pieds posés restent à moins de 6 px du sol
(§ Les pieds au bord d'une marche, Moins de 4 px et les demi-blocs). Le serveur ne connaît pas la pente : le cavalier n'est penché qu'au client.
Non vérifié en jeu par l'équipe R (le rendu, la selle, les bruits par pied ne se compilent qu'en intégration).

## Véhicules sur le vrai sol (1.53.0)

Les dix véhicules se posent à leur tour sur le sol du monde (`MontureRoues`, Java pur, lu sur le modèle comme les pattes en
1.52 : aucune cote dans le code). Les anciennes caravanes (`CaravanEntity`) ne changent pas ; sans mesure
(`MontureRig.State.terrain` faux, la valeur par défaut), la pose d'un véhicule est celle de 1.52 (un essai le vérifie image
par image, et aussi qu'un sol plat mesuré ne change rien).

**Les appuis, lus sur le modèle.** Chaque roue `wheel_*` (son pivot, son rayon : la hauteur de son pivot au-dessus de son
bord bas, ses cubes tournés comme le rendu les dessine, depuis la 1.54.0), les
deux bouts de chaque patin `skid_*` du traîneau (le bas du patin, la spatule relevée exclue), et, pour une charrette à un seul
essieu, son attelage (`hitch_*` : là où se tient l'animal, dont le poitrail porte les brancards). Des roues en ligne (la
moto) ne donnent pas de roulis ; un seul essieu sans attelage, pas de tangage.

**Le sol sous chaque appui.** À chaque image, après les animaux attelés, le rendu mesure le sol (le dessus des boîtes de
collision des blocs) sous chaque appui, de 4 blocs sous le véhicule à 1,2 bloc au-dessus (la hauteur de l'entité suit le plus
haut de ses points de sol, animaux compris : sur une pente, l'attelage monte devant la caisse). Sous une roue, c'est le plus
haut point de son cercle posé sur le sol qu'elle couvre : une roue monte sur le nez d'une marche avant que son moyeu y soit
(le bord est cherché par dichotomie). Les appuis sont mesurés là où le châssis penché les dessine ; si le plan qu'ils donnent
penche autrement (un bout de patin passe le nez d'une marche), une seconde mesure là où ce plan les met, et le plus haut des
deux sols. Sous l'attelage d'une charrette, c'est le poitrail de son animal posé sur son propre sol.

**Le châssis prend la pente** (moindres carrés sur les appuis, ±45° de tangage, ±28° de roulis) sans qu'aucune roue ne
s'enfonce de plus d'un demi-pixel ; chaque appui suit son sol vite en montant et avec la gravité en descendant (une roue
tombe d'une marche) ; une roue qui ne touche plus descend sur sa course (2,4 px au plus, le contrat des os). La caisse suit
le châssis sur un ressort amorti (1,8 à 2,6 Hz, débattement de 3° et 1,2 px : un petit rebond sur une marche), en petits pas
fixes : le même mouvement à 30 et à 144 images par seconde. La selle suit le châssis (côté client, comme en 1.52).

**Roues, direction, brancards.** Chaque roue tourne exactement du chemin de son point de contact : la distance, le virage
(la roue extérieure plus que l'intérieure), la pente comprise. Les roues avant braquent selon le vrai virage à l'endroit de
leur pivot (l'intérieure plus que l'extérieure, ±30°), depuis l'essieu arrière en 1.54.0 ; à l'arrêt, selon la direction
demandée. Les brancards ou le timon
vont chercher le poitrail des animaux attelés posés sur leur sol (±18°) : dans une pente, l'attelage et le véhicule restent
liés. Les patins suivent leurs deux bouts (±12°).

**La butée de la tête.** Quand une réaction baisse la tête (manger, flairer, somnoler, les gestes de la vie de la monture),
aucune pièce de la tête ni du cou ne passe sous le sol : les points bas possibles (une corne, un sabre, la mâchoire) sont lus
sur le modèle ; si le plus bas passe sous le niveau des pieds, le cou se relève de ce qu'il faut, puis la tête, chacun dans
sa borne. Avant : le sanglier à −3,4 px, le smilodon à −2,3 px (les sabres en mangeant), le tricératops à −4,8 px, la
tortue à −0,7 px ; maintenant tous au-dessus de 0,15 px.

**Sons calés sur le mouvement** (`MontureRoulement`, joués par `MontureClientFx`), que des événements vanilla, en plus des
profils de 1.50 dont les couches au hasard qui faisaient la même chose sont retirées (le sol sous les roues et les patins,
l'échappement, le claquement de voile) :

- le roulement : le bruit de pas du bloc sous les roues arrière, deux fois par tour de roue, plus fort avec la vitesse (plus
  grave pour les chariots et la locomobile) ;
- les patins du traîneau au chemin parcouru : la neige crisse (`block.snow.step`), la glace siffle (`item.brush.brushing.generic`),
  ailleurs le pas du bloc ;
- le halètement (`block.fire.extinguish`) : quatre coups par tour de la grande roue, deux au-delà de cinq par seconde, pour la
  locomobile, la moto et les véhicules qui ont de la vapeur (le chariot-grue, le fourgon blindé) ;
- la voile (`entity.ender_dragon.flap`) : d'autant plus souvent que le vent est fort et la voile mal gonflée ;
- le bois grince (porte, portillon, trappe en bois, joués graves) au début d'un virage serré puis de temps en temps tant qu'il
  dure, et après le choc d'une marche (le châssis qui bascule d'au moins 3° en un tick : `block.wood.fall`, ou
  `block.metal.fall` pour la locomobile et la moto).

Volumes de 0,1 à 0,5 (fois le réglage `montures.volume`), au plus sept coups par seconde pour chaque son.

**Ce que les essais mesurent** (`MontureRouesTest`, sol simulé, l'entité qui monte d'un demi-bloc par tick ; 60 images par
seconde, 3 b/s) : dans une pente de 30 %, le châssis à 16,4 à 16,8° (atan 0,3 = 16,7°), aucune roue dans le sol, au plus
0,25 px au-dessus (le traîneau 0,5) ; sur une marche d'un bloc, une dalle, une dalle sous un côté, un escalier, les roues
entrent au plus de 0,1 à 1,2 px dans le sol (jusqu'à 1,7 px à 144 images par seconde) ; une marche de côté fait rouler le
châssis du bon côté (pas la moto). Les sons : `MontureRoulementTest` (cadences, niveaux, événements vanilla).

**Captures en jeu** (`MontureGameTest`, passe complète) : `montures_<id>_6_gros_plan` (trois-quarts à la moitié de la
distance) et `montures_<id>_7_relief` (la monture en marche, de côté, sur un petit relief bâti par le test à côté de l'aire :
une dalle, une marche d'un bloc, trois marches d'escalier), moins de deux secondes de plus par monture.

**Captures de la tête (1.54.5).** `montures_<id>_8_tete` : la tête de chaque animal de profil, en gros plan, cadrée sur l'os `head` au repos et tout ce qu'il porte (`MontureModelInfo.headBounds`, avec la mâchoire et les cornes) ; l'œil du joueur jamais sous la hauteur d'un joueur debout sur l'aire, ni dans le corps. `montures_<id>_9_gueule` (les animaux à mâchoire) : le même cadre au plein d'un bâillement, pour voir l'intérieur de la gueule. Le client de la capture avance le repos de la monture jusqu'à son prochain bâillement (`MontureVieClient.baillerPourCapture`, `MontureGueule.pleinBaillement`) : c'est le vrai bâillement, avec la tête relevée et les oreilles en arrière ; s'il tombe après 40 s de repos, la monture somnole déjà un peu (tête plus basse). Les vues 1 à 7 ne changent pas.

**Capture de la marche (1.54.5).** `montures_<id>_10_marche` (les animaux) : à l'arrêt sur un palier d'un bloc bâti à l'écart du relief, regardant le vide, le pied de devant le plus avancé posé au ras de l'arête (le milieu de sa pince sur le bord, la pince au-dessus du vide) ; de côté, à hauteur des pieds. Le pied doit rester posé sur le bord, sans flotter ni entrer dans le bloc (§ Les pieds au bord d'une marche). Le pied au repos et sa pince sont lus du moteur des pattes que le rendu du client a pris (`Moteur.footRest`, `Moteur.footSize`). Les vues 1 à 9 ne changent pas.

**Limites (1.53.0).** La charrette, sur ses deux roues, fait un petit saut (jusqu'à 5 px) en abordant une marche d'un bloc :
la roue monte sur le nez de la marche avant de le toucher. Dans un escalier (45°), le traîneau bascule de marche en marche et
ses patins peuvent flotter 7 px un instant. Le serveur ne connaît pas la pente : la boîte de collision ne penche pas. La
butée de la tête se règle sur le niveau des pieds, pas sur le sol réel devant l'animal (une pente qui descend devant lui
laisse de la marge, une pente qui monte peut en manquer). Non vérifié en jeu par l'équipe R : le rendu, les sons et les
captures ne se compilent qu'en intégration.

## Véhicules sur le vrai sol : retouches (1.53.1)

**La roue ne quitte le sol qu'au contact.** Devant une marche plus haute que son moyeu, la roue montait en 1.53.0 une rampe
à 63° un quart de bloc avant la contremarche : la charrette, sur ses deux roues, « sautait » de 5 px. La rampe est
maintenant à 83° (`MontureRoues.RAMP` = 8) : la roue se lève quand elle touche la contremarche, puis passe sur le nez.

**Une mesure qui se retrouve elle-même.** Les roues sont mesurées là où le châssis penché les dessine, et ce qu'elles
trouvent penche le châssis. En 1.53.0, quand les deux ne s'accordaient pas, on gardait le plus haut de deux mesures : la roue
avant d'un chariot restait jusqu'à 3,5 px en l'air devant une marche. Maintenant on cherche l'assiette qui se retrouve
elle-même (jusqu'à six mesures dans l'image, la sécante quand deux essais l'encadrent : 91 à 97 % des images n'en font
qu'une, moins de 1 % six) ; sinon, sous une roue, le plus haut des deux derniers sols (jamais dans la marche).

**Le patin pose toute sa semelle.** En 1.53.0, le sol n'était lu que sous les deux bouts de chaque patin : sur une marche d'un
bloc, le nez de la marche traversait la semelle de 15 px (7 px sur une dalle, 11 px dans un escalier) ; les « 7 px en l'air »
de l'escalier étaient au contraire des bouts au-dessus d'une marche plus basse quand la semelle portait déjà sur un nez.
Maintenant le sol est lu tout le long de la semelle (un point par quart de bloc, les nez des marches par dichotomie) et un
peu au-delà de ses bouts (la spatule relevée monte sur ce qui est devant, en rampe à 56°) ; la semelle se pose, comme une
planche, sur l'enveloppe par le haut de ce sol, sur l'arête qui passe sous son milieu ; quand son milieu passe un nez, elle
bascule d'une arête à l'autre en tournant autour de lui, sur 0,3 bloc.

**La tête sur le vrai sol.** La butée de la tête se règle sur le sol sondé sous son museau, côté client (rien au serveur) :
le rendu sonde le sol là où le point le plus bas de la tête était à l'image d'avant, et un huitième de bloc devant et
derrière (le plus haut des trois), le corps posé retranché (`MontureRig.headFloor`, `MontureRig.State.headFloor`). Une marche
devant (6 px plus haut que les pieds) : la tête s'arrête dessus (la tortue, au bout des bornes de son cou, à 3,5 px) ; un
rebord devant : la tête n'est plus arrêtée au niveau des pieds (le tricératops descend alors à −4,5 px). Rien n'est sondé
quand la tête est haute (son point le plus bas à plus de 32 px) ; sans sol sondé, le niveau des pieds, comme en 1.53.0.

**Le timon court vise le poitrail.** Le timon du traîneau ne fait qu'un tiers de bloc ; ses loups (écartés à ±15,2 px en
1.52.3) sont au bout de chaînes, leurs poitrails 2,6 blocs devant son pivot : en levant son bout jusqu'à eux, il basculait à
sa borne (18°) pour des poitrails montés d'un dixième de bloc. Brancards et timons visent maintenant le poitrail des animaux
(`MontureRig.State.hitchReach` : la moyenne de leur place, chacun posé sur son sol) quand il est plus loin que leur bout :
6,5° pour des loups montés de 0,3 bloc. Pour les chariots, dont le bout touche presque le poitrail, l'écart est petit (2 à
13 % de rotation en moins ; 28 % pour le chariot marchand, dont le timon s'arrête 0,7 bloc avant le poitrail du sanglier ;
rien pour le fourgon).

**Ce que les essais mesurent (1.53.1)** (`MontureRouesTest` et un banc hors jeu ; 30, 60 et 144 images par seconde, 3 b/s).
Le contact est mesuré en vrai : le plus court chemin du cercle de la roue au sol plein, une contremarche comprise (posée sur
le nez d'une marche, la roue touche), et toute la semelle d'un patin.

- Marche d'un bloc : roues dans le sol 0,6 px au plus ; en montant, aucune roue en l'air de plus de 1 px (la charrette
  0,1 px ; en 1.53.0 : 1,5 px en vrai contact, 5 px au-dessus du sol) ; la semelle du traîneau dans le sol 0,3 px au plus
  (1.53.0 : 15 px).
- Dalle, escalier : roues dans le sol 0,5 px au plus, semelles 0,6 px. En descendant d'une dalle, une roue tombe avec la
  gravité (jusqu'à 3 px en l'air pendant deux ou trois images) ; au sommet de l'escalier, le traîneau bascule de même
  (jusqu'à 4,7 px au-dessus du nez, un dixième de seconde).
- Dalle sous un côté : roues 0,8 px, semelles 1,1 px ; quand le châssis rigide ne peut pas toucher ses quatre roues, une roue
  pend sur sa course (1,9 px).
- Pente de 30 % : 0,3 px au plus.

**Captures en jeu.** Le relief est pris l'avant de la boîte du véhicule (ses roues avant, pas ses animaux) à un demi-bloc de
la dalle : ses roues prennent la dalle au moment de la capture (en 1.53.0, seuls les animaux y arrivaient).

**Limites (1.53.1).** Le serveur ne connaît pas la pente (la boîte de collision ne penche pas). Devant une marche plus haute
que le moyeu, la roue se lève d'un coup au contact (en une ou deux images : le serveur monte l'entité d'un bloc en un tick).
Le timon et les chaînes du traîneau n'atteignent pas les loups (1,3 bloc les sépare dans le modèle) : le timon ne fait que
les viser. Le sol sous la tête est lu avec une image de retard. Non vérifié en jeu par l'équipe R : le rendu, les sons et les
captures ne se compilent qu'en intégration.

## Effort, sillage, patins (1.54.0)

Le principe « Zelda » appliqué aux véhicules attelés (équipe R, allures). Tout est côté client et ne coûte rien au serveur.
Ni la vue de pilotage ni les anciennes caravanes ne changent.

**L'effort des animaux attelés** (`MontureEffort`, Java pur, tenu par `MontureEntity` côté client). Il se résume à deux
nombres, de 0 à 1 :

- **il tire**, au démarrage, en montée et derrière un véhicule lourd. Il se penche en avant (jusqu'à 4°), baisse l'encolure
  (12°) et la tête (4°), couche les oreilles et s'accroupit (5 % de la hauteur des pattes avant, 6 % des postérieures). Sa
  foulée raccourcit de 20 % et appuie. À vitesse établie, il se redresse : il ne garde que 15 % d'effort derrière le
  véhicule le plus lourd.
- **il retient**, au freinage et en descente. Il se cabre un peu en arrière (3°), relève l'encolure (8°) et la tête, met
  les postérieurs sous lui (7 %) et fait des pas plus courts (12 %).

L'effort monte vite (0,2 s) et retombe lentement (0,8 s) ; la retenue monte en 0,15 s et retombe en 0,5 s. La pente vient
de `CaravanSlope` (montée par bloc parcouru) : l'effort commence à 6 % de pente et il est entier à 40 %. Le démarrage
compte en part de l'accélération de la fiche du véhicule (entier à la moitié de celle-ci), et il pèse deux fois moins à
pleine course. Le poids du véhicule pour son attelage (0..1) se lit dans les fiches : moitié son accélération rapportée à celle de
ses bêtes, moitié le volume de son corps par bête (sans les brancards ni le timon, qui ne pèsent rien). La charrette est la plus légère (0,3 environ) ; viennent ensuite le traîneau (0,4),
puis la diligence (0,5), puis le marchand, la grue, le fourgon et le bâché (0,7 à 0,8). La phase de l'animal avance avec
la même foulée raccourcie que celle que la pose lit, si bien que ses pieds posés ne glissent pas. Tout passe par
`MontureRig` (le corps penché, l'accroupi de `MontureAllure`, l'encolure, la tête, les oreilles), avant la butée de la
tête (`MontureRig.Butee`) et dans les bornes du contrat.

**Les particules des roues et des patins** (`MontureSillage`, Java pur ; `MontureClientFx`). Ce sont des particules
vanilla, choisies selon le bloc sous chaque roue et sous chaque patin :

- sur la terre sèche et le sable, de la poussière couleur du sol (celle des caravanes, `CaravanPatina`) et quelques
  miettes du bloc. Il n'y en a plus sous la pluie, comme pour les caravanes ;
- sur la neige (couche, bloc, neige poudreuse), des flocons et de la neige, plus haut sous les patins ;
- dans une eau peu profonde, des éclaboussures. Il n'y en a rien en eau profonde. L'éclaboussure du gué de
  `MontureVieClient` ne double plus celle d'un véhicule à roues ou à patins ;
- sur la pierre, le bois et le reste, rien.

Le débit croît avec la vitesse, de 0,8 à 7 blocs/s (au plus 5 par seconde et par roue sur la terre, 3 par patin ; 9 par
patin et 5 par roue dans la neige ; 6 dans l'eau). Il est plafonné à 24 par seconde et par véhicule (et par
`particulesParSeconde`). Tous les véhicules ensemble ont un budget de 12 particules par tick. Il n'y a rien avec les
particules « minimales » du jeu, et moitié moins avec les « réduites ». Les particules ne partent que d'un véhicule dessiné
à moins de 40 blocs de la caméra, qui roule au sol. Le sol est lu une fois par appui et par tick, et ce qu'un bloc fait
voler est appris une fois. Les particules ne sont que des particules vanilla, donc Sodium les dessine comme les autres.

**Le traîneau en haut d'un escalier.** L'avant ne retombe plus à la gravité au-dessus du nez de marche. Quand un bout du
patin tombe encore alors que l'autre est posé, ce bout tourne autour du bout posé jusqu'à ce que la semelle touche le sol
(son enveloppe, mesurée sous chaque patin), sans jamais descendre sous sa propre mesure. Voici le relevé
(banc hors jeu, à 30, 60 et 144 images par seconde) :

| Sol | Patin en l'air avant | Patin en l'air maintenant | Patin enfoncé |
|---|---|---|---|
| Escalier | 4,7 px | 0,4 px | 0,6 px |
| Marche | 3,1 px | 0,3 px | 0,3 px |
| Dalle | 1,7 px | 0,1 px | 0,4 px (0,6 en 1.53.1) |

Les roues ne changent pas.

**La tête sur le vrai sol, sans retard.** La pose sonde elle-même le sol sous la tête qu'elle pose
(`MontureRig.State.headSol`), dans l'image même. Elle ne le relit que si la tête a bougé, et une seule fois même si
plusieurs passes dessinent la monture. Le rendu garde le sol de chaque animal attelé jusqu'à la pose.

**Les tests** (JUnit, Java pur) :

- `MontureEffortTest` : l'effort selon le démarrage, la pente, le freinage et le poids ; la foulée ; la pose des six bêtes
  d'attelage, dans les bornes du contrat ;
- `MontureSillageTest` : la particule selon le sol, le débit selon la vitesse, le plafond et le budget ;
- `MontureRouesTest` : la tête sondée par la pose ; le patin posé sur le relief, jusqu'à 1 px.

**Le pivot et la boîte des véhicules.** Le pivot est le point autour duquel le serveur fait tourner un véhicule
(`MontureMotion.pivotZ`) ; jusqu'en 1.53.3, il était estimé à 28 % de la longueur du modèle derrière son centre. Cette
longueur comprenait les brancards et le timon, si bien que le pivot avançait quand on les allongeait. En 1.54.0 :

- un véhicule à roues tourne autour de son **essieu arrière réel**, lu dans les pivots des roues `wheel_*`
  (`MontureModelInfo.rearAxleZ`) : l'essieu arrière d'un chariot à quatre roues, l'essieu unique de la charrette, la roue
  arrière de la moto. Les roues fixes y roulent sans glisser de côté, et le rendu braque les roues avant depuis ce même
  essieu (`MontureRoues.axleZ`) ;
- le traîneau garde l'ancienne règle, prise sur ses patins seuls (leur centre moins 28 % de leur longueur) ;
- un véhicule sans roue ni patin garde l'ancienne règle, sur la boîte du corps.

La boîte du corps (`MontureModelInfo.bodyBounds`) ne compte plus les os `shaft`, `shaft_*` ni ce qu'ils portent. Les bêtes
gardent leurs boîtes. Le timon, entre la caisse et les bêtes, n'a pas de boîte : un joueur ne se cogne jamais à une monture,
et les points de sol d'une boîte sous le timon feraient monter la caisse sur une marche qu'elle ne touche pas. L'encombrement
de toutes les boîtes (avec les bêtes) ne change pour aucun véhicule ; le cadrage de la vue de pilotage le lit, et il reste
donc le même. Le son du roulement et le poids de l'effort lisent aussi le corps sans brancards. En blocs (l'avant vers +z),
entre la 1.53.3 et la 1.54.0 :

| Véhicule | Pivot avant | Pivot après | Boîte du corps avant | Boîte du corps après |
|---|---|---|---|---|
| Chariot bâché | −0,38 | −1,15 | −1,93 à 5,10 | −1,93 à 2,75 |
| Chariot grue | −1,15 | −1,30 | −2,97 à 5,31 | −2,97 à 2,66 |
| Chariot marchand | −0,47 | −0,81 | −1,76 à 4,10 | −1,76 à 2,16 |
| Chariot à voile | −1,28 | −1,44 | −2,34 à 2,50 | sans changement |
| Charrette | −0,07 | −0,48 | −1,27 à 4,19 | −1,27 à 1,84 |
| Diligence | −0,39 | −1,05 | −1,98 à 5,27 | −1,98 à 2,42 |
| Fourgon blindé | −0,08 | −1,15 | −1,86 à 6,22 | −1,86 à 3,11 |
| Locomobile | −1,08 | −1,38 | −2,13 à 2,66 | sans changement |
| Moto | −0,66 | −1,22 | −1,38 à 1,89 | sans changement |
| Traîneau | −0,60 (−1,12 avant le timon long) | −1,00 | −2,13 à 4,81 | −2,13 à 2,32 |

**Les bêtes attelées en virage.** Une bête attelée tourne autour du pivot du véhicule, pas autour d'elle-même : quand le
véhicule tourne, le sol file de côté sous ses pieds posés. Depuis la 1.51, ce bras valait toujours 0 dans
`MontureEntity.gaitTick` (la position de la bête était lue dans le mauvais sens). Ses pieds tournaient donc autour de son
centre et glissaient de côté de tout le virage. En 1.54.0, `MontureMotion.animalTurnPivot` donne la distance entre la
première bête et le pivot du véhicule : 3,88 blocs pour la charrette, 3,94 pour le chariot marchand, 4,75 pour le
traîneau, 5,20 pour la diligence, 5,35 pour le chariot bâché, 5,60 pour le chariot grue et 6,25 pour le fourgon.

Avec tout ce bras, au pas et la barre à fond, une bête marche presque en crabe. Ses pas se croisaient et elle trottinait à
près de sept foulées par seconde. Deux fonctions pures de `MontureAllure` la bornent :

- `turnStride` raccourcit la foulée : en travers, un pied posé balaie au plus `SIDE_STEP` (0,75) fois l'écart entre ses
  pieds gauche et droit ;
- `turnGait` garde la cadence sous `TURN_CADENCE` (1,6) fois la plus vive de sa taille, et jamais sous celle qu'elle aurait
  sans pivot. Au-delà, le pivot que suivent ses pieds se rapproche d'elle juste assez, et le reste glisse un peu de côté.

La phase (l'entité) et la pose (le rendu) passent par le même `turnGait`. Sans pivot, pour une monture montée, rien ne
change. Mesures sur les sept attelages, au banc d'essai, après 4 s de virage établi, la barre à fond (ce qui glisse
encore de côté, en blocs par seconde) :

| Allure | Avant (pivot 0) | 1.54.0 |
|---|---|---|
| Sur place | 1,9 à 2,6 | 0 à 0,5 |
| Demi-pas | 2,7 à 3,7 | 0 à 1,8 |
| Pas | 5,5 à 7,5 | 2,9 à 5,7 |
| Double du pas | 5,5 à 7,5 | 0 à 4,2 |

Les pieds posés suivent le sol : ils glissent de 5,3 % au plus sur place et de 2,9 % au plus en marche. L'écart entre les
pieds gauche et droit ne tombe jamais sous le quart de l'écart au repos. La cadence reste sous 4 foulées par seconde, la
foulée entre 0,72 et 1 fois la normale, et aucun os ne sort de ses bornes. `MontureAtteleVirageTest` (JUnit) le vérifie.

**Le rayon des roues.** Jusqu'en 1.53.4, `MontureModelInfo` lisait le rayon d'une roue comme la moitié de la hauteur de
ses cubes non tournés. Sur une jante faite de segments tournés, seul le segment du haut est droit, et le bas était donné par
les rayons (les barres du moyeu à la jante) : la locomobile, la moto, le chariot marchand et le chariot à voile lisaient
0,5 à 0,85 px de moins que la roue dessinée, et leurs roues tournaient 7 à 12 % trop vite pour leur avance. En 1.54.0, le
rayon est la hauteur du pivot de la roue au-dessus de son point le plus bas. Les cubes y sont tournés comme le rendu les
dessine : leur rotation, celle de la roue et des groupes qu'elle porte, leur `inflate`. C'est ce qui touche le sol au repos :
le bord de la jante, ou ses crampons s'ils dépassent dessous (des boulons sur le flanc ne comptent pas). Le serveur le lit
une fois, au chargement du modèle. En pixels du modèle, avant / arrière :

| Véhicule | 1.53.4 | 1.54.0 |
|---|---|---|
| Chariot bâché | 8,96 / 8,96 | sans changement |
| Chariot grue | 8,00 / 8,00 | sans changement |
| Chariot marchand | 6,40 / 8,28 | 7,01 / 9,01 |
| Chariot à voile | 4,52 / 8,84 | 5,01 / 9,52 |
| Charrette (un essieu) | 9,60 | sans changement |
| Diligence | 7,20 / 7,20 | sans changement |
| Fourgon blindé | 8,00 / 8,00 | sans changement |
| Locomobile | 8,40 / 11,22 | 9,01 / 12,02 |
| Moto | 7,66 / 7,16 | 8,51 / 8,01 |
| Traîneau | pas de roue | — |

`MontureRayonRoueTest` (JUnit) compare chaque rayon lu au bord bas de la roue que dessine le rendu (`BbModel`), au quart de
pixel (ils sont égaux au millième). Il vérifie aussi que chaque roue est posée sur le sol au repos : le cercle que
`MontureRoues` pose sur le relief (son moyeu à un rayon du sol) est donc la roue dessinée. Il essaie enfin des roues faites
à la main : une jante sans segment droit, des crampons, des boulons, un `inflate`, des groupes tournés sur les trois axes.
Au banc, sur une marche, une dalle et un escalier, la vraie roue de ces quatre véhicules entrait au pire de 0,59 à 1,04 px
dans le sol selon le véhicule. Elle n'y entre plus que de 0,31 à 0,46 px, comme celle des autres (0,34 à 0,40 px).

**Les roues du modèle de secours.** Une roue de `MontureFallbackModel` est deux carrés croisés à 45° : une étoile à huit
pointes, toutes à un rayon du moyeu. Celle du bas touche le sol sans y entrer, et le rayon lu par `MontureModelInfo` est
bien la hauteur du moyeu. Avant la 1.54.0, les demi-côtés valaient r·cos 22,5° : la pointe du carré tourné entrait de
0,31·r dans le sol, et le commentaire parlait à tort d'un octogone. `MontureRayonRoueTest` le vérifie sur trois modèles de
secours (moto, autonome à vapeur, attelé), au centième de pixel.

**Limites (1.54.0).** Personne n'a rien vu en jeu. Ces fichiers ne se compilent qu'en intégration : le tick de l'effort
et le pivot des bêtes attelées (`MontureEntity`), son branchement et celui du sol de la tête dans le rendu (`MontureRenderer`), les particules
(`MontureClientFx`) et le gué (`MontureVieClient`). L'effort ne connaît que la pente de la route, pas la charge réelle des
coffres. Le pivot et la boîte sont vérifiés par `MonturePivotTest` et `MontureEssieuTest` (JUnit) : le pivot ne bouge pas
quand on allonge les brancards, il est sur l'essieu, et le rendu tourne autour du même pivot que le serveur. En jeu, un
attelage qui tourne sur place balaie maintenant plus large autour de son essieu arrière, et ses bêtes en font le tour à
pied : personne ne l'a vu.

## Les choses pendues se balancent (1.54.0) : les os `swing_<n>`

Le principe « Zelda » : ce qui pend se balance. Une lanterne, la caisse de la grue, un seau, une sacoche part en arrière
quand le véhicule accélère, en avant quand il freine, vers l'extérieur dans un virage. Les cahots du relief et le tangage
de la caisse la secouent, puis elle revient d'aplomb, amortie. Tout est côté client (`client/model/MontureBalancier`, Java
pur, avancé par `MontureRig.advance` à chaque image), sans rien sur le réseau ni sur le serveur. **Un modèle sans os
`swing_*` ne change pas** : ses `chain_*` et sa `crate` gardent leur balancement d'avant ; ses `lantern_*` ne font plus que
frémir depuis la 1.54.2 (voir plus bas). Depuis la 1.54.1
(V2f), deux modèles en ont : le chariot marchand (sa lanterne avant) et le traîneau mécanique (les quatre glands de sa
housse) ; `MontureBalancierTest` vérifie que chaque os `swing_*` des vingt modèles suit le contrat ci-dessous.

### Le contrat (V1, V2, animaux)

| | |
|---|---|
| **Nom** | `swing_<n>`, n de 0 à 15, un numéro différent par os. Un os sans numéro valide, ou au numéro déjà pris, prend le premier libre ; au-delà de seize, les suivants restent immobiles. |
| **Pivot** | Au point d'attache : le crochet, l'anneau, le haut de la corde. |
| **Cubes** | Tous **sous** le pivot, enfants compris. La longueur du pendule est la hauteur du pivot au-dessus du milieu des sommets de ses cubes, bornée de 1 px à 2 blocs, à l'échelle de la fiche. Plus long, plus lent : 3 px battent en 0,9 s, 5 px en 1,1 s, 16 px en 2 s. |
| **Parent** | Dans `body` : il compense l'assiette de la caisse (son tangage, son roulis, son ressort) et pend d'aplomb quand elle penche. Ailleurs dans `root` : il compense celle du châssis sur le sol. Sous un os animé (la tête ou le cou d'un animal, `crane`, `crane_arm`), il compense aussi sa rotation depuis la 1.54.1 : le bas garde la direction du pendule, et la pièce tourne en lacet avec la tête, comme une lanterne sur son crochet. Le cône vaut par rapport au parent : quand la tête baisse le nez de 15°, il reste 10° de balancement vers l'avant. |
| **Rotation propre** | Aucune sur l'os `swing_*` lui-même : le socle ajoute ses angles (x, 0, z) à ceux de l'os. Une rotation va sur un groupe parent. |
| **Axes** | Rotation sur X (avant-arrière : positif, le bas part vers l'avant) et sur Z (côté : positif, le bas part vers la droite). Rien sur Y, ni en translation. |
| **Bornes** | L'inclinaison totale par rapport au porteur reste dans un **cône de 25°** (`SWING_MAX`) autour de sa verticale : linéaire jusqu'à 15°, puis elle approche 25° en douceur sans l'atteindre. Le dégagement est donc à vérifier dans tout ce cône, en diagonale comprise, pas seulement à ±25° sur chaque axe seul. |
| **Au repos** | La pose du modèle est la pièce pendue d'aplomb, sur sol plat : l'os ne tourne pas. Dessinez la pièce verticale. Sur une pente de 10°, l'os tourne de 10° pour rester d'aplomb : c'est dans le cône. |
| **Contenu** | Une `lantern_*`, une `chain_*` ou la `crate` dans un `swing_*` ne bougent plus d'elles-mêmes : le pendule les porte. Un `glow_*` dedans pulse toujours. |

**Ajouter ces os sans rien déplacer.** Les `lantern_<n>` actuelles ont déjà leur pivot au crochet, et la caisse de la grue
(`crate`) au haut de sa corde. Deux façons, au choix :

- renommer `lantern_<n>` en `swing_<m>` (même pivot, mêmes cubes, le verre `glow_<n>` reste dedans) ;
- ou l'envelopper : un groupe `swing_<m>` dont l'origine est le pivot de la lanterne, la lanterne dedans.

Une pièce pendue qui n'est aujourd'hui que des cubes de `body` (un fanal sur sa chaîne, des sacs, un seau) passe dans un
nouveau groupe `swing_<m>`, l'origine au crochet : dans Blockbench, ranger des cubes dans un groupe ne les déplace pas. Les
festons `chain_*` (le pivot au milieu, les deux bouts tenus) ne sont pas des pendules : ils restent `chain_*`.

### La physique (`MontureBalancier`)

Un pendule simple sur deux axes, dans le monde : θ'' = −(g/L)·sin θ − (a/L)·cos θ − 2ζω₀·θ', où a est l'accélération de
son point d'attache et ω₀ = √(g/L).

- **g** = 9,81 blocs/s² : un balancement lent et lisible.
- **ζ** = 0,12 : chaque battement fait à peu près la moitié du précédent, trois ou quatre battements avant l'arrêt.
- **Ce qui le mène** :
  - l'accélération et le freinage de la monture ;
  - le virage (vitesse × vitesse de lacet, vers l'extérieur) ;
  - les cahots : la vitesse du point d'attache quand la caisse tangue, roule ou monte, telle que `MontureRoues` la pose
    sur le relief, pour moitié (la caisse et l'attache amortissent l'autre). Un saut de la pose en une image compte au plus pour 15° ou
    un demi-bloc : il secoue sans lancer le pendule au loin.
  - Un animal : le tangage et le roulis de son corps.
- **Stabilité** :
  - des sous-pas de 1/240 s : le même mouvement à 5 et à 240 images par seconde ;
  - une butée à 80° dans le monde : il ne fait jamais le tour ;
  - après plus de 0,25 s sans image (une pause, une monture qui revient en vue), il repart du repos, sous l'accélération
    du moment.
- **Un seul réglage de l'ensemble** (1.54.1) : `FORCE` multiplie tout ce qui mène les pendules (l'accélération, le
  virage, les cahots). À 1, rien ne change ; à 0,5, ils balancent deux fois moins, et pendent toujours d'aplomb quand ce
  qui les porte penche. `AMORTI` et `CAHOTS` restent tels quels en attendant le jeu.
- **La voile** (`sail`, déjà au contrat) mène un pendule de 0,5 bloc sur le châssis. Dans un virage, elle prend en lacet
  la moitié de son angle de côté, au plus 8°, vers l'extérieur, puis elle revient. Elle se gonfle avec la vitesse et le
  vent et faseye à l'arrêt, comme avant. C'est le seul changement visible sur un modèle actuel (le chariot à voile).

**Au banc** (lanternes et caisse de grue renommées en `swing_*`, hors du dépôt, sur cinq vrais véhicules, à 144 et à
30 images par seconde) :

- au démarrage, les pendules partent de 12 à 14° en arrière ;
- un escalier gravi, un freinage fort (4,8 blocs/s²) et un virage serré à 4 blocs/s les mènent en butée douce (25°) ;
- à l'arrêt après le freinage, ils battent encore jusqu'à 20 à 24° puis s'amortissent.

Si c'est trop vif en jeu, `FORCE` réduit l'ensemble d'un seul nombre.

### Vérifier le dégagement (`tools/montures/swing_check.py`, 1.54.1)

Avant de renommer une pièce en `swing_*`, vérifiez qu'elle passe dans tout son cône :

```
python3 tools/montures/swing_check.py <modele.bbmodel | id> [--comme lantern_,crate] [--tous]
```

- **Ce qu'il fait** : il balaye le cône de 25° de chaque os `swing_*`, diagonales comprises. Par défaut, 24 azimuts et 5
  inclinaisons, de 5° en 5° (au moins 16 et 3). Le reste du modèle est au repos, et tous les os balancés prennent la même
  pose (ils battent à peu près ensemble). Il signale tout cube de l'os qui entre dans un cube hors de l'os, au jeu de
  0,6 px de l'outil d'attelage de V1.
- **L'attache** : ce qui touche déjà au repos n'est signalé que s'il s'enfonce de plus de 0,35 px de plus. Les cubes
  autour du pivot (l'anneau, le crochet) ne sont jamais signalés contre ce qui les porte.
- **`--comme lantern_,crate`** traite aussi ces os comme des `swing_`, sans rien écrire : pour essayer une lanterne avant
  de la renommer. `--tous` détaille la pire pose et ce qui touche au repos.
- **Ce qu'il écrit**, par os :
  - `ok` ;
  - « frôle » : dans le jeu, sans traverser ;
  - « TRAVERSE » : dès quelle inclinaison, sur les axes (le bas vers l'avant, l'arrière ou un côté : ce que contrôlaient
    les tableaux d'amplitudes) et en diagonale ;
  - puis la pire pose, le cube de l'os, le cube touché et son os, la profondeur (jeu compris).
  - Il signale aussi un os qui traverse déjà au repos, et un os `swing_*` qui a une rotation propre.
- **Code de sortie** : 1 si un os traverse.

Au banc (1.54.1), les lanternes actuelles et la caisse de la grue, essayées avec `--comme` :

| Monture | Ce qui traverse |
|---|---|
| `chariot_marchand` | `lantern_0` et `lantern_1` dès 5° (axes et diagonales) : les festons `chain_0`, `chain_1`, `chain_3` et les franges passent contre elles, et le chapeau est déjà dans un maillon au repos |
| `diligence_imperiale` | `lantern_0…3` dès 15°, **en diagonale seulement** : le socle entre dans le poteau et la paroi. Sur les axes, rien jusqu'à 25° |
| `fourgon_blinde` | `lantern_0` et `lantern_1` dès 10° **en diagonale** (25° sur les axes), dans l'angle de la caisse ; `lantern_2` à 25°, dans le cadre du guichet |
| `charrette_voyage` | `lantern_0` à 25° vers la droite seulement, de 0,06 px, dans l'équerre |
| `chariot_voile` | `lantern_0` dès 5° : son socle est déjà dans le carter au repos (1,95 px) |
| `traineau_mecanique` | `lantern_0` dès 5° : elle pend contre le mécanisme (déjà 0,22 px dedans au repos) |
| `chameau_vapeur` | `lantern_2` dès 15°, dans un engrenage (`gear_x_2`) ; `lantern_1` (à la tête) frôle seulement à 25° |
| `chariot_grue`, `chariot_bache` | rien : les lanternes voisines se frôlent dans le jeu ; la caisse de la grue passe |

**1.54.2 : les lanternes restées `lantern_*` frémissent seulement.** Celles qui pendent librement sont devenues des
`swing_*` (V2f) ; les autres sont trop près de leur caisse pour se balancer, et l'ancien balancement du rig (environ ±15°
plus une oscillation) les y faisait entrer. Une `lantern_*` hors d'un `swing_*` ne bouge plus que dans un cône de 1,2°
(`MontureRig.LANTERN_MAX`) : un frémissement à l'élan, au virage et dans les cahots. Avec `--comme lantern_<n> --max 1.2`,
aucune ne traverse. À 2°, seule celle du traîneau traverse : elle frôle le mécanisme dès 0,1° et y entre dès 1,4°.
`MontureSwingDegagementTest` le vérifie à chaque `gradle test`.

**Les tests** (`MontureBalancierTest`, JUnit) :

- au repos, il pend d'aplomb ;
- lâché, il s'amortit au bon décrément, et son énergie ne croît jamais ;
- des chocs au hasard à 240, 60, 20 et 5 images par seconde ne le sortent jamais du cône ni de la butée ;
- au freinage, il part en avant ; en accélérant, en arrière ;
- dans un virage à droite, il sort vers la gauche, la voile aussi ;
- les cahots le secouent, puis il revient d'aplomb ;
- à entrées égales, le même mouvement à 5 et à 240 images par seconde (à 0,5° près) ;
- un `swing_0` sur un vrai `MontureRig` (sa lanterne ne bouge plus d'elle-même) ;
- 1.54.1 (V2f) : chaque os `swing_*` des vingt modèles suit le contrat ;
- 1.54.1 : sous une tête qui hoche, tourne et penche, l'angle rendu par rapport à la tête donne exactement la direction
  voulue (2 000 tirages au hasard) ;
- 1.54.1 : sur un animal fait à la main, une lanterne au museau garde sa direction à 0,05° près quand la tête bouge de 9°
  (sans la compensation, elle la suivrait de 10°).

**Limites.** Personne ne l'a vu en jeu. Rien de nouveau ne se compile seulement en intégration : `MontureBalancier` et
`MontureRig` sont dans `client/model`, compilés et testés par JUnit. Le rendu (`MontureRenderer`, inchangé) appelait déjà
`MontureRig.advance` à chaque image, pour le véhicule et pour chaque animal.

Sous un os animé, seule la direction est compensée : le hochement de la tête ne lance pas le pendule, car le point
d'attache qui bouge avec elle n'est pas compté. `swing_check.py` balance l'os avec le reste du modèle au repos : une tête
qui hoche, un engrenage qui tourne ou une grue qui pivote ne sont pas balayés.

## Garde-fous JUnit des modèles (1.54.1)

Les outils Python ne tournent qu'à la main ; ces deux tests refont leurs mesures à chaque `gradle test`, pour qu'un défaut
corrigé ne revienne pas en silence. Le Java fait foi ; les outils restent pour les équipes, et disent la même chose.

- **`MontureMachoireTest`** : les critères de `tools/montures/jaw_check.py` (équipe A2), pour chaque monture qui a un os
  `jaw` sous `head`. Ouverture de 0 à 25° de 5 en 5 (rotation négative en x, comme `MontureRig`), silhouettes de profil et
  de trois-quarts (± 30°) au dixième de pixel. Charnière : dans l'arrière de la mâchoire (15 % de sa longueur, 1,5 px au
  moins), pas plus de 0,2 px de jour sous la tête. Bouche fermée, de profil : pas plus de 0,2 px de jour. Les 7 animaux à
  mâchoire de la 1.54.1 passent, et le test vérifie qu'il les trouve tous. Trois têtes faites à la main prouvent qu'il voit
  une mâchoire bien accrochée, une mâchoire détachée de 1 px et une mâchoire qui tourne loin de sa charnière. Sur les
  modèles d'avant les correctifs, il donne au dixième près les mêmes jours que l'outil.
- **`MontureSwingDegagementTest`** : le balayage de `swing_check.py` (`MontureVolumes.balance`), mêmes réglages.
  - La règle dure : aucun os `swing_*` d'une monture ne doit traverser ni être déjà dedans au repos ; « frôler » dans le
    jeu est permis. Depuis la 1.54.2, elle s'applique au chariot marchand et au traîneau.
  - 1.54.2 : aucune `lantern_*` restée lanterne ne traverse dans le cône de son frémissement (1,2°).
  - La comparaison à l'outil se fait sur trois lanternes faites à la main, figées dans le test. En 1.54.1, elle portait
    sur les lanternes des montures, liée à l'empreinte de chaque modèle : chaque retouche la faisait sauter. En 1.54.2,
    le Java et l'outil ont encore donné os par os les mêmes résultats sur les vingt modèles, à 25° et à 1,2°.

## La fumée du pilote, la vie de la gueule (1.54.2)

### La fumée ne passe plus devant la caméra du pilote

En marche, la fumée et la vapeur traînent derrière la monture : elles ne suivent que la moitié de sa vitesse, puis
ralentissent. Elles allaient donc vers la caméra de pilotage, qui suit derrière (le loup et le fourgon blindé surtout).
**La caméra n'est pas touchée** : ni sa hauteur, ni sa distance, ni la souris, ni le cadrage.

Chez le joueur qui pilote, et seulement chez lui, chaque particule est suivie sur toute sa vie avant de naître
(`core/monture/MontureFumeeVue`, Java pur), l'œil avançant avec la monture. Le rayon gardé libre autour de l'œil vaut
0,35 fois sa distance au point visé, entre 1,5 et 4 blocs. Si la particule y passe, elle part autrement :

1. portée par la monture (sa vitesse en avant) et montant 1,8 fois plus vite (1,3 avant 1.54.10) : elle reste au-dessus
   de la cheminée au lieu de traîner ;
2. sinon, poussée en plus sur le côté où elle est déjà ; depuis 1.54.10, puis à l'opposé de l'œil, puis entre les deux,
   mais jamais au point de coucher le panache (voir plus bas) ;
3. depuis 1.54.13 (R18), sinon, les deux mêmes essais en montant 2,6 fois plus vite ;
4. sinon, elle ne naît pas.

Les autres joueurs et les passagers voient la fumée comme avant, et le pilote aussi à l'arrêt : elle monte droit, loin de
lui. Cela vaut pour la cheminée (`MontureClientFx`) et pour les jets de vapeur à l'élan et à l'éperon (`MontureVieClient`),
et pour les dix montures qui fument : `chameau_vapeur`, `chariot_grue`, `fourgon_blinde`, `locomobile`, `loup_vapeur`,
`moto_vapeur`, `sanglier_mecanique`, `smilodon_vapeur`, `tortue_mecanique`, `triceratops_mecanique`.

`MontureFumeeVueTest` (JUnit) place la caméra comme le cadrage de chaque fiche la place (réglages par défaut). Il fait
naître la fumée comme le jeu, à l'arrêt, au pas, entre les deux et à la course. Il vérifie que :

- sans la correction, la fumée du loup et du fourgon passe tout près de l'œil (le défaut est reproduit) ;
- avec elle, aucune particule n'entre dans le rayon ;
- à l'arrêt, rien ne change ;
- elle est détournée plutôt qu'effacée : au plus 5 % d'effacées depuis la 1.54.13 (avant : un quart jusqu'au pas, la
  moitié au-delà).

**Le panache monte (1.54.10, R16).** Revue A2j, sur les captures `3_mouvement` de 1.54.9 : la fumée du pilote se couchait
à environ 60° de la verticale sur le fourgon, et jusqu'au sol sur la grue. Des poussées sur le côté fixes, jusqu'à 0,2 bloc
par tick, contre une montée de 0,08 à 0,14, donnaient 55 à 68°. La poussée est maintenant une part (un tiers, deux tiers,
le tout) de la plus forte qui laisse la particule à 25° de la verticale à l'arrêt (`PENTE_ARRET`) et à 40° en marche
(`PENTE_MARCHE`), par rapport à la monture : la traîne que lui donne sa vitesse n'en fait pas partie. Une particule que cela
ne suffit pas à écarter de l'œil s'efface. En 1.54.10, à sa course, la locomobile effaçait ainsi 46 % de sa fumée chez le
pilote (28 % à mi-vitesse) ; les autres montures, moins de 5 %. C'était toute la fumée de son sifflet (`smoke_1`, au-dessus
des places), une émission sur deux : voir « La fumée vue du pilote » (1.54.13, R18). `MontureFumeeVueTest` vérifie la pente
de chaque particule détournée (moins de 30° à l'arrêt, de 45° en marche), avec la caméra de pilotage et avec des caméras
au-dessus de la cheminée, où la fumée est détournée même à l'arrêt. Non vérifié en jeu : la capture `3_mouvement` suivra.

**La vapeur près des cavaliers (1.54.11, R17).** Sur les captures `3_mouvement` de 1.54.11, la vapeur de la grue partait à
hauteur de la tête du pilote puis filait vers le bas, jusqu'au sol. La cause n'est pas la poussée : la vitesse tirée monte
toujours. C'est le nuage du jeu (`cloud`, la particule de la vapeur) : au-dessus des pieds du joueur le plus proche, à moins
de 2 blocs de lui, il descend vers eux d'un cinquième de l'écart à chaque tick. La cheminée de la grue est à 1,4–1,6 bloc des
pieds de ses cavaliers (assis, leurs pieds sont 0,6 bloc sous la selle) : sa vapeur tombait jusqu'à eux (1,3 bloc sous la
cheminée), puis traînait au ras du plateau. Le fourgon, dont la cheminée est à 2,8 blocs de ses cavaliers, n'avait rien.
Désormais, chez tout le monde, une vapeur qui passerait au-dessus des pieds d'un cavalier à moins de 2,3 blocs
(`MontureFumeeVue.attiree`) part en fumée blanche (`white_smoke`), qui monte d'elle-même et qu'aucun joueur n'attire. Chez le
pilote, elle est écartée de son œil avec le mouvement de la fumée blanche (`MontureFumeeVue.lancer`). Les jets de vapeur
(`MontureVieClient`) suivent la même règle. Montées, les montures dont la cheminée est sur le dos de l'animal (chameau, loup,
moto, sanglier, smilodon, tortue, tricératops) et la grue fument donc en fumée blanche, plus fine que le nuage ; le fourgon
garde le nuage, et rien ne change sans cavalier. `MontureFumeeVueTest` refait le vol de chaque particule comme le jeu (le
nuage attiré par les pieds des cavaliers, la fumée blanche qui monte) : sur la grue, au pas et à sa course, vue par son pilote
et par un passant, plus rien ne descend sous la cheminée (avant : 1,3 bloc), le panache reste à moins de 7° de la verticale
sur le côté, la caméra du pilote reste dégagée. À la première personne, la cheminée est à 1,05 bloc de l'œil du pilote :
rien n'y naît. Sur toutes les montures qui fument, rien ne descend vers les cavaliers. Non vérifié en jeu.

**La fumée vue du pilote (1.54.13, R18).** Le chiffre de 46 % ci-dessus date de la 1.54.10. La fumée grise du sifflet de
la locomobile (`smoke_1`, 3,6 blocs de haut, au-dessus des places) naissait à 6 blocs devant l'œil et 2,3 blocs plus bas.
À sa course, l'œil, qui suit à 0,4 bloc par tick, la rattrapait au bout de 23 ticks, quand elle n'était montée que de
1,9 bloc (0,4 bloc sous l'œil). Ni la montée de 1,8 ni la poussée bornée à 40° ne l'écartaient de 3 blocs : toute la
fumée du sifflet s'effaçait, soit une émission sur deux. En 1.54.12, la revue V2l a retiré `smoke_1` et passé la
locomobile en vapeur. Avec la caméra par défaut, son pilote voit désormais toute sa fumée, comme celui de la grue et du
fourgon, à l'arrêt, au pas et à la course.

Il restait une faille ailleurs dans la plage de la caméra (molette, souris). `MontureFumeeVueTest` essaie maintenant
901 caméras par monture : la molette cran par cran entre les bornes du cadrage, l'élévation de −8 à 85°, l'orbite de
derrière à devant. Avant, sept d'entre elles ne laissaient rien voir au pilote de la locomobile, entre mi-vitesse et sa
course : la molette reculée d'un à six crans, avec une élévation de 22 à 40°. Le loup et la moto avaient la même faille,
à 0 % ; le fourgon et le smilodon, des caméras à 40–55 %.

Prenons la locomobile à sa course, la caméra reculée de trois crans : l'œil est à 12,1 blocs du point visé, le rayon vaut
4 blocs. L'œil rattrape la vapeur au bout de 40 à 53 ticks :

- telle quelle, elle passe 1,1 bloc sous l'œil ;
- portée et montant 1,8 fois plus vite, 1,1 bloc au-dessus ;
- poussée en plus sur le côté autant que le permet la pente de 40°, elle passe encore à 3,8 blocs.

Désormais, ces mêmes essais sont refaits en montant 2,6 fois plus vite (`MontureFumeeVue.MONTEES`). Rien ne change pour une
particule que la montée de 1,8 suffisait à écarter. Les autres passent à plus de 4 blocs de l'œil ; la pente reste sous
40°. La vapeur ainsi détournée monte jusqu'à 0,29 bloc par tick (0,46 pour un jet), soit 6,7 blocs sur sa vie (10,7 pour
un jet). En marche, chaque caméra de la plage garde au moins 90 % de la fumée, et en pratique toute.

À l'arrêt, une caméra tout près et au-dessus de la cheminée (molette rentrée à fond, vue de haut, vers 70°) en perd encore
sur la locomobile, le loup et le chameau : 1 à 8 caméras sur 900. La cheminée de la grue reste à 1,05 bloc de l'œil
de son pilote à la première personne : rien n'y naît, comme depuis R17. `MontureFumeeVueTest` vérifie qu'aucune particule
n'entre dans l'œil, sur toute la plage et à toute vitesse. Il reproduit aussi le défaut : la locomobile, caméra reculée de
trois crans, ne laissait rien voir à son pilote. Non vérifié en jeu.

**La vapeur blanche et le panache du fourgon (R21).** Deux défauts des captures `3_mouvement` de 1.54.14 (revues A2k et
V2m).

*La fumée blanche presque invisible.* Depuis R17, la vapeur qui passerait près des pieds d'un cavalier part en fumée
blanche, un flocon par nuage. Mais la fumée blanche du jeu (`white_smoke`) est 2,5 fois plus petite que le nuage (`cloud`)
et vit moitié moins longtemps : un flocon couvre environ 0,08 nuage. En marche, il ne restait de la vapeur de la grue que
84 px blancs, contre 993 avant R17. Sur les six animaux montés, ce n'étaient que 2 à 16 flocons de 3 à 6 px par image :
le chameau sort 2 936 px de nuage à pied, et 130 px une fois monté. Désormais, une vapeur qui part en fumée blanche en
lance une bouffée de 10 flocons (`MontureFumeeVue.BLANCHES`, `MontureFumeeVue.bouffee`), à ±0,12 bloc les uns des autres.
Chaque flocon passe par les mêmes essais que le premier chez le pilote : on écarte de son œil ce qui y passerait, et on
efface ce qu'on ne peut pas écarter. La bouffée couvre environ 0,8 nuage, en marche, au pas et à la course, chez le pilote
comme chez un passant : c'est une présence comparable au nuage, sans être plus dense que lui. C'est le cas de la grue et
des sept animaux à cheminée (chameau, loup, moto, sanglier, smilodon, tortue, tricératops). Le fourgon et la locomobile
gardent leur nuage. Le nombre de particules monte d'autant : au réglage par défaut (16 par seconde), une monture à sa course
lance environ 160 flocons par seconde, et il y en a environ 130 en vol à la fois, contre une trentaine de nuages.
`MontureFumeeVueTest` vérifie la couverture (au moins 0,6 nuage, au plus 1), que rien n'entre dans l'œil et que rien ne
descend.

*Le panache couché du fourgon.* Vue du pilote, la vapeur du fourgon à sa course penchait d'environ 45° à l'écran. Ce n'était
pas la traîne : la première poussée qui suffisait à écarter la vapeur de l'œil était un tiers de celle que permettaient
40°, et la perspective de la caméra, qui regarde d'en haut, la couchait davantage. Abaisser `PENTE_MARCHE` de 40 à 25 ou 30°
redressait le panache, mais cassait la plage de R18 :

| `PENTE_MARCHE` | penche à l'écran (fourgon à sa course, caméra par défaut) | caméras de la plage sous 90 % |
| --- | --- | --- |
| 40° (R18) | 46° | aucune |
| 30° | 12° | locomobile (8, jusqu'à 0 %), moto (5), loup (3), smilodon (1) |
| 25° | 10° | 6 montures (24 caméras sur la locomobile) |

En marche, la poussée est désormais d'abord bornée à 30° (`MontureFumeeVue.PENTE_DOUCE`) : la vapeur est portée, puis
poussée sur le côté, puis l'on refait les deux essais en montant plus vite. La pente de 40° ne sert qu'en dernier recours.
Rien n'est effacé de plus qu'en R18 : les essais à 40° restent tous possibles. Sur le fourgon à sa course, le panache ne
penche plus que de 13° à l'écran en moyenne, 25° au plus pour une particule. Avec la caméra par défaut, aucune monture n'a
besoin des 40°. Sur les 901 caméras de chaque monture, toutes gardent au moins 90 % de la fumée en marche (en pratique
100 %). D'autres montures penchent encore de 30 à 43° à l'écran à leur course (avant : 35 à 48°) : le chameau, la
locomobile, le loup, le sanglier, le smilodon et le tricératops. Ce n'est plus la poussée, puisque les particules détournées
y montent à 30° au plus : c'est sans doute la traîne et la perspective, que je n'ai pas étudiées. La revue ne les a pas
relevées. `MontureFumeeVueTest` vérifie la pente
douce avec la caméra par défaut, et le panache du fourgon à l'écran. Non vérifié en jeu.

*Les six panaches couchés (V2o).* Ces 30 à 43° venaient encore de la poussée : la traîne et la perspective ne couchent
rien d'elles-mêmes, elles grossissent ce que la poussée penche. La mesure reprend la pente à l'écran de
`MontureFumeeVueTest#ecran` (caméra par défaut, 300 particules, le chemin de chacune de 10 à 30 ticks, vu de la caméra qui
avance avec la monture) et coupe un effet à la fois : sans la poussée (la vapeur détournée garde la portée), sans la
traîne (elle ne recule plus par rapport à la monture), sans la perspective (projection à profondeur fixe). À leur course :

| monture | vitesse / montée (bloc par tick) | recul par bloc de montée | poussée de côté | à l'écran | sans poussée | sans traîne | sans perspective | la poussée seule |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| chameau | 0,375 / 0,198 | 0,66 | 25° | 43° | 5° | 29° | 33° | 26° |
| locomobile | 0,400 / 0,198 | 0,88 | 30° | 36° | 2° | 30° | 44° | 32° |
| loup | 0,500 / 0,205 | 0,76 | 21° | 34° | 2° | 23° | 31° | 22° |
| sanglier | 0,400 / 0,198 | 0,71 | 17° | 39° | 11° | 21° | 24° | 18° |
| smilodon | 0,500 / 0,198 | 0,88 | 17° | 40° | 10° | 21° | 26° | 18° |
| tricératops | 0,300 / 0,198 | 0,53 | 17° | 30° | 5° | 21° | 22° | 18° |
| fourgon (R21) | 0,225 / 0,241 | 0,12 | 11° | 13° | 1° | 11° | 13° | 12° |

Le recul et la poussée de côté sont pris au 20e tick, par rapport à la monture : ce qu'elle a reculé et ce qu'elle s'est
écartée de côté, pour un bloc de montée (la poussée en degrés depuis la verticale). « La poussée seule » est la pente à
l'écran sans traîne ni perspective. À leur course, l'œil rattrapait la vapeur portée en montant 1,8 fois plus vite ; le
premier essai qui l'en écartait était une poussée sur le côté, de 17 à 30°, essayée avant la montée de 2,6 sans poussée.
Seule, elle donne 18 à 32° à l'écran. La vapeur, plus lente que la monture, revient vers la caméra qui la suit (la traîne :
0,5 à 0,9 bloc en arrière par bloc de montée), ce qui mange la hauteur qu'elle prend à l'écran ; la perspective écarte du
milieu de l'image ce qui s'approche de la caméra, d'autant plus que la cheminée est sur le côté (sanglier et smilodon, à
0,5 et 0,64 bloc de l'axe : 18° de poussée en font 39 et 40). Sans la poussée, la traîne et la perspective seules
penchent ces panaches de 2 à 11°.

L'ordre des essais va maintenant de ce qui penche le moins à l'écran à ce qui penche le plus
(`MontureFumeeVue#tir`) : la portée aux deux montées sans poussée (1,8 puis 2,6), puis les poussées direction par
direction, chacune à chaque montée : à l'opposé de l'œil d'abord (le long de la visée : la particule s'éloigne de l'œil sans
pencher à l'écran), puis entre les deux, le côté en dernier ; en marche, à 30° puis à 40°, comme en R21. Les essais restent
les mêmes, seul leur ordre change : rien n'est effacé de plus, rien n'entre dans l'œil, les poussées restent bornées.
`MONTEES` ne change pas, ni les os `smoke_*`, ni la caméra, ni l'émission de `MontureClientFx`. Avec la caméra par défaut,
les six montent désormais à 2,6 sans poussée à leur course. Pente à l'écran, en moyenne / au plus pour une particule :

| monture | au pas | à mi-vitesse | à la course | traîne à la course (avant → après) |
| --- | --- | --- | --- | --- |
| chameau | 3 / 7° | 3 / 6° (29 / 30° avant) | 4 / 6° (43 / 43°) | 33 → 25° |
| locomobile | 1 / 3° | 1 / 3° | 1 / 2° (36 / 36°) | 40 → 31° |
| loup | 2 / 5° | 2 / 4° (33 / 42°) | 1 / 4° (34 / 46°) | 32 → 27° |
| sanglier | 5 / 10° | 6 / 9° (31 / 34°) | 7 / 11° (39 / 40°) | 34 → 27° |
| smilodon | 5 / 9° | 5 / 9° (34 / 35°) | 6 / 10° (40 / 49°) | 39 → 30° |
| tricératops | 12 / 24° | 4 / 8° | 4 / 7° (30 / 31°) | 27 → 21° |
| fourgon | 5 / 11° | 2 / 4° | 1 / 3° (13 / 25°) | 7 → −3° |

La traîne est la pente moyenne du chemin vu de côté, par rapport à la monture (degrés depuis la verticale, positive : en
arrière), sur les mêmes ticks. Elle reste de 21 à 31° à la course : le panache monte et traîne encore. Le tricératops au
pas (12 / 24°) n'est pas détourné : c'est sa traîne et la perspective, ses deux cheminées étant à 0,64 bloc de l'axe. Le
fourgon à sa course est poussé à l'opposé de l'œil, donc vers l'avant : sa vapeur monte d'abord un peu devant la cheminée
(0,6 bloc au plus, vers le 10e tick), revient à son aplomb vers le 23e tick, puis traîne (en R21, une partie allait déjà
0,6 bloc devant, revenue vers le 13e tick en moyenne). La moto au pas passe de 26 /
64° à 10 / 17° ; la grue et la tortue ne changent pas (16 et 19° au plus). Sur les 901 caméras de chaque monture, toutes
gardent 100 % de la fumée en marche, et rien n'entre dans l'œil. `MontureFumeeVueTest#lesSixPanachesMontentALEcran`
vérifie 15° en moyenne et 25° au plus pour les six et le fourgon, aux trois vitesses, et une traîne d'au moins 10° à la
course pour les six. Chez le pilote, la vapeur des six à leur course monte donc 2,6 fois plus vite qu'émise au lieu de 1,8,
environ 1,4 fois plus haut (le chameau : 6,7 blocs au-dessus de la cheminée au 32e tick, au lieu de 5,1) ; les autres
joueurs la voient comme avant. Non vérifié en jeu.

### La vie de la gueule

Les sept animaux à mâchoire (`chameau_vapeur`, `coureur_vapeur`, `loup_vapeur`, `raptor_mecanique`, `smilodon_vapeur`,
`tortue_mecanique`, `triceratops_mecanique`) ont une charnière propre et un intérieur sombre. Leur gueule vit un peu plus,
selon le principe « Zelda ». C'est fait dans `client/model/MontureGueule`, appelé par `MontureRig`. La mâchoire reste entre
0 et 25° d'ouverture : c'est ce que vérifie `MontureMachoireTest`.

- **Le loup et le smilodon halètent** après une course (l'essoufflement des allures, qui retombe en un quart de minute)
  ou par forte chaleur : la bouche entrouverte de 3,5 à 8,5°, à 2,4 coups par seconde. La chaleur est lue dans le biome
  toutes les deux secondes, chez le client : 0 jusqu'à la jungle (0,95), 1 dans le désert, la savane, les badlands et le
  Nether (2).
- **Tous bâillent, rarement**, après 12 secondes d'arrêt avec la vie au repos : environ une fois toutes les deux minutes,
  pendant 3,2 secondes. La gueule s'ouvre de 22°, la tête se relève et les oreilles se couchent ; le geste du moment est
  suspendu.
- **Le raptor claque des mâchoires**, deux coups secs dans la première demi-seconde, au début d'une frayeur ou d'un
  écart. Une monture ne prend pas de coups (elle est invulnérable) : l'explosion, le feu et la foudre en tiennent lieu. Le
  coureur, de la même allure d'oiseau, ne le fait pas.
- **Le tricératops et la tortue mâchent plus lentement**, à 0,4 fois la cadence des autres, en mangeant comme en
  broutant.
- Rien de nouveau pour les animaux sans os `jaw`, ni pour les véhicules.

Rien ne va au serveur ni sur le réseau. Ces gestes viennent du temps, du repos, de l'âge de la réaction et de la chaleur
lue chez le client. `MontureGueuleTest` (JUnit) les vérifie sur les vrais modèles :

- qui halète, après la course ou dans la chaleur, puis reprend son souffle ;
- le bâillement : rare, sans à-coup, jamais en mouvement ;
- les deux claquements du raptor ;
- la cadence lente du tricératops et de la tortue ;
- la mâchoire entre 0 et 25° dans tous les cas ;
- les animaux sans mâchoire inchangés au bit près.

### Ce qui ne se compile qu'en intégration

`MontureFumeeVue`, `MontureGueule`, `MontureRig` et leurs tests sont compilés et testés localement par JUnit. Les
branchements sont dans `src/client/java` et ne se compilent qu'en intégration :

- l'œil du pilote, lu dans `MontureClientFx.vuePilote` ;
- le filtre de `MontureClientFx.smoke` et de `MontureVieClient.steam` ;
- la chaleur du biome (`MontureVieClient`).

Personne ne l'a encore vu en jeu.

## Revue du mouvement en jeu (1.54.5)

Revue des captures 1.54.2 (`3_mouvement`, `4_pilotage`, `7_relief`, solo et serveur dédié) :

| Constat | Correction |
| --- | --- |
| L'éventail de plumes du coureur, vu de dos, jeté de côté à l'arrêt comme en course (le raptor de même) : la queue d'un bipède balançait comme celle d'un cheval, plus le balancement contre ses pas, jusqu'à 72° sur la chaîne `tail`, `tail_2`, `tail_3` (17° à l'arrêt). | `MontureRig` : la queue d'un bipède balance surtout contre ses pas (`BIPEDE_QUEUE`, `BIPEDE_QUEUE_ALLURE`, `BIPEDE_QUEUE_PAS`) : 7° à l'arrêt, 25 à 34° en course, moins que le cheval (17 à 45°). `MontureAllureTest.laQueueDUnBipedeNeFouettePas`. |
| Sur le relief, les corps penchent fort : 13 à 18° sur la dalle, 25 à 30° sur la marche d'un bloc ; les attelages piquent du nez à la sortie de la dalle. | Rien : c'est le tangage qu'exigent les pattes (leur pli au genou ne prend pas davantage de la marche). Essayé : un corps plus plat, dans la limite du pli, ne change presque rien. |
| 1.54.10 (R16, revue A2j de la vue `7_relief` de 1.54.9) : l'ours qui tire la grue paraît très cabré « sur la dalle ». | Rien à changer : son tangage est borné comme celui des autres (`MontureTangageTest`). Sur la dalle seule, il suit la pente de la dalle sous ses pieds (8 px sur 33 px d'écart des pieds, 13,7°) : 14,6° au plus, 11,0° à l'allure de la grue lancée. La vue le saisit l'avant sur la marche d'un bloc, les pieds arrière dans le creux entre la dalle et la marche : 16 px sur 33, 26° de pente, 22,5° posé, 27,8° avec le tangage de l'allure. C'est moins que le cheval (32,7°) ou le chameau (36,5°) sur la même marche. Le test garde : sur la dalle, pas plus que la pente des pieds à 6° près (le pire, le loup au trot : 22,6° pour 17,7°) ; jamais plus de 30° posé, ni 38° avec l'os du corps. |
| Au bord de la marche d'un bloc, un pied posé flotte un instant (jusqu'à 8 à 12 px) ou entre dans le bord (jusqu'à 14 px), le temps de passer l'arête. | Repris ensuite (R12) : § Les pieds au bord d'une marche, la vue `10_marche`. |
| Solo et serveur dédié | Rien : mêmes poses ; seuls changent la phase des gestes au repos (propre à chaque monture) et, sur le dédié, un message de Minecraft en haut à droite de la première capture de pilotage. |

## Les pieds au bord d'une marche (1.54.5)

Au passage de l'arête d'une marche d'un bloc, un pied posé flottait (jusqu'à 18 px) ou entrait dans le bloc (jusqu'à
17 px). `MontureMarcheTest` le reproduit avec le sol de 1.52 : un palier d'un bloc, sur lequel la monture monte puis dont
elle redescend, les dix animaux au pas et au trot, chaque image dans l'ordre du rendu (la distance, la mesure du sol, puis
les pieds). Pour chaque pied posé, à chaque image, on prend le plus bas de sa pince, de son appui et de son talon par rapport
au sol qui est sous lui. Dans le bloc, la profondeur est la plus courte sortie, par le haut ou par la face de la marche :
une pince qui touche la contremarche d'un pixel n'est pas enfoncée d'un bloc.

Ce qui faisait flotter ou entrer le pied, et ce qui change (`MontureAllure`, côté client seulement) :

- **Le sol était mesuré trop loin.** Sous un pied posé, le sol était mesuré là où le pied était à l'image d'avant, alors que
  la monture avait avancé entre-temps. Une pince près du bord passait donc sur la marche une image trop tôt, et le pied
  montait de 16 px. Il est maintenant mesuré là où il est (`measure` retire le chemin fait depuis la dernière pose).
- **Le pied se posait à cheval sur l'arête.** Un pied levé qui allait se poser à cheval ne prenait, par le lissage, qu'une
  partie du pas de côté. Il se pose maintenant tout entier d'un côté, à 0,1 bloc du bord au moins (`BORD_MARGE`, 0,03
  avant).
- **Le sol suivait en retard.** Un pied posé ailleurs que prévu gardait quelques images le sol lissé de l'endroit prévu. Un
  saut de plus de 0,3 bloc sous un pied posé est maintenant pris aussitôt (`SAUT_SOL`).
- **La patte n'atteignait plus son pied** (le corps encore en haut ou en bas de la marche) :
  - un pied posé que sa patte manque de plus de 2,5 px (ou d'un dixième de la patte) se lève pour se poser plus loin, en
    marche, si un autre pied porte (`LEVER_PX`, `LEVER_PART`) ;
  - un pied levé dont l'endroit est hors de portée attend en l'air : trop loin pour la patte tendue, ou trop près pour la
    patte pliée à sa borne. Il attend au plus une demi-seconde, ou deux et demie s'il descend la marche et que deux autres
    pieds portent (`ATTENTE_MAX`, `ATTENTE_DESCENTE`) ;
  - chez un bipède, le pied levé n'attend pas si l'autre ne tient plus : il se pose vite ;
  - le corps monte d'autant que le genou d'un pied posé, plié à sa borne, n'a pas suffi.
- **Aucun tangage ne faisait tenir les trois pieds qui portent.** Le corps gardait alors celui du plan moyen. Il prend
  maintenant celui qui s'en approche le plus.
- **Le corps n'était plus posé quand la monture dépassait tous ses pieds.** C'est le cas quand le bord la porte encore alors
  que ses pieds sont déjà en bas, puis quand elle tombe de ce bord : toutes les pattes pendaient alors, tendues. Désormais,
  seul un saut détache le corps de ses pieds, c'est-à-dire la monture qui monte au-dessus d'eux, et jusqu'à ce qu'elle se
  repose.

Coût : aucun sondage du sol de plus (les mêmes points sous chaque pied), un calcul de portée par pied levé et un point du
pied dessiné par patte. Rien côté serveur.

Mesures (60 images par seconde, sur toute la course) : le pied posé le plus haut au-dessus du sol et le plus enfoncé dans
le bloc (px), avec la part des pieds posés à plus de 4 px au-dessus ou dedans :

| Animal | Pas, avant | Pas, après | Trot, avant | Trot, après |
| --- | --- | --- | --- | --- |
| cheval | 17,1 (3,0 %) / 6,0 (0,8 %) | 2,5 (0,0 %) / 3,0 (0,0 %) | 17,4 (3,7 %) / 7,7 (1,2 %) | 2,8 (0,0 %) / 2,1 (0,0 %) |
| sanglier | 13,8 (2,8 %) / 7,5 (0,4 %) | 5,5 (0,1 %) / 5,3 (0,2 %) | 14,0 (4,4 %) / 7,0 (1,1 %) | 2,1 (0,0 %) / 3,9 (0,0 %) |
| loup | 14,1 (4,6 %) / 5,8 (0,4 %) | 2,8 (0,0 %) / 5,7 (0,1 %) | 13,9 (8,3 %) / 6,8 (0,9 %) | 1,8 (0,0 %) / 3,1 (0,0 %) |
| smilodon | 17,9 (6,4 %) / 7,0 (0,7 %) | 5,4 (0,4 %) / 5,4 (0,2 %) | 18,1 (8,3 %) / 6,7 (1,0 %) | 4,6 (0,6 %) / 4,3 (0,3 %) |
| ours | 15,7 (2,7 %) / 16,8 (0,8 %) | 2,7 (0,0 %) / 5,5 (0,1 %) | 16,0 (6,1 %) / 9,5 (0,5 %) | 2,9 (0,0 %) / 4,7 (0,1 %) |
| tricératops | 15,1 (2,3 %) / 5,0 (0,4 %) | 2,6 (0,0 %) / 4,3 (0,0 %) | 14,8 (3,1 %) / 7,2 (1,0 %) | 2,6 (0,0 %) / 5,8 (0,5 %) |
| chameau | 15,5 (2,1 %) / 4,3 (0,4 %) | 3,8 (0,0 %) / 6,2 (0,2 %) | 15,4 (5,2 %) / 7,2 (1,1 %) | 2,2 (0,0 %) / 6,0 (1,2 %) |
| raptor | 3,6 (0,0 %) / 6,5 (1,3 %) | 3,7 (0,0 %) / 5,2 (0,1 %) | 16,0 (2,6 %) / 1,8 (0,0 %) | 2,6 (0,0 %) / 1,2 (0,0 %) |
| coureur | 15,0 (2,8 %) / 6,5 (1,0 %) | 6,0 (0,6 %) / 6,4 (0,3 %) | 9,5 (2,7 %) / 0,9 (0,0 %) | 0,4 (0,0 %) / 0,7 (0,0 %) |
| tortue | 12,5 (0,8 %) / 5,6 (0,5 %) | 4,7 (0,1 %) / 5,5 (0,1 %) | 15,2 (2,6 %) / 4,4 (0,1 %) | 5,7 (0,1 %) / 6,5 (0,2 %) |

Ce que `MontureMarcheTest` exige :

- **à 60 images par seconde :** aucun pied posé à plus de 8 px du sol, au-dessus ou dedans, et moins de 2 % des pieds
  posés à plus de 4 px ;
- **à 30 et à 144 images par seconde :** au plus 9 px (le pire mesuré est l'ours au trot à 144 images par seconde, 8 px
  dedans) ;
- **à l'arrêt, la pince d'un pied de devant au ras de l'arête :**
  - en haut, la pince au-dessus du vide, le pied reste posé sur le bord ;
  - en bas, la pince contre la contremarche, le pied reste en bas ;
  - les dix animaux restent à moins de 0,9 px du sol, pour 2 px exigés.

**Limites (1.54.5).** Il reste des écarts brefs, de 4 à 7 px pendant une à trois images, dans deux cas (repris en 1.54.8,
ci-dessous) :

- quand la monture monte la marche, un pied resté en bas, sa patte tendue à sa borne, est tiré vers la marche ;
- un pied qui se pose en haut avant que le corps soit monté entre un peu dans le bloc.

Un bipède aux pattes courtes (le coureur) ne peut pas à la fois tenir un pied en haut et un pied en bas : l'écart se partage
(6 px de chaque côté au pas). La monture qui tombe du bord n'est pas comptée (l'entité est en l'air, comme dans
`MontureTerrainTest`). La vue `10_marche` et le jeu lui-même ne sont pas vérifiés localement : ils ne se compilent qu'en
intégration.

### Moins de 4 px, et les demi-blocs (1.54.8)

R14 reprend les écarts brefs de 1.54.5 et mesure les demi-blocs : une dalle, des dalles en escalier (une demi-marche par
bloc), un escalier de face et de biais (30° et 45° : sa pente est de 45°), deux couches de neige (2/16 : une seule couche
n'a pas de hauteur de collision), un tapis (1/16), un chemin de terre (15/16, un seizième sous l'herbe).

**La mesure.** Deux changements, dans `MontureMarcheTest` :

- dans un bloc, la profondeur est la plus courte sortie à l'air libre dans toutes les directions, en biais aussi (avant :
  par le haut ou de côté). Une pince au coin rentrant d'une marche, d'un rien dans la contremarche et d'un rien sous le sol
  d'en bas, comptait pour un bloc entier (17 px) ;
- un pied se mesure sur toute sa semelle : pince, appui et talon, au milieu et sur ses deux côtés. Sur un escalier pris de
  biais, un côté du pied se pose sur la marche, l'autre est au-dessus de celle d'en dessous.

**Ce qui change** (`MontureAllure`, côté client seulement) :

- **Un pied posé que sa patte n'atteint plus se lève à l'image même** (`Moteur.pose`) : il restait une image posé en l'air,
  jusqu'à 6 px à 30 images par seconde. C'est vrai même pour le dernier pied posé : un bipède, ou un animal plus court que
  la marche qu'il monte, saute la marche au lieu de garder un pied en bas sous une patte tendue. Chez un bipède, le pied
  levé ne se hâte de se poser que s'il peut se poser là où il va.
- **Un pied levé attend aussi tant que sa patte le dessine sous l'endroit où il se pose**, de plus de 1 px (`POSE_TOL`) :
  l'estimation de la portée de 1.54.5 ne voit ni les butées des articulations ni le tangage, et le pied se posait 4 à 10 px
  dans la marche. L'attente la plus longue passe de 0,5 à 0,8 s (`ATTENTE_MAX`).
- **Le corps monte pour un pied qui attend en l'air** de ce qui lui manquera une fois posé (sans la hauteur de son pas).
  Ce qu'il monte pour un pied posé se fait au même rythme à 30 et à 144 images par seconde (la moitié de ce qui manquait,
  par image, avant), et redescend quand le pied flotte.
- **Un pied posé ne prend le haut d'une marche que s'il le touche d'au moins 0,1 bloc** (`BORD_MARGE`, la semelle mesurée
  plus courte d'autant de chaque côté). Une demi-marche d'escalier est plus courte que le pied et ses marges : posé tout
  entier dessus, sa pince passait l'arête suivante d'un rien, il se posait sur la marche d'au-dessus et flottait de 7 px.

Coût : aucun sondage du sol de plus (les mêmes points sous chaque pied), deux nombres de plus par patte. Rien côté serveur.

**Mesures** (les dix animaux, au pas et au trot, à 30, 60 et 144 images par seconde, soit 60 courses par sol). Pour chaque
sol : le pied posé le plus haut au-dessus du sol / le plus enfoncé (px), et le nombre de pieds posés mesurés à plus de
4 px, à la montée et à la descente :

| Sol | Montée, 1.54.7 | Montée, 1.54.8 | Descente, 1.54.7 | Descente, 1.54.8 |
| --- | --- | --- | --- | --- |
| marche d'un bloc | 6,4 / 7,9 (222) | 2,3 / 4,1 (1) | 5,7 / 4,8 (47) | 2,5 / 3,8 (0) |
| dalle | 6,8 / 6,4 (162) | 2,4 / 3,4 (0) | 4,9 / 2,0 (4) | 3,0 / 2,0 (0) |
| dalles en escalier | 8,6 / 8,4 (447) | 2,4 / 3,5 (0) | 12,3 / 7,1 (75) | 2,9 / 3,9 (0) |
| escalier de face | 27,7 / 11,3 (1812) | 2,5 / 5,5 (21) | 38,5 / 7,5 (459) | 2,8 / 3,8 (0) |
| escalier à 30° | 18,4 / 10,5 (693) | 2,3 / 5,0 (6) | 19,7 / 8,1 (426) | 4,3 / 4,1 (3) |
| escalier à 45° | 16,7 / 8,5 (441) | 2,4 / 4,5 (1) | 13,4 / 8,8 (592) | 2,3 / 4,2 (1) |
| neige (2/16) | 1,9 / 2,6 | 1,3 / 2,2 | 3,6 / 1,4 | 2,3 / 1,4 |
| tapis (1/16) | 1,1 / 1,6 | 1,1 / 1,6 | 2,8 / 1,2 | 1,4 / 1,2 |
| chemin de terre (15/16) | 2,9 / 1,1 | 1,9 / 1,1 | 2,3 / 1,7 | 2,3 / 1,7 |

Sur l'escalier, à 60 images par seconde, le corps s'écartait jusqu'à 7,1 px de sa hauteur moyenne sur un quart de
seconde, 5,9 px maintenant : il ne monte plus d'une demi-marche (8 px) d'un coup.

**Ce que cela coûte.** Les pieds attendent plus souvent en l'air, et l'animal saute parfois une marche :

- **Aucun pied posé** (part du temps sur l'obstacle, et le plus long) : marche d'un bloc, 1,6 % et 0,2 s avant, 3,9 % et
  0,9 s après ; escalier de face, 6,1 % et 0,4 s, puis 18,5 % et 1,4 s ; dalle, 0,7 puis 1,1 %.
- **Les pieds levés** ne sont pas comptés par le test. Mesurés à part, ceux qui entrent de plus de 4 px dans un bloc (le
  pied qui passe le nez d'une marche, ou qui attend devant elle) sont moins nombreux qu'avant : 1749 puis 1401 images-pieds
  sur la marche d'un bloc, 6960 puis 4288 sur l'escalier de face. Mais ils entrent encore jusqu'à 10 à 11 px.

**Ce que `MontureMarcheTest` exige (1.54.8)** :

- **la marche d'un bloc, à 30, 60 et 144 images par seconde, les dix animaux, le coureur aussi :** moins de 4,5 px, et pas
  plus de deux pieds posés sur mille à plus de 4 px. Le pire mesuré est 4,0 px à 60 images par seconde, et 4,1 px à 30 (la
  tortue au trot : une image, quand son attente en l'air s'achève) ;
- **les demi-blocs à 60 images par seconde :** la dalle au pas et au trot, la neige, le tapis et le chemin au trot ; moins
  de 4 px (le pire mesuré est 3,2 px) ;
- **l'escalier, de face et à 45°, au pas et au trot, à 60 images par seconde :**
  - moins de 6 px, et au plus un pied posé sur cent à plus de 4 px (le pire mesuré est 5,0 px) ;
  - le corps à moins de 7 px de sa hauteur moyenne sur un quart de seconde ;
- **à l'arrêt, la pince au ras de l'arête :** inchangé (2 px).

**Limites (1.54.8).**

- **Sur l'escalier, la pente est plus raide que le tangage du corps** (45° contre 30°). Un pied de devant attend alors en
  l'air jusqu'à 0,8 s, puis se pose jusqu'à 5,5 px dans la marche (21 pieds posés sur toutes les courses de l'escalier de
  face). Un tangage permis plus grand (38 ou 45°) a été essayé : les pattes arrivent en butée et c'est pire.
- **L'animal qui saute une marche** a ses quatre pieds en l'air un instant (jusqu'à 0,9 s sur la marche d'un bloc et
  1,4 s sur l'escalier).
- **Les pieds levés** peuvent encore entrer dans un bloc (voir ci-dessus).
- **Non vérifié en jeu.** Le rendu et la vue `10_marche` ne se compilent qu'en intégration. Le test à l'arrêt, qui reproduit
  cette vue, ne change pas.

**La tortue de 1.54.9 (1.54.10, R14b).** Avec la tortue revue en 1.54.9 (cou relevé, carapace en étages), un pied arrière qui
attend en l'air devant la marche voyait sa cible, emportée par le corps, passer le bord. Son attente s'achevait alors, et il se
posait 5,4 px dans la marche, au trot, à 60 et à 144 images par seconde. Désormais, quand l'endroit où il attend de se poser
monte d'une marche, il lui reste au moins 0,3 s (`ATTENTE_REPRISE`) pour que le corps monte, une seule fois par pas. Le pire
sur la marche d'un bloc est revenu à 3,8 px ; les autres mesures bougent à peine.

### Le temps sans pied posé (1.54.10, R15)

R15 mesure le temps où l'animal n'a aucun pied posé, et le borne dans `MontureMarcheTest`. Le but était au plus 0,25 s
d'affilée sans pied posé au pas et au trot, et au moins un pied posé 90 % du temps sur l'escalier de face, sans que les
pieds posés reculent (marche ≤ 4,5 px, escalier ≤ 6 px). **Ce but n'est pas atteint** : une seule retouche est gardée, qui
raccourcit les plus longs passages sur la marche et la dalle. L'escalier de face ne change presque pas.

**Ce qui change** (`MontureAllure`, côté client seulement) : le pli d'un pied levé qui attend redescend aussi quand sa patte
le dessine au-dessus de l'endroit où il se pose (avant, ce pli ne faisait que monter). Le pied se pose alors plus tôt. Les
pieds posés ne bougent pas : 3,7 et 3,8 px au pire sur la marche d'un bloc, 5,5 px sur l'escalier.

**Mesures** (les dix animaux, à 30, 60 et 144 images par seconde). Pour chaque sol : le plus long passage sans aucun pied
posé, et la part du temps sans pied posé sur l'obstacle ; avant (1.54.10, R14b) → après :

| Sol | Au pas | Au trot |
| --- | --- | --- |
| plat | 0 → 0 | 0 → 0 |
| marche d'un bloc | 0,60 s, 3,4 % → 0,60 s, 3,3 % | 0,90 s, 12,1 % → 0,43 s, 11,2 % |
| dalle | 0,25 s, 0,9 % → inchangé | 0,85 s, 4,4 % → 0,63 s, 3,5 % |
| escalier de face | 1,38 s, 20,5 % → 1,38 s, 20,2 % | 1,33 s, 49,4 % → inchangé |
| escalier à 30° | 1,78 s, 17,2 % → 1,78 s, 16,7 % | 1,08 s, 35,8 % → 1,08 s, 35,7 % |
| escalier à 45° | 0,67 s, 9,9 % → 0,50 s, 9,6 % | 0,73 s, 19,6 % → 0,73 s, 19,5 % |

Sur l'escalier de face, un pied est donc posé 80 % du temps au pas, et la moitié du temps au trot.

**Pourquoi l'escalier résiste.** La pente de l'escalier (45°) est plus raide que le tangage permis au corps (30°). Pour
poser un pied de devant sur la marche d'au-dessus, la hanche arrive à sa butée (35°) et le genou à la sienne (45°). Pour que
les pieds de derrière touchent encore la marche d'en bas, le corps devrait descendre. Aucune hauteur du corps ne contente
les deux : un pied attend en l'air, ou se lève parce que sa patte ne l'atteint plus. Au trot, deux pieds seulement portent
l'animal, et chaque attente le laisse sans appui. Les butées viennent du contrat des modèles (`LEG_MAX`, `KNEE_MAX`).

*1.54.18 (R24) : l'escalier de face a désormais sa propre allure : voir « L'allure d'escalier » plus bas.*

**Ce qui a été essayé et rejeté** (mesuré sur les mêmes courses) :

- un tangage permis plus grand (36 à 48°) : les pattes arrivent en butée, c'est pire ;
- le pied qui attend se pose sur la marche du bas, ou vise dès son lever la marche que sa patte atteint : moins d'attente,
  mais des pieds posés plus enfoncés ou plus hauts ;
- une tolérance de pose plus large (2 px) : jusqu'à 6 px dans la marche, et le plus long passage sans pied sur l'escalier
  s'allonge (1,49 s) ;
- des attentes plus courtes (0,4 s) : 1,12 s au plus sur l'escalier, mais des pieds posés jusqu'à 6,6 px dans la marche ;
- une cadence du pas plus vive sur l'obstacle, ou les pieds posés servis avant les autres : le corps a des à-coups ;
- poser de force, au bout de 0,1 s, un pied à qui il manque moins de 1,5 px : la marche passe à 0,40 s et l'escalier de face
  à 1,2 s, mais un pied posé flotte de 4,7 px (le sanglier, escalier à 45°, 30 images par seconde) et le corps a des
  à-coups (le raptor, escalier à 30°).

**Les pieds levés** ne sont toujours pas comptés par le test. Ils entrent encore jusqu'à 10 px dans la marche ; sur
l'escalier de face au trot, un pied levé sur dix (en images) est à plus de 4 px dans un bloc.

**Ce que `MontureMarcheTest` exige de plus (1.54.10)** :

- **sur le plat**, à 30, 60 et 144 images par seconde, au pas et au trot : toujours un pied posé (au plus une image sans) ;
- **la marche d'un bloc** : au plus 0,65 s d'affilée sans pied posé (0,60 s mesuré) ; **la dalle** : 0,7 s (0,58 s à 60
  images par seconde) ;
- **l'escalier de face, à 30° et à 45°, à 30, 60 et 144 images par seconde** (avant : de face et à 45°, à 60) :
  - moins de 6 px ;
  - au plus un pied posé sur cent à plus de 4 px, deux à 30° (le smilodon à 60 images par seconde : 1,4 %) ;
  - le corps à moins de 7 px de sa hauteur moyenne sur un quart de seconde ;
  - au plus 2 s d'affilée sans pied posé (1,78 s mesuré) ;
  - de face, en moyenne sur les animaux, sans pied posé au plus 24 % du temps au pas (20,2 %) et 54 % au trot (49,4 %).
- Les bornes de 1.54.8 ne reculent pas : la marche à moins de 4,5 px, l'escalier à moins de 6 px.

### L'allure d'escalier (1.54.18, R24)

R15 et R23 l'ont montré : sur l'escalier de face, la pente (45°) est plus raide que le tangage permis au corps (30°), et
chaque patte n'a que quelques centièmes de bloc où se poser. R24 relâche le tangage **sur l'escalier seulement**, et lui
donne une allure. Ailleurs, rien ne change : sur le plat, la rampe, la marche, la dalle, les dalles en escalier, la neige et
l'escalier pris de biais (30° et 45°), les poses sont les mêmes au bit près.

**Ce qui change** (`MontureAllure`, côté client seulement). Seule la monture elle-même prend l'allure d'escalier, ni un
véhicule ni ses animaux attelés : c'est `MontureRig.State#escalier`, que le rendu pose.

- **L'escalier est reconnu** sous la monture (`escalierSol`). Le sol est lu le long de son axe, d'un demi-bloc derrière ses
  pieds arrière à un bloc et demi devant ses pieds avant. Il faut :
  - au moins deux contremarches dans le même sens, de 0,15 à 1 bloc chacune ;
  - 1,1 bloc au plus entre deux contremarches ;
  - une pente (leur hauteur sur leur écartement) d'au moins 0,9. L'allure est entière à 0,95.

  Un escalier de face (pente 1) la prend. Ne la prennent pas : un escalier pris de biais à 30° (0,87) ou à 45° (0,71), des
  dalles en escalier (0,5), une marche ou une dalle seule. Le sol est d'abord lu tous les demi-blocs : s'il ne monte ni ne
  descend de plus de 0,3 bloc, il n'y a pas d'escalier, et rien de plus n'est lu.
- **L'allure s'installe et s'éteint en douceur**, en 0,25 s (`ESC_TAU`). Elle ne change d'un coup qu'après un saut.
- **Le tangage** peut aller jusqu'à 36,5° (`PITCH_ESC` : 30°, plus les 6,5° de l'os du corps). Les butées des pattes ne
  changent pas (`LEG_MAX` 35°, `KNEE_MAX` 45°) : au-delà, les pieds se croisent (R19).
- **Les appuis montent la pente.** C'est la même règle pour les dix animaux (`ESC_APPUIS`, en blocs vers l'avant) :
  - en montée, les pieds avant avancent de 0,1 bloc et les pieds arrière de 0,4 ;
  - en descente, les pieds avant reculent de 0,7 bloc et les pieds arrière de 0,1.

  Ce sont les pieds du bas de la pente qui en ont besoin : les pieds arrière en montée, les pieds avant en descente. Sans
  cela, ils cherchent une marche hors de portée. Un bipède prend les valeurs des pieds avant. Un pied posé ne compte comme
  « trop loin » qu'à partir du milieu de ses appuis ainsi déplacé. Sans cela, la tortue, aux pattes courtes, se posait
  au-delà et se relevait aussitôt (jusqu'à 160 pieds posés une seule image par course).
- **En descente, le dernier pied posé tient** jusqu'à trois fois la marge de lever (`ESC_DERNIER`). Sinon le corps, qui
  descend une marche, n'avait plus aucun pied posé (le raptor, jusqu'à 2 s).
- **Pas d'à-coup** à l'entrée ni à la sortie de l'escalier. Tant que l'allure n'est pas éteinte :
  - le corps ne penche pas plus vite que 150°/s (`ESC_VTANG`). Avant, il penchait jusqu'à 380°/s au pas et 580°/s au trot ;
  - il ne monte ni ne descend plus vite que 8 blocs/s divisés par l'allure (`ESC_VY`). Avant, un smilodon au trot passait
    d'une marche à l'autre en trois images.
- **Les pieds d'un même côté ne se traversent pas.** Les appuis décalés rapprochent les pieds avant et arrière. En
  descendant, un pied avant levé au bout de son appui et un pied arrière levé vers l'avant se traversaient, jusqu'à 2,6 px
  (cheval, chameau, tricératops, loup, sanglier). Désormais (`ecarte`) :
  - en descente, le talon du pied avant reste à 3,75 px au moins (`ESC_ECART`) devant la pince du pied arrière, mesurés sur
    les pieds tels que les pattes les dessinent ;
  - pour cela, le pied arrière levé recule, sinon le pied avant levé s'avance, et sa patte le rejoint (trois essais au plus
    par image) ;
  - le pied écarté revient peu à peu, à 30 px/s au plus (`ESC_ECART_RETOUR`), et seulement au-delà de 0,5 px de place en
    trop (`ESC_ECART_JEU`). Revenu d'un coup, il allait et venait de 5 à 6 px à chaque image (le loup au pas), et les deux
    pieds se traversaient l'image où il était revenu ;
  - il se pose là où il est ;
  - en montée, le décalage des pieds arrière ne rapproche pas leur pince du talon des pieds avant sous 1 px
    (`ESC_ECART_MONTEE`), ni sous leur écart au plat s'il est plus petit.

**Mesures.** Les dix animaux, escalier de face (montée de 6 à 10 blocs, palier, descente de 12 à 16). Voici le plus long
moment sans aucun pied posé au pas, en secondes, avant (1.54.16) → après (1.54.18, avec R24b) :

| Animal | Montée, 60 i/s | Montée, 144 i/s | Descente, 60 i/s | Descente, 144 i/s |
| --- | --- | --- | --- | --- |
| cheval | 0,30 → 0,13 | 0,60 → 0,19 | 0,60 → 0,25 | 0,59 → 0,18 |
| sanglier | 0,43 → 0,15 | 0,40 → 0,22 | 0,32 → 0,23 | 0,31 → 0,15 |
| loup | 0,18 → 0,05 | 0,17 → 0,11 | 0,42 → 0,20 | 0,40 → 0,23 |
| smilodon | 0,10 → 0,12 | 0,07 → 0,28 | 0,23 → 0,02 | 0,74 → 0,17 |
| ours | 0,63 → 0,08 | 1,38 → 0,13 | 0,35 → 0,15 | 0,28 → 0,16 |
| tricératops | 0,55 → 0,13 | 0,54 → 0,26 | 0,30 → 0,02 | 0,31 → 0,06 |
| chameau | 0,38 → 0,13 | 0,24 → 0,00 | 0,42 → 0,02 | 0,41 → 0,15 |
| raptor | 0,27 → 0,22 | 0,25 → 0,22 | 0,32 → 0,27 | 0,67 → 0,29 |
| coureur | 0,18 → 0,17 | 0,29 → 0,15 | 0,22 → 0,27 | 1,15 → 0,26 |
| tortue | 0,17 → 0,07 | 0,15 → 0,06 | 0,23 → 0,12 | 0,22 → 0,09 |
| **pire** | 0,63 → 0,22 | 1,38 → 0,28 | 0,60 → 0,27 | 1,15 → 0,29 |

Les autres mesures :

- **au trot**, le pire passe de 0,73 à 0,53 s (montée, 60 i/s), de 0,90 à 0,43 s (montée, 144 i/s), de 1,30 à 0,35 s
  (descente, 60 i/s) et de 1,31 à 0,45 s (descente, 144 i/s). Le chameau monte moins bien (0,30 → 0,53 s à 60 i/s) ;
- **à 30 images par seconde**, sur toute la course : 0,63 → 0,47 s au pas (le coureur), 1,33 → 0,47 s au trot (le chameau) ;
- **la part du temps sans pied posé** sur l'escalier de face, en moyenne : 20,2 → 9,0 % au pas, 49,4 → 22,1 % au trot ;
- **le corps penche** de 36,5° au plus, et jamais plus vite que 150°/s ;
- **les pieds posés** restent à moins de 6 px du sol (5,8 px au-dessus, 5,6 px dedans au pire) ;
- **le corps** reste à moins de 5,2 px de sa hauteur moyenne sur un quart de seconde.

*Les pattes qui se traversent.* Sur les huit quadrupèdes, toutes les images de l'escalier de face sont passées au contrôle
des cubes de R19 (deux pattes qui s'enfoncent de plus de 0,35 px au-delà du repos) : 30, 60 et 144 images par seconde, au
pas et au trot. Avant (1.54.16) → R24 → R24b :

- **du même côté** (avant et arrière) : une image à 0,51 px (le sanglier, en descente, à 30 i/s) → une image à 0,40 px (le
  sanglier, à l'entrée de la montée, à 144 i/s) → aucune ;
- **d'un côté à l'autre** : 98 images, 4,82 px au pire → 89 images, 3,44 px → une image à 0,42 px (les pieds avant du
  chameau, en montée, au trot, à 30 i/s). Ces croisements venaient de l'écart des pattes (jusqu'à 35°) et existaient avant.
  R24 les augmentait chez le cheval (3 → 20 images, les pattes arrière en descente) et chez l'ours (13 → 26) ; R24b n'en
  laisse aucun, à l'un comme à l'autre ;
- **les bipèdes** (raptor, coureur) : aucun croisement, avant comme après ;
- **le contrôle statique de R19**, aux butées : les modèles et les butées ne changent pas, ses résultats non plus.
  `swing_check` et `jaw_check` ne changent pas non plus.

#### Moins de pattes qui sautent (1.54.18, R24b)

R24 tenait les 0,3 s, mais les pattes sautaient deux fois plus qu'avant (246 fois au lieu de 137, la tortue 105 au lieu de
43). Les trois quarts de ces sauts venaient de la patte en butée de hanche : deux genoux presque aussi bons, et la patte
passait de l'un à l'autre d'une image à l'autre. Les battements de côté (le raptor) et les croisements d'un côté à l'autre
(le cheval, l'ours) venaient de l'angle de côté d'un pied arrière levé : resté loin derrière sur la marche du haut, il
visait une place à hauteur de sa hanche, voire au-dessus, et l'angle de côté y perd son sens. R24b change, **sur
l'escalier seulement** (tout est multiplié par l'allure d'escalier : ailleurs, rien ne change, au bit près) :

- **Le genou de l'image d'avant compte** (`ESC_GENOU`). En butée, la patte prend toujours le genou qui garde au mieux son
  pied à sa place ; s'y ajoutent 3 px de manque par radian d'écart au genou de l'image d'avant.
- **La cible d'un pied levé reste sous la hanche** (`ESC_HAUT`) : au moins à l'écart de la patte plus 0,3 fois sa portée
  sous la hanche, dans le repère de la patte. Le pied s'en défait sur la fin de son pas, de 70 % du pas à la pose
  (`ESC_HAUT_FIN`) : posé, ou attendant de se poser, il vise sa vraie place. Tenu jusqu'au bout, il attendait, abaissé, de
  pouvoir l'atteindre, jusqu'à la fin de son attente, et se posait dans la marche (6,1 px, au-delà de la borne du test).
- **Une patte levée de quadrupède ne tourne pas de côté plus vite que 600°/s** (`ESC_COTE_VITESSE`). Les pattes de la
  tortue, courtes et en butée, passaient d'un côté à l'autre en une image. Les bipèdes n'y sont pas soumis : leur pied se
  place sous le corps, et retenu, il le portait moins (le coureur au trot, 0,28 → 0,49 s sans pied posé).
- **Un pied posé le reste au moins 0,04 s** avant que l'allure ne le lève (`ESC_TENU`). Posé en retard (il attendait de
  pouvoir se poser), il se relevait à l'image suivante. L'allure qui voulait le lever plus tôt le lève dès que possible, au
  point de son pas où il devrait en être.
- **L'escalier n'est plus cherché à chaque image sur le plat** (`ESC_RELIRE`). Si la dernière recherche n'a trouvé ni
  escalier ni bord (un sol qui ne monte ni ne descend de plus de 0,15 bloc, `ESC_RELIRE_PLAT`), la suivante attend que la
  monture ait avancé d'un demi-bloc, ou une demi-seconde. Près d'un bord, la recherche reste à chaque image : la première
  contremarche d'un escalier entre dans la fenêtre un bloc avant la deuxième, et l'allure ne commence pas plus tard. Les
  poses sur l'escalier sont exactement celles d'une recherche à chaque image.

Les mesures, sur les mêmes images que plus haut (huit quadrupèdes, escalier de face, 30, 60 et 144 i/s, au pas et au trot ;
à 144 i/s, une image sur deux) :

| Mesure | 1.54.16 | R24 | R24b |
| --- | --- | --- | --- |
| pattes qui sautent de plus de 25° puis reviennent | 137 | 246 | 115 |
| dont la tortue | 43 | 105 | 23 |
| pieds qui tremblent (plus de 2 px puis retour) | 219 | 263 | 188 |
| pieds posés une seule image | 39 | 65 | 21 |
| pieds posés deux images | 27 | 69 | 66 |
| croisements du même côté | 1 image, 0,51 px | 1 image, 0,40 px | aucun |
| croisements d'un côté à l'autre | 98 images, 4,82 px | 89 images, 3,44 px | 1 image, 0,42 px |
| dont le cheval / l'ours | 3 / 13 images | 20 / 26 images | 0 / 0 |
| raptor au trot, 144 i/s : battement de côté | moins de 0,2 px | 13,8 px | 0,2 px |
| raptor, 144 i/s : le pire tremblement | 3,5 px | 13,8 px | 3,7 px |
| au pas, le pire moment sans pied posé (60 et 144 i/s) | 1,38 s | 0,29 s | 0,29 s |
| au trot, le pire moment sans pied posé (60 et 144 i/s) | 1,31 s | 0,53 s | 0,53 s |

*Ce qui reste.*

- **Des pieds posés deux images** : 27 → 69 → 66. La plupart des pieds posés une seule image le sont désormais deux images
  (0,04 s, à 30 i/s) : moins brefs, pas moins nombreux.
- **Des pattes qui sautent un peu plus qu'avant** chez le tricératops (13 → 22), le loup (13 → 17) et l'ours (8 → 12) ;
  moins chez les cinq autres.
- **Le raptor**, au trot, à 144 i/s, en bas de la descente : un pied levé va et vient de 3,7 px d'avant en arrière (déjà là
  avec R24 ; avant, au pire, 3,5 px, d'avant en arrière aussi). Il ne bat plus de côté.
- **Le chameau**, au trot, à 30 i/s : ses pieds avant se croisent sur une image, de 0,42 px.

**Ce qui a été essayé et rejeté** (R24, puis R24b ; mesuré sur les mêmes courses) :

- une foulée et une cadence plus courtes sur l'escalier : c'est pire (R23 l'avait déjà vu avec le tangage de 30°) ;
- des appuis décalés en proportion de la longueur des pattes, une allure qui s'installe patte par patte, un corps lissé
  plus lentement, un tangage borné à 120°/s : pas mieux que la règle retenue ;
- de plus petits décalages en descente : moins de croisements, mais jusqu'à 0,85 s sans pied posé ;
- un dernier pied posé moins tenu (une fois et demie la marge de lever, ou une fois) : le raptor, jusqu'à 0,60 s sans pied ;
- un écart des pieds tenu sur les cibles (avant que les pattes les dessinent) : les pieds dessinés en sont loin de
  plusieurs pixels, les croisements restent ;
- un écart tenu dans les deux sens, ou en préférant le pied avant : d'une à sept bornes du test dépassées (des pieds posés
  trop loin du sol, ou le chameau 0,34 s sans pied posé) ;
- un écart de 3,5, 4 ou 4,25 px (sans le retour lent) : une ou deux bornes dépassées chaque fois. Avec le retour lent, de
  30 à 40 px/s, avec ou sans le jeu de 0,5 px, aucune borne n'est dépassée ;
- une patte qui renonce à s'écarter quand son angle de côté saute de plus de 3° : à peine moins de sauts, et le cheval
  jusqu'à 0,87 s sans pied posé à 30 images par seconde ;
- R24b : la cible tenue sous la hanche jusqu'à la pose (sans s'en défaire à 70 % du pas) : 124 sauts, mais le pied qui
  attendait de se poser, abaissé, se posait au bout de son attente 6,1 px dans la marche (le chameau, au trot, à 30 i/s) ;
- R24b : compter dans ce qui manque au pied levé ce que sa cible abaissée lui retire : trois à huit bornes du test
  dépassées, et jusqu'à 0,90 s sans pied posé au pas ;
- R24b : d'autres réglages (la cible tenue de 0,15 à 0,5 fois la portée, le genou tenu de 1 à 10 px par radian) : de 110 à
  172 sauts, et des bornes dépassées à 0,2 et 0,5 fois la portée ou à 10 px par radian ;
- R24b : le genou levé bridé lui aussi (800 ou 1 200°/s) : 75 à 90 sauts, mais jusqu'à 0,59 s sans pied posé au pas ;
- R24b : l'écart de côté bridé à 300 ou 400°/s : à peine moins de sauts (109, 111), et à 400°/s le trot moins bon
  (0,58 s) ;
- R24b : un pied posé tenu 0,05 s : autant de pieds posés une image (22), plus de tremblements (207) ; tenu 0,08 s
  (mesuré avant que l'écart de côté soit bridé) : 15 pieds posés une image, mais 149 sauts et 230 tremblements ;
- R24b : chercher l'escalier tous les demi-blocs même près d'un bord : l'allure commençait trop tard, sept bornes
  dépassées et jusqu'à 0,52 s sans pied posé au pas.

Le tangage d'escalier plafonné d'après la portée des pattes n'a pas été essayé : la tortue est passée de 105 à 23 sauts
sans lui.

**Ce que `MontureMarcheTest` exige de plus (1.54.18)** :

- **sur l'escalier de face**, à 30, 60 et 144 images par seconde, au pas et au trot :
  - l'allure d'escalier installée (à plus de 90 %) ;
  - un tangage de 36,5° au plus, et une vitesse de tangage de 150°/s au plus ;
  - au pas, à 60 et 144 images par seconde, au plus 0,3 s d'affilée sans aucun pied posé ;
  - en moyenne sur les animaux, sans pied posé au plus 12 % du temps au pas (9,0 %) et 30 % au trot (22,1 %). Avant :
    24 et 54 % ;
- **sur l'escalier pris de biais** : aucune allure d'escalier ;
- **`horsDeLEscalierDeFaceLesMemesPoses`** : les dix animaux, au pas et au trot, à 30, 60 et 144 images par seconde, sur
  huit sols (plat, rampe, dalles en escalier, marche, dalle, neige, escalier à 30° et à 45°). Il compare le moteur avec et
  sans l'allure d'escalier, image par image : rotations, positions et échelles des os, hauteur et inclinaison du corps,
  pieds posés. Tout doit être égal au bit près, et l'allure doit rester éteinte.

**Le coût.** Chercher l'escalier prend des appels au sol de plus par image et par monture (1.54.16 → R24 → R24b) :

- sur le plat, 45,9 → 54,1 → 46,2 (sur la neige, 46,3 → 54,6 → 46,6) ;
- sur une marche, une dalle, une rampe ou des dalles en escalier, de 47 à 55 → de 69 à 78 → de 63 à 74 : près d'un bord,
  l'escalier est cherché à chaque image ;
- sur un escalier, de 52 à 55 → de 89 à 100 → de 84 à 97.

Les véhicules et les animaux attelés ne lisent rien de plus.

**Non vérifié en jeu.** R24 a été vu en intégration : la ligne du rendu qui pose `escalier` y compile, et la vue
`11_escalier` montre les dix animaux qui montent, le tangage net. R24b n'a pas été vu en jeu : ses mesures viennent du banc
de `MontureMarcheTest` (le sol et la gravité y sont simulés).

### La vue `11_escalier`

**La vue `11_escalier`.** `montures_<id>_11_escalier` (les animaux) : à douze blocs de la marche de la vue 10, un escalier de
trois marches (comme celui du relief, cinq blocs de large). L'animal part l'avant à un demi-bloc de la première marche, au
pas (six dixièmes du pas de sa fiche), poussé par le test. Il est saisi de côté, sans s'arrêter, quand son milieu passe le
milieu de l'escalier. Une image par animal, deux à quatre secondes de montée.

**La vue `11_escalier` recadrée (1.54.11, R17).** Les captures de 1.54.11 ne montraient que l'escalier et les pattes de
l'animal : l'œil était à 2 blocs du flanc d'un escalier de cinq blocs de large, plus bas que son palier, et le reste de
l'animal était caché derrière. Sur un socle de planches, les marches se lisaient comme un tas de blocs pleins ; c'étaient
pourtant déjà des blocs d'escalier (`oak_stairs`, deux demi-marches de 8 px par bloc, comme `MontureMarcheTest#marches`).
Désormais :

- l'escalier fait trois blocs de large, et ses marches en chêne sont posées sur un socle de briques de pierre ;
- l'œil, de côté, vise le milieu du corps en pleine montée (les pieds vers 1,75 bloc, le corps au-dessus) et plonge de 15° ;
- il se place assez loin pour avoir l'animal entier et deux marches sous lui : sa hauteur plus 1,5 bloc dans 70 % de la
  hauteur de l'image, sa longueur plus 2 blocs dans 80 % de sa largeur, et 5 blocs au moins ;
- le journal note la distance de l'œil, et que les marches sont bien des `oak_stairs`.

**Non vérifié.** Le jeu, et la vue `11_escalier`, qui ne se compile qu'en intégration.

**La vue `11_escalier` en jeu (R20).** Sur les captures de 1.54.14 (en solo, sur vanilla), l'escalier remplissait la
moitié gauche de l'image, vu de près, et l'animal était coupé par le haut : on ne voyait que ses pattes de devant et le
bas de son corps. L'animal était pourtant bien au milieu de l'escalier. C'est l'œil qui n'était pas là où on le posait.

- Le vol du joueur créatif était allumé alors qu'il était au sol, et le client l'éteint dès l'image suivante : un joueur
  qui vole et touche le sol se pose.
- Posé en l'air, l'œil retombait donc pendant les deux à six secondes de la montée, jusqu'à hauteur d'homme.
- Avec l'œil à 1,62 bloc au-dessus de l'aire et à 3,5 blocs du flanc, le calcul retrouve les captures à 5 px près :
  - les dessus des demi-marches à 256, 210 et 160 px (mesurés vers 255, 205 et 155) ;
  - le pied du socle à 299 px (300).

  L'œil voulu les aurait mis vers 437, 403 et 368 px.

Désormais :

- le joueur passe en spectateur pour cette vue, ce qui l'empêche de tomber, puis revient en créatif ;
- la capture est prise quand l'animal, tel que le client le dessine (quelques ticks après le serveur), passe le milieu de
  l'escalier ;
- juste avant, l'œil est reposé sur lui, deux ticks en avant de sa marche. Il vise 0,6 de la hauteur de sa fiche, à 5,5 blocs
  au moins, toujours de côté et en plongeant de 15°. Les modèles dépassent la hauteur de leur fiche : le cheval monte à
  3,3 blocs pour 2,3 ;
- un contrôle vérifie que l'œil de la capture est à moins de 0,3 bloc de la place voulue ;
- le journal note où l'animal est dessiné par rapport à la première marche.

Par le calcul, l'animal tient entier dans l'image, centré, avec au moins 95 px de marge (sur 480 de haut), et l'escalier
reste entier sous lui. Le calcul porte sur :

- les cubes des 10 modèles ;
- un tangage de 0 à 30° (20° pour les bipèdes) ;
- des pieds de 1,25 à 2 blocs au-dessus de l'aire.

Seules la vue 11 et le joueur changent : rien ne change pour les montures ni pour les autres vues.

**Non vérifié en jeu.** La vue ne se compile et ne se joue qu'en intégration. Le cadrage n'est vérifié que par le calcul.

**Les vues fixes en spectateur, le cadrage des grandes bêtes (R22).** La WIP de R20 a confirmé la cause en jeu : en
spectateur, l'œil de la vue 11 est à 0,00 bloc de sa place. Les autres vues fixes posaient l'œil de la même façon, avec le
vol du créatif.

*Ce que voyaient les captures de 1.54.14.* Le calcul retrouve les captures du cheval (profil, trois-quarts, gros plan,
marche) à une quinzaine de pixels près, avec deux défauts de l'œil :

- un œil posé en l'air retombe pendant l'attente. Pour la vue de trois-quarts, posé à 3,07 blocs, il est à 2,30 blocs à
  la capture (quatre ticks de chute sur les six d'attente). Pour le gros plan, la nuit et la marche, il retombe jusqu'à
  1,62 bloc au-dessus du sol ; pour la tête du cheval, de 0,77 bloc ;
- un œil posé à moins de 1,62 bloc au-dessus du sol met les pieds du joueur dans le sol. Pour la vue de profil des animaux
  (posée à 1,6), le calcul ne retrouve la capture qu'avec un œil à 0,45 bloc du sol, celui d'un joueur couché, sans doute.

Désormais, toutes les vues fixes passent le joueur en spectateur, puis le remettent en créatif : le profil, les
trois-quarts, le gros plan, la nuit, la tête, la gueule, le relief, la marche et l'escalier. Les vues de pilotage et de
mouvement, qui passent par la caméra du pilote, ne changent pas. Chaque vue vérifie que l'œil de la capture est à moins de
0,3 bloc de là où on l'a posé.

*La chute ne suffisait pas à expliquer les têtes coupées (revue V2m).* Voici la part de la tête dans l'image, par le
calcul, sur les cubes des modèles au repos :

| Vue | Animal | Captures de 1.54.14 | Œil tenu, sans recadrer | R22 |
| --- | --- | --- | --- | --- |
| gros plan, nuit | cheval | 0 % | 26 % | 100 % |
| gros plan, nuit | raptor | 0 % | 35 % | 100 % |
| gros plan, nuit | smilodon | 55 % | 69 % | 100 % |
| gros plan, nuit | chameau | 11 % | 73 % | 100 % |
| gros plan, nuit | coureur | 0 % | 86 % | 100 % |
| marche | cheval | 29 % | 93 % | 100 % |
| marche | sanglier | 90 % | 99 % | 100 % |
| marche | raptor | 69 % | 100 % (12 px du bord) | 100 % |
| marche | chameau | 75 % | 100 % (23 px du bord) | 100 % |

La caméra visait les 4/10 de la hauteur de la fiche (le gros plan) ou le pied (la marche). Or les modèles dépassent leur
fiche : le cheval monte à 3,27 blocs pour 2,3, le raptor à 3,17 pour 2,6. Les deux vues des animaux se cadrent donc
désormais sur la boîte réelle du modèle (`MontureModelInfo.bounds` et `headBounds`, lues sur le serveur), par
`MontureGameTest.cadre` :

- le regard garde son cap (de trois-quarts pour le gros plan, de côté pour la marche) ;
- il s'incline pour mettre la boîte au milieu de l'image en hauteur ;
- l'œil recule le long de ce cap, à la même hauteur, tant que la boîte ne tient pas avec 12 % de marge (70° de champ).

Ce qui est cadré :

- **gros plan** : l'avant du modèle, du milieu au museau, avec la tête et les pattes de devant jusqu'au sol. L'œil recule
  de 0,8 à 1,7 bloc. L'animal est 1,45 fois plus grand que de trois-quarts (le cheval) ;
- **marche** : tout le modèle. L'œil reste de côté et à hauteur des pieds, là où il était (le smilodon recule de 0,5 bloc).
  Le regard se lève de 1 à 10°, et le pied posé au bord de la marche reste dans l'image.

Sur les 10 animaux, la tête est entière avec 92 px de marge au moins (sur 480). En spectateur, le vol élargit le champ
d'un dixième, à 77°. Si ce n'était pas le cas, à 70°, il resterait 71 px. L'animal entier tient dans l'image, avec 86 px
au moins (65 px à 70°). On voit donc de nuit les lueurs de la tête : la gemme du raptor, la lanterne du chameau, les yeux
du cheval.

**Les véhicules** gardent leur cadrage : seul l'œil tient désormais sa place. Dans chaque vue, la part du véhicule dans
l'image monte ou reste la même. Le gros plan reste un gros plan : on voit de 65 % (la charrette) à 100 % (la moto) du
véhicule, contre 57 % à 100 % sur les captures. Les vues de profil, de trois-quarts et de relief les gardent entiers. Au
plus juste, le mât du chariot à voile en relief est à 22 px du haut de l'image ; il en sortirait de 8 px si le champ
restait à 70°.

**Non vérifié en jeu.** Les vues ne se compilent et ne se jouent qu'en intégration. Les cadrages ne sont vérifiés que par
le calcul, sur les modèles au repos (sans l'animation du repos, que la marge couvre). Le champ de 77° en spectateur est
déduit du jeu, pas mesuré. La méthode `cadre` est vérifiée hors du jeu, sur une copie exacte extraite du test.

Rappels et précisions de ce que le socle lit (le contrat complet est celui du lot) :

- **Orientation** : l'avant du modèle est vers **-Z** de Blockbench ; les positions de la fiche (`attelage.positions`) sont
  en blocs dans ce même repère.
- **`seat_n`** : le repère est la **surface d'assise** (là où le bassin du passager se pose) ; `seat_0` est le conducteur.
  Le nombre de places est celui de la fiche (`places`, au plus 5) ; s'il manque des repères, les places manquantes sont
  rangées deux par deux derrière le conducteur.
- **`hitch_n`** : la position du n-ième animal attelé, si la fiche ne la donne pas.
- **`smoke_n`** : la sortie de la fumée et de la vapeur (`fumee` de la fiche : `vapeur` blanche, `noire` ou `charbon`
  épaisse, toute autre valeur une fumée grise ; `aucune` : rien).
- **Roues** : le rayon d'une roue `wheel_*` est la hauteur de son pivot au-dessus de son point le plus bas, ses cubes
  tournés comme le rendu les dessine (1.54.0 ; la demi-hauteur des cubes non tournés avant) ; elle roule autour de son
  axe X. Le pivot doit donc être au moyeu, et le bas de la roue sur le sol au repos.
- **`swing_<n>`** (1.54.0) : une chose pendue, pivot au point d'attache, cubes dessous, balancée sur X et Z dans un cône
  de 25° (§ Les choses pendues se balancent).
- **`voile`** de la fiche (1.54.10, un véhicule à `propulsion` `vent`) : `aurique` (par défaut) ou `carree`. L'os `boom`
  d'une voile aurique est une bôme dans l'axe : sortie à 75° vent arrière, vers 40° vent de travers, au centre vent debout
  (`MontureRig.boomFor`). Celui d'une voile carrée est une vergue en travers, brassée du côté de la bôme de
  signe × borne(75° − |bôme|, 20°, 32°) : 20° vent arrière, 32° au plus dès le vent de travers (`MontureRig.yardFor`). Le
  chariot à voile a une voile carrée : avec la loi de la bôme, sa voile se présentait de chant de trois-quarts et de dos
  (revue V1j). Depuis 1.54.12, l'empannage est retenu (`MontureRig.sailTarget`) : à moins de 15° du vent arrière, la voile
  reste du bord où elle est. Avant, elle changeait de bord au moindre écart de cap, et vent arrière sur un serveur dédié la
  bôme battait près de 0°. R21 : vent arrière, la vergue était à 0° depuis R16, ce qui est juste en mer, mais les vues de
  profil et de relief montraient la voile de chant (15 px de large sur les captures de 1.54.14, contre 115 en 1.54.9,
  revue A2k). Elle est désormais brassée de 20° au moins (`MontureRig.VERGUE_MIN`), et elle montre 34 % de sa largeur de
  profil (sin 20°), 94 % de dos. C'est une constante et non un champ de fiche : le chariot à voile est la seule voile carrée,
  et c'est une loi du gréement, comme les 32° de `VERGUE_MAX`. Le changement de bord, de −20 à +20°, ne bat pas : avec
  l'empannage retenu, un cap qui oscille de 4 à 12° autour du vent arrière ne change jamais la vergue de bord (JUnit, avec
  le lissage du client). À l'apparition de la monture, le client pose la voile tout de suite à son angle au lieu de partir
  de 0° : avant, elle restait de chant 1 à 2 secondes. Le test en jeu regarde la voile vent arrière (bôme ouverte, vergue
  brassée de 15 à 25°) et au vent de travers.
- **`camera`** de la fiche : `distance` est la distance de la caméra de pilotage, `hauteur` sa hauteur au-dessus du point
  visé ; les deux sont multipliées par les réglages `cameraDistance` et `cameraHauteur`.
- **Sons** de la fiche : `pas` (à chaque appui, deux par cycle de pas ; sinon le son de pas du bloc), `cri` (de temps en
  temps), `souffle` (plus fréquent à la course), `meca` (une couche mécanique). Des événements vanilla ou du mod.
- **`fuite`** de la fiche (1.54.8, facultatif, un animal seulement) : `{"distance": 8, "secondes": 4}`, la fuite de cet
  animal au lieu de celle des réglages (§ La fuite).

Les montures d'essai du socle (`_essai_animal`, `_essai_attele`, `_essai_autonome`, dans les ressources du test en jeu
seulement) sont des exemples complets de fiche et de modèle.

## Le cavalier suit sa monture (1.54.19, R25)

Avant, le cavalier restait droit et à sa place réelle quand le dessin de sa monture bougeait : sur la moto penchée de 22°
dans un virage, le joueur restait vertical, décalé de la selle de 0,38 bloc ; sur un animal, il ne suivait ni le roulis du
corps en virage, ni le corps posé sur un escalier. Désormais, chaque passager vivant d'une monture (le joueur, les autres
places, un mob assis) est dessiné **attaché au siège tel qu'il est dessiné à cette image** :

- tourné comme le siège dans le monde : le penché de la moto, le roulis du corps en virage, le tangage et le roulis du corps
  posé sur le sol, l'escalier, le ressort et l'assiette de la caisse d'un véhicule ;
- son point d'attache (le point « véhicule » du passager, 0,6 bloc au-dessus des pieds d'un joueur) posé là où le siège est
  dessiné ;
- tourné autour de ce point d'attache.

**La tête droit devant (1.54.20).** La tête du passager regarde droit devant lui, le long de la monture (cap et inclinaison
de la tête à 0 par rapport au corps), et non plus là où la souris a tourné sa caméra : elle partait sur le côté (jusqu'à
105°). Comme pour le cocher des caravanes, seul l'état de dessin change (tous les joueurs la voient ainsi) : ni sa caméra,
ni ce qu'il vise. Fait dans `MontureCavalier#update`, même quand la correction du siège ne s'applique pas.

**Rendu seulement.** La place réelle du passager (`MontureEntity#getPassengerAttachmentPos`), les sièges, la caméra de
pilotage (son élévation, sa distance, la caméra à la souris, `dimensions`, `camera_focus`) et la vue à la première personne
ne changent pas ; il n'y a pas de roulis de caméra. À la troisième personne, la caméra ne bouge pas : seul le modèle du
joueur penche.

**Le siège dessiné** (`MontureRenderer`, `MontureSiege#siege`). La pose de la monture est faite une fois par image, quand
son état de dessin est rempli (le dessin la reprend pour chaque passe de texture, au lieu de la refaire). Pour chaque place,
la chaîne des os de son `seat_<i>` posée (la pose de l'os par rapport au repos, `BbModel#boneDelta`) est composée comme le
dessin compose la monture : le corps posé sur le sol (`terrain`), le penché (`lean`), l'échelle de la fiche. Une place sans
os `seat_<i>` (derrière le conducteur) suit `seat_0`, sinon `body`. La rotation est rendue orthonormée (une échelle de la
pose ne grandit pas le cavalier). Le siège est gardé avec la monture (`MontureRenderer.View`), avec son âge, comme
`terrainPose`.

**La correction du passager** (`MontureCavalier`, `MontureSiege#passager`). À la fin de l'état de dessin d'un être vivant
(`LivingEntityRenderer.updateRenderState`), si sa monture a un siège à jour : de son point d'attache réel au siège dessiné,
et la rotation du siège tournée du cap de la monture. Elle est gardée dans son état de dessin (`CavalierRenderState`, ajouté
par `MontureCavalierStateMixin`), puis faite au début de ses transformations (`setupTransforms`, avant qu'il soit tourné de
son cap, par `MontureCavalierRendererMixin`).

**Repli.** Aucune correction si la monture n'est pas animée (au-delà de `distanceAnimation`), est en niveau de détail, ou
n'a pas été dessinée depuis plus de 2 ticks (le siège gardé est alors oublié). La vieille caravane, les navires (le barreur
debout) et les animaux attelés ne changent pas.

**À l'arrêt sur le plat, rien ne change.** Monture immobile, sol plat, sans penché : la correction est l'identité au bit
près, rien n'est fait (`MontureSiege#poids` vaut 0). Elle vient à proportion : pleine dès que la monture va à un dixième de
sa course, tourne d'un degré par tick, penche de 2°, ou que son corps posé s'incline de 2° ou se lève de 0,05 bloc. Il n'y a
donc pas de saut quand elle part. À l'arrêt, la selle d'un animal monte et descend de 0,02 bloc avec son souffle, et celle
de la moto au ralenti tremble avec le moteur : le cavalier ne les suit pas à l'arrêt, il les suit en marche.

Ce que mesure le banc (`MontureSiegeTest`, et les modèles posés au trot, à 6° par tick de virage) :

| Monture | Penché du cavalier | Décalage du point d'attache |
|---|---|---|
| Moto penchée de 22° | 22° autour de l'axe avant | 0,384 bloc de côté, 0,075 bloc plus bas |
| Escalier de 36,5° | 36,5° autour du côté | aucun (sa place suivait déjà le corps posé) |
| Animaux au trot en virage | de 4,5° à 7,5° | 0,11 bloc au plus |
| Véhicules en virage | 3° (le roulis de la caisse) | 0,05 bloc au plus |
| À l'arrêt sur le plat | aucun | aucun (identité au bit près) |

**Test en jeu.** Dans `MontureGameTest`, pour la moto et le cheval : le joueur conduit dans un virage à gauche ; la
correction est lue sur son état de dessin (la moto : son angle est celui du penché dessiné, à 5° près). Deux captures par la
caméra de pilotage, `montures_<id>_12_cavalier_virage_dos` (derrière, comme elle est) et `_13_cavalier_virage_face` (tournée
devant à la souris, puis ramenée). La vue fixe en spectateur de R22 ne convient pas ici : un joueur en spectateur n'est pas
monté, et le client ne dessine pas son propre joueur quand la caméra suit une autre entité. Puis, la monture arrêtée sur le
plat et le penché retombé, le test vérifie qu'il n'y a plus de correction.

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
| `particules`, `particulesParSeconde` | `true`, `16` | La vapeur et la fumée aux repères `smoke_*`, et leur plafond par monture (au plus 80) ; 1.54.0 : ce que soulèvent les roues et les patins (au plus 24 par seconde et par véhicule, 12 par tick pour tous). |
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
  1.53.0 : le sol sous les roues et les patins, l'échappement et le claquement de voile n'y sont plus : ils sont calés sur le
  mouvement (voir « Véhicules sur le vrai sol »).

## Test en jeu (1.50.0)

`MontureGameTest` (seul avec la valeur ONLY `"montures"`, et à la fin du scénario complet) parcourt **toutes les fiches
présentes** : les montures d'essai sur la branche du socle, les vingt une fois livrées. Pour chacune : invoquée au sol,
captures de profil, de trois-quarts et de nuit, montée par un vrai clic droit, caméra derrière et au-dessus, avancer avec
les vraies touches (capture en mouvement et en vue de pilotage), tourner, reculer, un passager à son repère, Maj pour
descendre, `/monture renvoyer` ; poussée contre un mur, elle s'arrête sans le traverser ni le casser. Puis : le traîneau plus
rapide sur la neige que sur la pierre, le chariot à voile plus rapide vent arrière que vent debout et jamais bloqué, une
seule monture active avec une caravane, une monture en double qui disparaît, l'objet d'invocation (acquis au premier usage,
non dépensé), le journal, les commandes, le changement de dimension. Captures : `montures_<id>_1_profil`,
`_2_trois_quarts`, `_3_mouvement`, `_4_pilotage`, `_5_nuit`, `_6_gros_plan` et `_7_relief` (1.53.0), `_8_tete`, `_9_gueule` et `_10_marche` (1.54.5, les animaux), `_11_escalier` (1.54.10, les animaux, en pleine montée d'un escalier, au pas), `_12_cavalier_virage_dos` et `_13_cavalier_virage_face` (1.54.19, la moto et le cheval, le joueur monté en virage), et `montures_journal`. Sur le serveur dédié du scénario
complet, chaque monture est seulement invoquée, montée, conduite et renvoyée (le temps du job).

## Limites (1.50.0)

- Les montures ne nagent pas : elles s'arrêtent au bord de l'eau profonde (et d'un à-pic), et ne s'y invoquent pas.
- Pas de vol, même pour le coureur : ses ailes ne sont qu'animées.
- Les passagers ne conduisent jamais ; un animal n'a qu'une place sauf si sa fiche en donne plus.
- L'icône d'un objet d'invocation est celle livrée par l'équipe de la monture (`textures/item/montures/<id>.png`) : sans
  elle, l'inventaire montre la texture manquante (le journal, lui, montre une selle).
- Les montures ne sont jamais sauvegardées : après un redémarrage du serveur, on les invoque de nouveau (le journal, lui, est
  sauvegardé).

## Le principe Zelda (1.51.0)

Les montures reçoivent ce qui fait vivre le cheval des caravanes (1.44 à 1.47) : on les appelle d'un coup de sifflet, elles
suivent les routes seules, prennent de l'élan, s'attachent à leur cavalier, ont peur, mènent à une destination et
réagissent à tout ce qui leur arrive, par un geste et par leur propre voix. Les mêmes touches et les mêmes gestes que pour
les caravanes ; adapté à chaque sorte : un **animal** (il vit, s'attache, a peur), une **attelée** (le véhicule et ses
bêtes : ce sont elles qui s'attachent, ont peur et parlent), une **autonome** (vapeur, moteur, vent : une machine, qui ne
s'attache pas, n'a pas peur et ne se flatte pas). Les anciennes caravanes ne changent pas.

### Utilisation

- **Le sifflet** (touche « Appeler ma caravane », H, la même que pour les caravanes ; un joueur n'a jamais une caravane et une
  monture à la fois). Un coup : la monture accourt **par le sol** jusqu'à son maître (au trot, au galop de loin), contourne
  les obstacles comme le cheval de caravane, s'arrête près de lui et se tourne vers lui ; une attelée est amenée par ses
  bêtes, une autonome roule seule. Trop loin (plus de `siffletPortee` blocs, 16 de plus dès deux cœurs), enfermée, perdue en
  chemin, ou renvoyée par un changement de dimension : elle **reparaît près de lui**, comme invoquée (un nuage où elle était,
  un où elle arrive). Déjà là : elle répond et le regarde. Quelqu'un à bord : un message.
- **« Suis-moi »** : deux coups de sifflet en 1,5 seconde, à pied. Elle le suit, s'arrête à `suisMoiPres` blocs, repart
  au-delà de `suisMoiLoin`, abandonne au-delà de `suisMoiPerdu` (ou reparaît, si `siffletRejoindre`). Un coup de sifflet,
  ou monter, l'arrête.
- **Les routes** : en la conduisant, la touche Avancer tenue (ou une allure engagée) sans tourner, elle suit seule les
  routes et chemins (les blocs de `#medievalships:caravan_routes` : chemin de terre, gravier, pavés, briques de pierre...),
  virages compris ; Gauche ou Droite reprennent la main tout de suite, la route revient une demi-seconde après. Le HUD montre
  alors le panneau de route et ses chevrons.
- **L'élan** : Sprint à l'allure rapide. Une pointe de vitesse de `eperonSecondes` secondes, jamais au-dessus de
  `vitesseMax` ; une réserve de `eperons` crans qui reviennent un par un (`eperonRecharge` secondes chacun). Sans cran, elle
  refuse (l'animal secoue la tête et s'ébroue, la machine hoquette) et ralentit un instant. Selon la sorte : l'**élan** de
  l'animal (éperons), le **coup de rênes** de l'attelée (un peu moins vif : 0,85), la **surpression** de la vapeur (la
  soupape crache, la pression remonte), le **coup d'accélérateur** du moteur (le régime au maximum), la **rafale** du vent
  (0,9). Le HUD montre les éperons, leur recharge, le refus.
- **Le lien** (animaux et bêtes d'attelage) : la flatter (touche « Flatter le cheval », G, en la conduisant ; ou à pied, Maj
  et clic droit la main vide), la nourrir (clic droit avec sa nourriture, tableau ci-dessous), la conduire (des points à
  chaque bloc fait ensemble). Le lien est gardé **par joueur et par monture** (pas par entité : il la suit d'une invocation à
  l'autre), dans `data/medievalships_montures.dat` du monde. Cinq cœurs, aux seuils de `lienCoeurs` : 2 cœurs, le sifflet
  porte 16 blocs plus loin et elle accourt plus vite ; 3, un cran d'élan de plus ; 4, les crans reviennent plus vite ; 5,
  elle salue son maître qui revient près d'elle à pied. À chaque cœur, elle a un peu moins peur. Les cœurs sont dans le HUD
  et dans le journal (`/monture`), sous chaque monture qui s'attache.
- **Un nom** : une étiquette nommée (clic droit, son propriétaire seulement ; l'étiquette est dépensée), ou
  `/monture nom <nom>` pour la monture invoquée (`/monture nom effacer` l'efface). Le nom est dans les messages et le
  journal.
- **La peur** (animaux et bêtes d'attelage, jamais une autonome) : un monstre à `peurPortee` blocs (de jour comme de nuit),
  une explosion (pas une charge de vent), le feu, le feu des âmes et la lave à 4 blocs, un éclair, un coup reçu (1.54.8) :
  elle se cabre ou fait un écart, ralentit un instant et crie ; un animal sans personne à bord s'enfuit quelques blocs, se
  calme, puis revient (1.54.8, § La fuite). Une caresse la calme (et après un refus, le prochain cran revient deux fois plus
  vite).
- **La destination** : `/monture destination <x> <z>`, `/monture destination maison` (le point de réapparition), ou un compas
  en main en la conduisant (le compas de magnétite : la magnétite ; le compas de récupération : le lieu de la dernière mort).
  En la conduisant vers l'avant, elle y mène seule (au pas dans les virages serrés, en suivant les routes qui y vont) ; la
  boussole du HUD montre le cap et la distance ; arrivée à 5 blocs, elle s'arrête, sonne et l'annonce, et la destination est
  effacée. Chemin barré : elle s'arrête, à vous de mener. Gardée par joueur (une seule), à part de celle des caravanes.
- **Le terrain** : plus lente dans une montée marquée, retenue dans une descente (`pentes`), plus lente dans un gué (`gues`),
  avec les éclaboussures.
- **Les réactions et la vie au repos** : chaque événement a son geste (le rig des montures, `MontureRig.poseCues`, ajouté
  aux allures sans les changer) et sa voix : l'apparition et le renvoi, l'appel, l'arrivée, l'élan, le refus, la caresse, le
  repas, la peur, l'écart, le salut, le départ, l'accélération, le ralentissement, l'arrêt, l'arrivée à destination, le chemin
  barré, le nom, le cœur gagné. Au repos : des gestes de la tête, un souffle ou un craquement de temps en temps.

### Les voix (`MontureVoix`)

Que des événements vanilla et les sons de synthèse du mod (`medievalships:vehicle.*`, `tools/audio/`) : aucun fichier d'un
autre mod. Chaque client les joue (réglages `sons`, `volume`), en couches décalées de quelques ticks, à la tête de l'animal,
de la bête de tête ou à la cheminée. Une fiche peut donner ses propres voix (`"sons": {"appel": "...", "eperon": "..."}`,
une clé par événement : `appel`, `arrivee`, `eperon`, `refus`, `flatte`, `mange`, `peur`, `ebroue`, `depart`, `salut`,
`repos`, `invoque`, `renvoi`) : c'est ainsi qu'une monture d'un autre mod a sa voix ; sinon, une voix par défaut selon sa
sorte (le cri et le souffle de sa fiche ; la vapeur, le moteur ou le vent).

| Monture | Appel | Élan | Refus | Peur | Repas | Caresse |
|---|---|---|---|---|---|---|
| `cheval_mecanique` | `entity.horse.ambient` | `entity.horse.gallop`, souffle | `entity.horse.angry`, souffle | `horse.angry`, ébrouement (synthèse) | `entity.horse.eat` ×3 | hennissement (synthèse) |
| `sanglier_mecanique` | `entity.hoglin.ambient` | `entity.hoglin.angry` | `entity.hoglin.retreat` | `hoglin.angry` aigu | `entity.generic.eat` ×3 | `hoglin.ambient` doux |
| `loup_vapeur` | `entity.wolf.ambient` | `wolf.ambient`, jet de vapeur | `entity.wolf.whine` | `entity.wolf.growl` | `entity.generic.eat` ×3 | `wolf.pant`, `wolf.whine` |
| `ours_mecanique` | `entity.polar_bear.ambient` | `entity.polar_bear.warning` | `entity.polar_bear.hurt` | `polar_bear.warning` | `entity.generic.eat` ×3 | `polar_bear.ambient_baby` |
| `raptor_mecanique` | `entity.ravager.ambient` aigu | `entity.ravager.roar` aigu | `entity.ravager.stunned` | `entity.ravager.hurt` | `entity.generic.eat` ×3 | `entity.sniffer.happy` |
| `smilodon_vapeur` | `entity.cat.purreow` | `entity.cat.hiss` grave, vapeur | `cat.hiss` | `cat.hiss` | `entity.cat.eat` ×3 | `entity.cat.purr` grave |
| `coureur_vapeur` | `entity.parrot.ambient` | `entity.parrot.fly`, `chicken.ambient` | `entity.chicken.hurt` | `parrot.fly`, `chicken.hurt` | `entity.parrot.eat` ×3 | `parrot.ambient` doux |
| `triceratops_mecanique` | `entity.ravager.ambient` grave | `entity.ravager.roar` | `entity.ravager.stunned` | `ravager.roar` | `entity.sniffer.eat` ×3 | `ravager.ambient` doux |
| `chameau_vapeur` | `entity.camel.ambient` | `entity.camel.dash` | `entity.camel.hurt` | `camel.hurt` | `entity.camel.eat` ×3 | `camel.ambient` doux |
| `tortue_mecanique` | `entity.turtle.ambient_land` | `entity.turtle.shamble`, vapeur | `entity.turtle.hurt` | `turtle.hurt` | `entity.generic.eat` ×3 | `turtle.ambient_land` doux |
| `locomobile` | sifflet à vapeur | sifflet, échappement | grondement de pression, vapeur | — | crépitement du foyer, cliquetis | — |
| `moto_vapeur` | double sifflet aigu | échappement, pétarades | passage de vitesse, échappement | — | crépitement du foyer | — |
| `chariot_voile` | cloche, voile | rafale, voile qui claque | bois, cordage | — | — | — |

- **Une attelée parle par ses bêtes** (l'appel, l'arrivée, le refus, la caresse, le repas, la peur, l'ébrouement, le salut,
  le repos : la voix de son animal d'attelage), et le véhicule ajoute la sienne : le claquement des rênes à l'élan et au
  départ, le harnais à l'apparition et au renvoi, le bois au repos.
- **La couche mécanique des animaux**, pour les réactions vives : un jet de vapeur pour une bête à vapeur, des pistons et
  des engrenages pour une bête mécanique (à l'élan, à la peur, au refus, au départ, à l'apparition, au renvoi) ; un repas de
  métal fait le bruit d'une réparation (`entity.iron_golem.repair`).
- L'arrivée à destination ajoute un carillon (`block.amethyst_block.chime`).
- Les sons des pas, du souffle et des moteurs restent ceux de 1.50.0 (« Sons » plus haut) : rien n'y est changé.

### La nourriture (`MontureNourriture`)

Le régime d'une monture est celui de sa bête (une attelée : celui de son animal d'attelage) : **vapeur** si la bête fume
de la vapeur, **mécanique** sinon ; une autonome à vapeur ou à moteur a un **foyer** (elle se ravitaille, sans lien) ; le
chariot à voile ne mange rien. Les crans rendus : 1, ou tous ; « doré » : un cran en plus, dépensé le premier. Le lien
donné : `lienParRepas` fois le facteur.

| Régime | Aliments (crans, lien) |
|---|---|
| mécanique (cheval, ours, raptor, coureur ; charrette, diligence, chariot de manutention) | pépite de fer (1, ×0,75), redstone (1, ×0,75), lingot de fer (1, ×1), bloc de redstone (tous, ×1,5), lingot d'or (tous + doré, ×2), pomme dorée (tous + doré, ×3) |
| vapeur (sanglier, loup, smilodon, tricératops, chameau, tortue ; chariot bâché, chariot marchand, transport blindé, traîneau) | charbon (1, ×1), charbon de bois (1, ×1), bloc de charbon (tous, ×1,5), poudre de blaze (tous + doré, ×2), pomme dorée (tous + doré, ×3) |
| foyer (locomobile, moto à vapeur) | charbon, charbon de bois (1), bloc de charbon (tous), bâton de blaze (tous + doré) ; aucun lien |

Les **gourmandises** de chaque espèce (lien ×1,25 ; la botte de foin rend tous les crans, ×1,75 ; la carotte dorée tous les
crans et un doré, ×2,5) :

| Espèce | Gourmandises |
|---|---|
| `cheval_mecanique` | pomme, carotte, sucre, carotte dorée |
| `sanglier_mecanique` | carotte, betterave, champignon carmin |
| `loup_vapeur` | os, bœuf, porc, mouton, poulet (crus) |
| `ours_mecanique` | baies sucrées, baies lumineuses, saumon, morue |
| `raptor_mecanique` | bœuf, porc, mouton, poulet (crus) |
| `smilodon_vapeur` | morue, saumon, bœuf, mouton |
| `coureur_vapeur` | graines de blé, de pastèque, de citrouille, de betterave |
| `triceratops_mecanique` | blé, botte de foin, fougère |
| `chameau_vapeur` | cactus, blé, botte de foin |
| `tortue_mecanique` | herbes marines, varech |

Une monture qui vient de manger n'a plus faim pendant `repasSecondes` secondes.

### Commandes

| Commande | Qui | Effet |
|---|---|---|
| `/monture destination` | tous | La destination de sa monture. |
| `/monture destination <x> <z>` | tous | La donne (dans sa dimension). |
| `/monture destination maison` | tous | Son point de réapparition. |
| `/monture destination effacer` | tous | L'efface. |
| `/monture nom <nom>` | tous | Nomme la monture invoquée (`effacer`, `aucun` ou `-` : retire le nom). |

### Réglages

Dans `config/medievalships.json`, section `server` → `montures`, à la suite de ceux de 1.50.0 (le serveur décide ; `sons`,
`volume`, `particules`, `vieAuRepos` et `hud` sont lus par chaque client).

| Réglage | Défaut | Effet |
|---|---|---|
| `sifflet` | `true` | Le sifflet des caravanes appelle aussi la monture. |
| `siffletPortee` | `64` | La portée de l'appel par le sol (8 à 256 blocs ; 16 de plus dès 2 cœurs). |
| `siffletRejoindre` | `true` | Trop loin, injoignable, perdue, ou après un changement de dimension : elle reparaît près du joueur (false : un message). |
| `suivreRoutes` | `true` | Elle suit seule les routes et chemins. |
| `eperons` | `4` | Les crans d'élan (0 à 8 ; 0 coupe l'élan). |
| `eperonBoost`, `eperonSecondes`, `eperonRecharge` | `0.35`, `2.5`, `6.0` | La pointe (0 à 1, fois la sorte), sa durée, la recharge d'un cran (secondes). |
| `lien` | `true` | Le lien et ses cœurs. |
| `lienParBloc`, `lienParCaresse`, `lienParRepas` | `0.05`, `1.5`, `4.0` | Les points de lien. |
| `lienCoeurs` | `[25, 75, 160, 300, 500]` | Les seuils des cinq cœurs. |
| `caresseSecondes`, `repasSecondes` | `6`, `15` | Les délais entre deux caresses, entre deux repas. |
| `peur`, `peurPortee` | `true`, `8` | La peur, et la portée d'un monstre (2 à 32 blocs). |
| `fuite`, `fuiteDistance`, `fuiteSecondes`, `fuiteCalmeSecondes` | `true`, `12`, `5`, `3` | 1.54.8 : la fuite d'un animal effrayé sans cavalier ; sa distance au plus (0 à 32 blocs, moins d'un bloc la coupe), sa durée au galop au plus (0,5 à 20 s), le temps de se calmer (0 à 30 s) ; § La fuite. |
| `destination` | `true` | Elle mène vers la destination de son maître. |
| `suisMoi`, `suisMoiPres`, `suisMoiLoin`, `suisMoiPerdu` | `true`, `4`, `7`, `48` | Le « suis-moi » et ses distances. |
| `pentes`, `pentesRalentissement` | `true`, `0.4` | Les pentes. |
| `gues`, `guesVitesse` | `true`, `0.6` | Les gués (0,2 à 1). |
| `vieAuRepos` | `true` | Client : gestes et sons discrets au repos. |
| `hud` | `true` | Client : le HUD de conduite (allure, éperons, route, cœurs, boussole). |

### API et événements (`fr.medievalships.monture.MontureVies`)

Côté serveur :

| Méthode | Effet |
|---|---|
| `call(player)`, `follow(player)` | Le sifflet et le « suis-moi » sans message ; vrai si elle part, si elle le suit. |
| `pet(player)` | Le conducteur flatte sa monture ; faux si rien ne s'est passé. |
| `setDestination(server, player, world, x, z, Source.API)` | Donne une destination (et le dit au joueur). |
| `label(mount)` | Son nom pour un message (« Brindille », « Votre cheval mécanique »). |
| `MontureData.get(server)` : `lien(uuid, id)`, `addBond(uuid, id, points, seuils)`, `name(uuid, id, nom)`, `destination(uuid)`, `clearDestination(uuid)` | Le lien, le nom, la destination gardés. |
| `mount.vie()` : `coeurs()`, `nom()`, `appelee()`, `suit()`, `fuit()` (1.54.8) | Ce qu'elle vit maintenant. |

| Événement | Quand |
|---|---|
| `WHISTLED (owner, mount, reponse)` | Un coup de sifflet : `vient`, `deja_la`, `reparait`, `trop_loin`, `a_bord`, `suit`, `arret`, `desactive`. |
| `SPURRED (mount, driver, refused)` | Un élan, ou un refus. |
| `CARED (mount, player, soin, hearts)` | `caresse`, `calme`, `repas`, `nom` ; les cœurs gagnés. |
| `SPOOKED (mount, cause, x, y, z)` | `monstre`, `feu`, `eclair`, `explosion`, `coup` (1.54.8 : un coup reçu). |
| `ARRIVED (mount, player, quoi)` | `appel` (arrivée près de son maître), `destination`, `retour` (1.54.8 : revenue près de son maître après une fuite). |
| `HEART_GAINED (mount, owner, coeurs, raison)` | `route`, `caresse`, `repas`. |

```java
// Une quête « apprivoiser » : cinq cœurs avec n'importe quelle monture
MontureVies.HEART_GAINED.register((mount, owner, coeurs, raison) -> {
    if (coeurs >= 5) quetes.valider(owner, "monture_fidele");
});
// Un PNJ guide donne la destination de son village
MontureVies.setDestination(server, player, World.OVERWORLD, 1200.5, -340.5, MontureVies.Source.API);
```

### Architecture

- **Java pur, testé par JUnit** (`core/monture`) : `MontureCompagnon` (l'élan, la route, la peur, la pente, l'appel, le
  suivi, les soins, autour des classes des caravanes utilisées telles quelles : `CaravanSpurs`, `CaravanRoadFollow`,
  `CaravanRouteAssist`, `CaravanCall`, `CaravanFollow`, `HorseFear`, `HorseCare`, `HorseBond`, `CaravanSlope`, `CaravanFord`),
  `MontureLiens` (le lien par joueur et son JSON), `MontureNourriture`, `MontureVoix`, `MontureSignal` (la réaction et
  l'état de conduite empaqueté), `MontureFuite` (1.54.8 : la fuite) ; `MontureRig.poseCues` (les gestes, à la fin de la pose, additifs et bornés).
- **La colle** : `MontureVie` (une par monture : avant son mouvement, la conduite ; après, le lien, les réactions, la
  synchronisation), `MontureVies` (le sifflet, branché sur celui des caravanes par `CaravanWhistle.mounts`, les commandes,
  les événements), quelques lignes marquées dans `MontureEntity`. Cinq valeurs synchronisées seulement : la dernière réaction
  et son tick, l'état de conduite, le niveau du lien, la destination.
- **Le client** : `MontureVieClient` (voix, particules, pente et gué pour les gestes, la caresse, le journal des liens,
  l'adieu), `MontureHud` (le HUD, à l'image de celui des caravanes).

### Test en jeu

`MontureVieGameTest`, appelé par `MontureGameTest` juste après le changement de dimension, sur un animal
(`cheval_mecanique`), une attelée (`charrette_voyage`) et une autonome (`locomobile`), avec les vraies touches : la monture
renvoyée par le changement de dimension reparaît au sifflet ; elle accourt par le sol et arrive ; deux coups, elle suit son
maître qui s'éloigne ; un coup, elle s'arrête ; trop loin, elle reparaît près de lui ; un monstre et le feu des âmes
l'effraient (jamais l'autonome) ; 1.54.8 : un coup (simulé, sans dégât) fait détaler l'animal, qui se calme et revient
près de son maître, puis un second coup et le sifflet le calment aussitôt ; l'attelée se cabre sur place, l'autonome ne
bouge pas ; elle mange sa nourriture et gagne un cœur, que le journal du client reçoit ; une
étiquette, puis `/monture nom`, la nomment ; Maj et clic droit la flattent (pas l'autonome) ; en la conduisant, Sprint à
l'allure rapide donne l'élan sous la vitesse plafond, puis, sans cran, le refus, que la touche « Flatter » calme ;
`/monture destination` la mène et l'arrête à l'arrivée (la boussole du HUD) ; la route en L est suivie seule, virage compris
(le panneau de route du HUD) ; chaque fois, la réaction reçue par le client ; l'adieu au renvoi. Sur le serveur dédié :
l'animal entier sauf la peur et la route (mais avec la fuite, 1.54.8), l'attelée et l'autonome au sifflet seulement.

### Ce qui n'est pas fait (1.51.0)

- La peur des explosions et des éclairs, les pentes, les gués et le salut à cinq cœurs ne sont vérifiés que par JUnit
  (la couche pure) : le test en jeu ne fait ni explosion, ni orage, ni relief, ni gué. Le compas en main non plus.
- Les identifiants des sons vanilla de la table sont vérifiés contre le jeu par le test JUnit de `MontureVoix` sous Gradle
  seulement ; aucune voix n'est écoutée par un test.
- Pas de recherche de chemin au long cours : l'appel et le suivi vont droit vers le maître en contournant les obstacles
  proches (comme le cheval de caravane) ; bloquée, elle reparaît près de lui.
- La destination des montures est à part de celle des caravanes (`/caravane destination` ne mène pas une monture).
- Aucun son nouveau : les événements vanilla et la synthèse déjà livrée.

## La fuite (1.54.8)

Dans Zelda, un cheval effrayé détale quelques blocs à l'opposé de la menace, se calme, puis revient vers son maître, ou
l'attend s'il n'en a pas. Les montures font de même. Jusqu'en 1.54.7, une monture effrayée sans cavalier se cabrait et
criait sur place.

### Ce qu'on voit

- Un **animal** sans personne à bord prend peur : il se cabre et crie (comme avant), puis **détale au galop** à l'opposé de
  ce qui l'a effrayé, tête haute, oreilles couchées, queue levée. Son maître, s'il est à portée du sifflet, le lit dans la
  barre d'action : « Brindille prend peur et s'enfuit. ».
- Il va **par le sol** et **contourne** ce qui le gêne, comme quand il accourt au sifflet. Si la menace est devant lui, il
  fait volte-face au pas avant de galoper.
- Au bout de quelques blocs, il **s'arrête** sur son élan, s'ébroue et **se calme** (3 secondes par défaut).
- Une fois calmé, il cherche son maître du regard et **revient** près de lui. C'est un appel discret, sans coup de sifflet ;
  à l'arrivée : « Brindille n'a plus peur et revient près de vous. ». S'il était appelé ou suivait son maître, il reprend
  l'appel ou le suivi.
- **Sans maître**, il **attend** où il s'est arrêté : son maître est hors ligne, dans un autre monde ou hors de portée du
  sifflet. Revenir à pied, siffler ou monter le reprend.
- **Le sifflet** (un coup : il vient ; deux : il suit) ou **une caresse** le calment aussitôt. Monter dessus aussi : la
  fuite est oubliée.
- Une nouvelle frayeur pendant qu'il détale le détourne : il fuit la nouvelle menace, sans aller plus loin ni plus
  longtemps. Pendant qu'il se calme ou revient, elle le fait repartir.

### Ce qui fait peur

Les peurs de 1.51.0 sont inchangées (réglage `peur`) :

- un monstre à `peurPortee` blocs ;
- le feu, le feu des âmes et la lave à 4 blocs ;
- un éclair ;
- une explosion.

Une peur s'ajoute : **un coup reçu**. Il peut venir :

- d'un joueur qui la frappe (clic gauche, par l'événement `AttackEntityCallback` de Fabric ; jamais son cavalier, ni un
  spectateur) ;
- de tout ce qui l'atteint par le `damage` du jeu avec un attaquant, une entité ou une position derrière, par exemple
  `/damage` avec une source ou un autre mod (pas le feu, la noyade ni une chute).

Les projectiles la traversent toujours (`canBeHitByProjectile` faux). Elle reste **invulnérable** : un coup l'effraie mais
ne la blesse jamais. Seuls `/kill` et le renvoi la font partir. Le coup donne l'événement `SPOOKED` avec la cause `coup`.

### Qui fuit

- **Un animal** sans personne à bord, et seulement lui. Il ne fuit pas pendant que le test en jeu le fait rouler seul
  (`testDrive`).
- **L'attelée ne part pas avec ses bêtes.** Ce sont elles qui ont peur : elles se cabrent et crient dans leurs traits (la
  frayeur et l'écart de 1.51.0), mais le véhicule reste où on l'a laissé, pour trois raisons :
  - **Le corps** : une attelée est un seul corps rigide, long, au grand rayon de braquage. L'évitement par rayons de
    l'appel est fait pour un corps de cheval qui tourne presque sur place : une charrette lancée au galop se coincerait
    entre deux arbres ou finirait au fond d'un fossé.
  - **Ce qu'elle porte** : souvent un chargement et des places. Un véhicule garé qui part seul parce qu'un zombie passe,
    c'est un chargement à rechercher, et un joueur qui allait monter laissé sur place.
  - **Ce qu'on attend d'un véhicule** : qu'il reste où on l'a laissé, comme un bateau ou un wagonnet. Le retour par
    l'appel est d'ailleurs le cas le plus faible pour un véhicule : bloqué, il ne pourrait qu'attendre là où il s'est
    arrêté.
- **L'autonome** n'a jamais peur, donc ne fuit jamais.

### Bornes

- **Distance et durée** :
  - au plus `fuiteDistance` blocs (12) de là où la fuite a commencé ;
  - au plus `fuiteSecondes` secondes au galop (5) ;
  - puis `fuiteCalmeSecondes` secondes pour se calmer (3).

  Une fiche d'animal peut avoir les siennes : `"fuite": {"distance": 8, "secondes": 4}` (0 à 32 blocs, 0,5 à 20 s). Sur une
  attelée ou une autonome, le champ est ignoré, avec une remarque au chargement. Une distance de moins d'un bloc coupe la
  fuite, comme `fuite` à `false`.
- **Le sifflet** : jamais plus loin de son maître que la portée du sifflet (`siffletPortee`, avec le lien) moins 8 blocs.
  Elle s'arrête avant, et le sifflet l'atteint toujours par le sol.
- **Le lien** : la distance et le temps de se calmer sont multipliés par le courage du lien. Il vaut 1 sans cœur, et
  0,08 de moins par cœur (0,6 à cinq cœurs). Un cheval très attaché s'enfuit 7 blocs au lieu de 12 et se calme en
  1,8 s.
- **Le terrain**, avec les limites de la conduite :
  - jamais dans l'eau profonde, dans la lave ni par un à-pic de plus de deux blocs ;
  - le cap est choisi par les rayons de l'appel (`CaravanRouteAssist.chooseHeading`), depuis l'opposé de la menace ;
  - le mouvement garde ses propres refus (l'eau profonde, le bord d'un à-pic, un mur).

  Si elle est arrêtée 6 ticks de suite, la fuite finit là. Sans aucun chemin (eau, à-pic ou mur de tous côtés), elle
  reste acculée sur place, se calme, et revient si elle le peut.
- **L'allure** : le galop de sa fiche, adapté au terrain comme celui de l'appel ; le pas le temps de tourner de plus de
  60°. Elle cesse de galoper à sa distance d'arrêt (sa vitesse et son freinage, `MontureMotion.brake`) et finit sur son
  élan à la borne.

**Ce que mesurent les essais** (la couche pure, sol plat, la menace à 4 blocs sur son flanc, borne de 12 blocs) :

- les dix animaux livrés s'arrêtent entre 11,8 et 12,2 blocs, après 38 à 84 ticks de galop (84 pour la tortue) et
  60 ticks de calme ;
- elles s'écartent de 4 à 9° de l'axe opposé à la menace (15° au plus avec cinq cœurs) ;
- avec cinq cœurs (borne de 7,2 blocs), elles s'arrêtent entre 7,1 et 7,4 blocs ;
- le retour vers son maître, qui l'a frappée à 3 blocs derrière elle, prend 71 ticks pour le cheval, 63 pour le loup et
  179 pour la tortue ; chacun s'arrête à moins de 4 blocs de lui.

### Le client

Le bit 27 de l'état de conduite (`MontureSignal.fleeing`) est vrai pendant qu'elle détale. `MontureVieClient` l'adoucit,
et `MontureRig.poseCues` ajoute aux allures, sur les animaux seulement :

- le cou relevé de 14° et la tête de 6° ;
- les oreilles couchées de 22° ;
- la queue levée de 14°.

Toutes ces valeurs restent sous les bornes du contrat. Le galop vient de lui-même avec la vitesse. Les voix sont celles qui
existent : la frayeur en partant, l'arrêt en s'ébrouant, l'appel en cherchant son maître, l'arrivée.

### Le serveur

Rien ne tourne par tick hors d'une fuite. Les frayeurs viennent des balayages qui existaient déjà :

- les monstres tous les 10 ticks ;
- le feu tous les 20 ;
- l'éclair tous les 2 ;
- l'explosion et le coup quand ils arrivent.

La branche de la fuite ne tourne que pendant une fuite : un choix de cap tous les 10 ticks, avec la sonde du sol de
l'appel. Le code est le même en solo et en dédié (côté serveur ; le client ne reçoit qu'un bit). Les compteurs
`MontureVies.flights` et `returns`, et ceux de `MontureCompagnon` (`coups`, `fuites`, `retours`, `apaisees`), servent
aux tests.

### Vérifié, et ce qui ne l'est pas

- **JUnit** : `MontureFuiteTest` (la couche pure) vérifie :
  - la direction à l'opposé de la menace ;
  - la borne de distance et celle du sifflet ;
  - la durée d'une fuite lente ;
  - l'eau profonde et l'à-pic refusés, acculée sans chemin ;
  - le retour vers le maître, ou l'attente sans lui ;
  - le sifflet et la caresse qui la calment ;
  - l'appel ou le suivi repris ;
  - une nouvelle frayeur qui la détourne ;
  - le lien, la fiche et les réglages qui la bornent ;
  - seul un animal sans personne à bord.

  `MontureRigCuesTest` vérifie la tête haute, dans les bornes, et les véhicules inchangés.
- **En jeu** (`MontureVieGameTest`, en solo, et en dédié pour l'animal), un coup est simulé comme le jeu l'appelle (le
  `damage` d'un coup de son maître), sans orage ni explosion :
  - l'animal s'éloigne, se calme et revient près de son maître ;
  - un second coup puis le sifflet le calment ;
  - l'attelée se cabre sans bouger ;
  - l'autonome ne réagit pas.

  Ce code ne se compile qu'en intégration, comme l'entité et le client : son premier passage est celui de la CI.
- **Pas vérifié en jeu** :
  - le clic gauche d'un vrai joueur (le test appelle `damage`) ;
  - la fuite devant un monstre, le feu, un éclair ou une explosion (le test de la peur coupe la fuite pour garder la
    monture sur place) ;
  - la fuite près de l'eau ou d'un à-pic réels (JUnit seulement) ;
  - la pose de fuite à l'œil.
