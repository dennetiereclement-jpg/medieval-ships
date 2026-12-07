# Medieval Ships — navires médiévaux navigables (Fabric 1.21.11)

![Galère](docs/preview.png)
![Grand galion](docs/preview_galleon.png)
![Grand vaisseau de guerre](docs/preview_warship.png)
![Galère rouge, bateau à roue à vapeur, voilier elfique](docs/comparaison_nouveaux_navires.png)
![Dirigeable steampunk](docs/preview_steampunk_airship.png)

Six navires, un **dirigeable volant** et le **Nautilus**, un sous-marin dont on parcourt les salles en
plongée. Ce sont de **véritables entités**, pas des constructions en blocs :

| | Galère médiévale | Grand galion | Grand vaisseau de guerre |
|---|---|---|---|
| Objet / commande | *Galère médiévale*, `galley` | *Grand galion*, `galleon` | *Grand vaisseau de guerre*, `warship` |
| Taille | 20 blocs (22 hors tout), 5 de large, mât de 13 blocs | 35 blocs (43 avec beaupré et balcon), 9 de large, 28 de haut | 55 blocs (≈ 67 avec beaupré et galeries), 13 de large, coque de 12 blocs, 42 de haut |
| Propulsion | 16 rames + voile latine | 3 mâts, voiles carrées gonflées, latine, 2 focs | 3 mâts à 3 voiles carrées chacun, latine d'artimon, 3 focs, civadière |
| Places assises | 9 (barreur + 8 bancs) | 16 (barre, pont, gaillards avant et arrière, grande cabine) | 24 (barre, 12 affûts de canon du pont, gaillard d'avant, gaillard d'arrière, dunette, grande cabine) |
| Maniement | vif : accélère vite, pivote presque sur place | lourd : lente accélération, forte inertie, larges virages | très lourd : ≈ 17 s pour prendre son allure, > 40 blocs d'erre, très larges virages |
| Particularités | rames animées, tente de poupe | grande cabine et balcon accessibles, escaliers, dunette au toit rouge, sabords décoratifs, drapeaux à emblème | 3 ponts (pont principal, gaillard d'arrière, dunette) + gaillard d'avant, grande cabine accessible, 58 canons décoratifs (prêts pour le combat), haute poupe à trois étages de fenêtres et galeries, écume à la proue |

| | Galère médiévale rouge | Bateau à roue à vapeur | Voilier elfique |
|---|---|---|---|
| Objet / commande | *Galère médiévale rouge*, `medieval_galley` | *Bateau à roue à vapeur*, `steam_paddleboat` | *Voilier elfique*, `elven_sailboat` |
| Taille | 28 blocs hors tout (coque de 26), 5 de large, coque de 3 blocs, 15 de haut | 22 blocs, 8 de large (12 avec les roues), coque de 5 blocs, 12 de haut | 30 blocs hors tout (coque de 24), 6 de large, coque de 4 blocs, 21 de haut |
| Propulsion | 24 rames + grande voile carrée rayée rouge et blanc | machine à vapeur : une roue à aubes de chaque côté, deux cheminées | un grand mât, trois voiles triangulaires |
| Places assises | 10 (barreur + 8 bancs de nage + proue) | 8 (barre, bancs le long du rouf, 2 servants de canon, poupe) | 8 (barre, 6 bancs à coussins, proue) |
| Maniement | vive et maniable : accélère vite, vire court, les rames la font pivoter à l'arrêt | accélération progressive, très maniable à basse vitesse, bonne marche arrière, pas de voile à carguer | rapide et fluide : grande vitesse, longue erre, virages doux |
| Particularités | coque en croissant, tête de dragon sculptée à la proue et sa queue enroulée à la poupe, 28 boucliers ronds à croix blanche, drapeau rouge à croix blanche | coque blindée rivetée, proue renforcée à éperon, rouf aux fenêtres éclairées, roues qui tournent avec la vitesse (en arrière en marche arrière), fumée des cheminées, écume et gerbes à la roue, battement de la machine, 2 canons en laiton, rambarde à lanternes | coque turquoise et or, gemmes lumineuses, longue proue sculptée en volute avec sa lanterne, poupe recourbée, rose des vents dorée et croissant de lune brodés sur les voiles, volutes et ailes dorées, lanternes qui se balancent |

| | Dirigeable steampunk |
|---|---|
| Objet / commande | *Dirigeable steampunk*, `steampunk_airship` |
| Taille | ballon de 19 × 8,5 blocs, nacelle de 15 × 3,6 blocs suspendue 5 blocs dessous, 27 blocs hors tout, 18 de haut |
| Propulsion | **il vole** : hélice arrière en bois (tourne avec la vitesse), ailerons qui braquent dans les virages et suivent la montée ou la descente |
| Places assises | 6 (pilote + 5 passagers) ; on peut aussi marcher sur le pont de la nacelle en vol |
| Maniement | un dirigeable, pas un avion : accélération et virages lents, inertie, montée et descente progressives, **vol stationnaire**, l'altitude se maintient seule, plafond réglable |
| Particularités | se pose au-dessus du sol, de l'eau ou d'un toit (clic droit), ne traverse ni le relief ni les bâtiments ; pilote automatique en **3D** sur des itinéraires aériens (décollage, altitude de croisière au-dessus du relief, descente aux escales, cap à l'escale) ; fumée d'échappement, bruit d'hélice, de vent, de moteur et de bois |

| | Le Vieux Corsaire |
|---|---|
| Objet / commande | *Le Vieux Corsaire*, `old_corsair` |
| Taille | coque de 42 blocs (53 avec le beaupré), 10 de large, coque de 9 blocs (quille à la lisse), 38 de haut au grand mât |
| Propulsion | brick à deux mâts : basse voile, hunier et perroquet carrés sur chaque mât (grand-voile ferlée), brigantine, 2 focs, voile d'étai ; voiles brique délavées et rapiécées |
| Places assises | 23 (barre du gaillard d'arrière + bancs et chaises de la salle commune, chaise du bureau du capitaine, tabourets, bancs du pont) |
| Maniement | lourd : lente accélération, forte inertie, larges virages ; voiles carguées à l'arrêt |
| Particularités | vieux navire pirate rapiécé (bordages remplacés, tôles rivetées), pavillons noirs à tête de mort, lanternes ; **intérieur complet où l'on marche en naviguant** : pont principal, gaillard d'arrière, cabine du capitaine, salle commune, cuisine (foyer qui crépite et fume), coursive, postes d'équipage, cale sèche sous la flottaison ; 5 portes ; mobilier des mods de décoration du joueur ; voir [docs/CORSAIR_PLAN.md](docs/CORSAIR_PLAN.md) |

| | Le Léviathan des Cieux |
|---|---|
| Objet / commande | *Le Léviathan des Cieux*, `sky_leviathan` |
| Taille | 65 blocs de la pointe avant à la pointe arrière (67 avec les ailerons), ballon de 52 × 24 × 20 blocs, navire pirate suspendu de 35 blocs (45 avec la poulaine et le beaupré) et 10 de large, 48 de haut avec le pavillon |
| Propulsion | **il vole** : machine à vapeur, ailerons noirs en aile de chauve-souris (gouvernail et profondeur) |
| Places assises | 26 (barre du château arrière + bancs, chaises, fauteuils et tabourets des pièces) ; on marche partout à bord en vol |
| Particularités | **intérieur complet** : pont principal, salle commune, cabine du capitaine, salle des cartes, coursive, poste d'équipage, cambuse, magasin, cale, **salle des machines** (chaudière, pistons et engrenages animés, vapeur, sons), tour à échelle jusqu'au pont d'observation au sommet du ballon ; mobilier des mods de décoration du joueur ; pilote automatique **3D** ; voir [docs/LEVIATHAN_PLAN.md](docs/LEVIATHAN_PLAN.md) |

| | Nautilus — Sous-marin du capitaine Nemo |
|---|---|
| Objet / commande | *Nautilus — Sous-marin du capitaine Nemo*, `nautilus` |
| Taille | 96 blocs de l'éperon à la queue, 14 de large, 17 de haut (quille au projecteur) |
| Propulsion | **il plonge** : hélice, ballasts (Ctrl plonger, Espace remonter), tient sa profondeur seul, jusqu'à 120 blocs |
| Places assises | 28 (barre de la timonerie + 27 chaises, fauteuils et canapés) |
| Particularités | **intérieur complet où l'on marche pendant qu'il navigue et plonge, au sec** : salle à manger, bibliothèque, grand salon (orgue, baies à panneaux de fer), cabines de Nemo et d'Aronnax, timonerie surmontée de la lanterne du projecteur, coursives, escalier en colimaçon, échelles, cuisine, équipage, cales, salle des machines (piles, moteur animé), **sas** qui se remplit et se vide, canot détachable, double fond ; 17 portes étanches animées ; projecteur à faisceau ; mobilier tiré des mods de décoration du joueur s'ils sont installés ; pilote automatique **3D sous-marin** |

Le Nautilus a son guide : [docs/NAUTILUS.md](docs/NAUTILUS.md) (plan des salles, équipements,
commandes `/ship nautilus`, itinéraires sous-marins, mobilier utilisé).

Pilotage du dirigeable : Z/S vitesse, Q/D cap, **Espace monter, Ctrl descendre** (relâchées : il
garde son altitude), Maj quitter le poste ; le tableau de bord du pilote affiche vitesse, altitude,
moteur et pilote automatique. Voir [docs/COMMANDES.md](docs/COMMANDES.md) pour les
itinéraires aériens et [docs/comparaison_dirigeable.png](docs/comparaison_dirigeable.png) pour la
comparaison avec l'image de référence.

Le grand vaisseau de guerre s'appelle aussi `grand_warship` dans les commandes ; son
identifiant interne reste `warship` (navires déjà posés, sauvegardes et configuration intacts).

Pour tous :

* objet dans l'inventaire créatif (onglet *Navires médiévaux* et *Outils*), clic droit sur
  l'eau pour le mettre à l'eau (vérification de la place disponible) ;
* flottaison, inertie, accélération progressive, virages fluides avec perte de vitesse,
  collisions avec le terrain, les quais et les autres navires, impossible de naviguer sur terre ;
* pilotage à la barre (Z/S/Q/D, Espace/Ctrl pour les trois allures, Maj pour quitter) ;
* **marche libre sur le pont pendant la navigation**, collisions multi-volumes (on ne traverse
  ni le pont, ni la coque, ni les châteaux, même en sautant, y compris avec Lithium) ;
* animations synchronisées : voiles au vent et carguées à l'arrêt, barre/gouvernail,
  drapeaux, roulis (+ rames pour la galère) ;
* **pilote automatique PNJ** adapté à chaque navire : itinéraires, escales, aller-retour,
  annonces, évitement d'obstacles, ferries qui continuent sans joueur et reprennent après un
  redémarrage ;
* commandes `/ship` pour les administrateurs ;
* aucune dépendance autre que Fabric API (ni GeckoLib, ni Valkyrien Skies, ni Eureka),
  aucune apparition naturelle.

## Fonctions communes à tous les vaisseaux

* **Aperçu de placement** : en tenant l'objet d'un vaisseau, une silhouette translucide du vaisseau
  apparaît là où le clic droit le posera, orientée comme vous regardez, **verte** s'il y a la place,
  **rouge** sinon, **grise** si la configuration du serveur ne vous permet pas de placer ce vaisseau.
  Elle vient du même calcul que le serveur, à partir du même point (le milieu de la face visée) et du
  même cap (arrondi à 2°), avec le même contrôle d'espace (relief, bâtiments, autres coques) : vert,
  le vaisseau est posé exactement là ; rouge, rien n'est posé et l'objet est gardé. Seule la coque est
  dessinée (ni pièces, ni meubles), seulement pour le joueur qui tient l'objet, et le contrôle n'est
  refait que si la visée change.
* **Tableau de bord du pilote** (en haut à gauche, en français) : vitesse, altitude et hauteur sous la
  quille, montée / descente / palier, profondeur (Nautilus), état du moteur et allure, état du pilote
  automatique, limite de vitesse fixée par un administrateur, touches (celles de *vos* options, quel
  que soit le clavier). Seul le joueur à la barre le voit (et, quand le pilote automatique emmène le
  vaisseau vers une destination, le joueur resté près de la barre) : rien pour les passagers.
* **Inclinaison en virage** des aéronefs, proportionnelle à la vitesse et au taux de virage (virage
  coordonné), purement visuelle : collisions, ponts, pièces et passagers restent à plat, et l'angle
  est borné pour qu'aucun endroit où l'on marche ne paraisse à plus d'un demi-bloc de sa position
  réelle (≈ 6° pour le dirigeable steampunk, ≈ 1° pour l'immense Léviathan des Cieux). Réglable par
  vaisseau dans la configuration du serveur (`bankAngle` du bloc `flight`, 0 = désactivé), qui
  s'applique à tous les joueurs. Un joueur debout ou qui marche sur le pont
  pendant les virages reste sur le pont (testé en jeu sur le dirigeable steampunk et le Léviathan).
* **Permissions de placement** : `placeRequiresAdmin` (tous les vaisseaux réservés aux
  administrateurs), `placeAdminOnly` (certains vaisseaux seulement, ex. `["sky_leviathan"]`),
  `placeAllowedPlayers` (joueurs autorisés malgré tout). `/ship` et la récupération d'un navire
  restent réservés aux administrateurs. Le serveur envoie à chaque joueur, à la connexion et après
  `/ship reload`, les réglages qui changent ce qu'il voit (ces permissions, le plafond d'altitude de
  l'aperçu, `bankAngle`, les vitesses des allures du tableau de bord) : sur un serveur dédié, c'est la
  configuration du serveur qui compte, pas celle du joueur.
* **Destinations** pour le pilote automatique, en plus des itinéraires : `/ship goto <x y z>`,
  `/ship goto destination <nom>`, `/ship goto visee`, destinations enregistrées
  (`/ship destination add|remove|list`), et pour **les joueurs à bord** `/pilote goto …`,
  `/pilote stop`, `/pilote destinations`. Le vaisseau y va seul (évitement des obstacles, altitude
  au-dessus du relief et des bâtiments, ralentissement à l'approche, arrêt sur le point, un aéronef se
  pose à sa garde au-dessus du sol), et un clic droit sur la barre rend la main. Un navire ne va que sur
  l'eau (un point à terre est ramené à l'eau libre la plus proche, à 32 blocs au plus, sinon refusé) ;
  une destination que le vaisseau ne peut pas atteindre est abandonnée (« destination inaccessible »).
  Le trajet donné par un joueur ne charge aucun chunk (ce sont les joueurs à bord qui les chargent) et
  s'arrête si plus personne n'est à bord pendant 10 s : on ne peut pas envoyer au loin le vaisseau d'un
  autre. Un joueur ne peut pas dérouter un ferry (même arrêté par `/ship ai disable`) ni passer outre le
  joueur qui tient la barre ; 1000 blocs au plus par défaut. Détails :
  [docs/COMMANDES.md](docs/COMMANDES.md#destinations-aller-à-un-point).
* **Intérieurs praticables en vol** : on marche sur les ponts et dans les pièces pendant que le
  vaisseau vole ou navigue grâce au système du mod (grille intérieure de collisions qui suit la coque,
  transport des joueurs et des entités à bord), **pas** Valkyrien Skies, qui n'est ni requis ni utilisé.
* **Scénarios de quêtes / PNJ (Easy NPC, blocs de commande, fonctions), sans Java** : un PNJ fait
  apparaître un vaisseau à la première escale d'un itinéraire, déjà affecté et amarré en attente de
  l'ordre (`/ship spawn <type> route <nom> wait named "Le Faucon"`), des escales « sur ordre »
  (`/ship route addstop <nom> hold …`), le départ sur ordre (`/ship as "Le Faucon" route depart`), des
  conditions pour `/execute if` (`ship "Le Faucon" aboard @a`, `at <n°>`, `docked`, `holding`, `sailing`,
  `empty`), des commandes exécutées à l'arrivée à une escale (`/ship route onarrive`, réservées aux
  administrateurs et exécutées avec leur seul niveau de permission), le débarquement de tous les joueurs
  sur le quai le plus proche (`/ship disembark`), et la fin du voyage d'un itinéraire `once` / `return`
  (`/ship route end <nom> stay|despawn|despawn_item`). Valable pour tous les vaisseaux, mer, air et
  Nautilus. Exemple complet dans
  [docs/COMMANDES.md](docs/COMMANDES.md#scénarios-de-quêtes--pnj).

La version 1.43.0 améliore les **caravanes** (`medieval-ships-1.43.0.jar`). Chaque joueur a une **malle de voyage**
commune à ses dix caravanes et sauvegardée avec le monde : **Maj + clic droit** sur la caravane (ou son cheval), ou la
touche **Inventaire** une fois assis, ouvre un coffre « Malle — <caravane> » de 3 rangées (réglable de 1 à 6), partagé en
direct avec les passagers autorisés, fermé dès que la caravane est renvoyée ou que l'on s'éloigne, sans jamais rien lâcher
au sol (API `CaravanApi.trunk`). La **porte arrière** s'ouvre et se referme avec un battement amorti et les sons de porte
en bois quand la malle est ouverte, quand un passager monte ou descend, et quand le propriétaire s'approche de l'arrière
(battants `porte*` déclarés par le champ `doors` du descripteur). Les **routes** accélèrent l'attelage (chemins, pavés,
briques de pierre, planches des ponts… : × 1,2) et le **sable**, la neige profonde ou la boue le ralentissent (× 0,7),
selon deux tags de blocs modifiables par datapack, avec un petit signe à côté des fers du HUD. La **caméra de pilotage**
des caravanes cadre la caravane de près, depuis un angle de conducteur, avec la route devant le cheval visible par-dessus
le toit. Voir
[docs/CARAVANES.md](docs/CARAVANES.md#malle-porte-routes-et-caméra-1430).

La version 1.42.0 ajoute une **caméra de pilotage** et une **ambiance sonore** à tous les véhicules, et **10 caravanes
de voyage** pilotables (`medieval-ships-1.42.0.jar`). À la barre de n'importe quel navire (ou sur la banquette d'une
caravane), la caméra passe derrière et au-dessus du véhicule, à une distance calculée sur sa taille ; **clic gauche
maintenu** = tour libre à 360° sans changer de cap, retour progressif au relâché, **molette** = zoom, collisions avec le
décor, sortie qui rend la vue d'origine ; les passagers gardent leur caméra. Chaque navire et chaque caravane joue des sons
spatialisés selon sa taille, son matériau et sa propulsion (clapotis, craquements, cordages, voiles, machines à vapeur,
souffles fantômes, sabots, roues…), qui suivent la vitesse, les virages et la mer. Les caravanes (royale, guerrier,
druide, arcanique, ingénieur, industrielle, ruines, corsaire, archimage, chasseur de dragons) sont des montures
invoquées par un objet, tirées par un cheval armé (modèle et animations du mod de chevaux installé s'il est présent,
sinon un cheval de secours), à cinq places (cocher + quatre passagers), avec attelage articulé, accélération et
freinage progressifs. **Trois allures** façon Zelda (pas, trot, galop) : un appui sur Avancer = allure suivante, sur
Reculer = allure précédente (maintenu à l'arrêt = recul ; réglage `caravanes.gearMode` = `"paliers"` ou `"maintenir"`),
fers à cheval dans le HUD ; à chaque changement le cocher fait claquer ou tire les rênes et lance une phrase dans une bulle
(« Hue ! », « Au galop ! », « Hooo ! »…) avec claquement de langue, sifflement ou « ho » grave, le cheval réagit (coup de
tête, petit cabrage, ébrouement) et la caisse bascule. Suspension, lanternes en pendule, bagages et tissus suivent
l'allure ; chaque sabot sonne au sol. **Lanternes** vanilla (classiques, d'âme, de cuivre) suspendues à leur chaîne avec
halo, et déco des mods installés (Farmer's Delight, Furnish) rendue à l'exécution, avec repli vanilla ; commandes
`/caravane …` et API `fr.medievalships.api.CaravanApi`. Voir
[docs/CAMERA_ET_SONS.md](docs/CAMERA_ET_SONS.md), [docs/CARAVANES.md](docs/CARAVANES.md),
[docs/CARAVANES_CHEVAUX.md](docs/CARAVANES_CHEVAUX.md) et [docs/SONS_VEHICULES.md](docs/SONS_VEHICULES.md).

La version 1.41.0 rend les **engins de siège interactifs** (`medieval-ships-1.41.0.jar`) : le **trébuchet** et la
**baliste** tirent d'un clic droit (mains libres, mode Aventure compris), se rechargent avec un **boulet** ou une **grande
flèche** que le joueur prend sur un stock et **porte dans ses bras** (vu de tous, −25 % de vitesse, ni sprint ni attaque ni
objet), et **pivotent** sous la main d'un pilote (Maj + clic droit, ±30° / ±60°). Stocks illimités ou limités (os qui
disparaissent), munitions posées au sol, mode **combat** optionnel (PvE seulement, jamais un joueur), **événements de
bataille** (`/bataille evenement lier|delier|reinitialiser|etat|liste`, `/bataille etat <x y z> <état>`) et API Java
`fr.medievalships.api.BatailleApi`. Aucun bloc modifié, aucune entité projectile. Voir [docs/SIEGE.md](docs/SIEGE.md).

La version 1.40.1 affine **toutes les pointes** du champ de bataille (`medieval-ships-1.40.1.jar`) : pieux, palissades,
barricades et obstacles taillés en vraies pointes à facettes (4 ou 8 pans, bois fraîchement taillé, fil convergent, coups
de hache, pointe durcie au feu) au lieu de pyramides en escalier ; fers de lance, de flèche et de carreau en feuille de
laurier ou en losange (acier clair, nervure, liseré sombre) sur douille octogonale avec ligature ; empennages en vraies
plumes à encoches ; lames d'épée effilées ; fleurons dorés pointus.

La version 1.40.0 ajoute la **série 2 du champ de bataille : le siège** (`medieval-ships-1.40.0.jar`) : **30 objets** de
plus, dont **15 en six couleurs** — **105 nouveaux objets** (195 dans l'onglet « Décorations — Champ de bataille », la
série 1 inchangée).

* **20 décorations** : trébuchets (opérationnel, endommagé, en construction ; 7 blocs de haut), baliste, tour de siège
  roulante, grande tour mobile, bélier, grand camp de siège, tentes d'officier et d'arsenal, forge de campagne (étincelles
  `fx_spark`), atelier de réparation, stock de projectiles, obstacles, palissade, échafaudage, mur de siège brisé, porte de
  forteresse détruite, drapeau de victoire, campement avancé ; **10 éléments** (roue d'engin, boulets, flèche de baliste,
  poutre renforcée, bobine de corde, contrepoids, échelle, panneau de palissade, pieu de défense).
* **Engins animés à la commande** (blocs de commande, scripts de quêtes) : `/bataille anim <x y z|nearest> <nom> [boucle]`,
  `/bataille anim <x y z> stop`, `/bataille anims <x y z>` — le trébuchet tire (`tir`) et se réarme (`retour`), la baliste
  se tend, tire et se recharge, le bélier frappe, les tours roulent, la passerelle s'abaisse. Sons vanilla (bois,
  mécanisme, corde, sifflement, impact sans dégât) et poussière au point de chute ; rien n'est touché dans le monde (aucun
  dégât, aucun bloc, aucune entité). État sauvegardé et synchronisé ; réglages `siegeAnimations` et `siegeSounds`. Voir
  [docs/BATAILLE.md](docs/BATAILLE.md#animations-déclenchées-1400).

La version 1.39.0 ajoute les **décorations « Champ de bataille »** (`medieval-ships-1.39.0.jar`) : **30 objets**, dont
**12 en six couleurs de tissu** (rouge sombre, bleu sombre, vert militaire, beige, noir, blanc sale) — **90 objets** dans
l'onglet « Décorations — Champ de bataille » (`medievalships:bataille_<nom>[_<couleur>]`).

* **20 décorations** : charrettes détruite et renversée, camp abandonné, tente de campagne déchirée, camp de soins, piquets
  brisés, tour de guet effondrée, ruines (on passe sous les arches), mur effondré, stock de ravitaillement, feu de camp
  militaire, poste de commandement, obstacle anti-cavalerie, râtelier d'armes, bannière, tombe, fosse commune, épave en
  feu, engin de siège ; et **10 éléments modulaires** (roue cassée, pieux, poutre carbonisée, gravats, toile déchirée,
  bouclier, épée plantée, casque, caisses détruites).
* Un bloc par objet, posé face au joueur (aperçu de pose), collisions, persistance, résistant aux explosions, au dragon et
  au Wither, incassable en aventure ; commandes `/bataille give|place|remove|deplacer|list|types|nearest` (+ `/tent remove`).
* Toiles et bannières qui ondulent, flammes, braises, fumée noire de l'épave, vapeur de la marmite, crépitement doux des
  feux ; fumée des charrettes brûlées en option (`cartSmoke`). Flammes décoratives : rien ne brûle. Réglages
  `server.bataille`. Voir [docs/BATAILLE.md](docs/BATAILLE.md).

La version 1.38.2 soigne **l'aspect des brèches et des rampes** des cales (`medieval-ships-1.38.2.jar`) : planches, éclats,
débris et étais taillés dans le bois du navire lui-même (et vieillis, moussus ou corrompus avec la variante), rampes de
planches inégales sur traverses et étais, bords de brèche déchiquetés.

La version 1.38.1 rend **les cales des épaves accessibles** (`medieval-ships-1.38.1.jar`) : chaque cale, entrepont, cabine
ou nacelle qu'on ne pouvait pas atteindre est ouvert par une brèche découpée dans la coque ou le pont, avec une rampe de
planches s'il faut monter ou descendre ; on y entre à pied depuis le sol, sans sauter. Voir [docs/EPAVES.md](docs/EPAVES.md#explorer).

La version 1.38.0 ajoute les **épaves de navires** (`medieval-ships-1.38.0.jar`) : **82 objets** dans l'onglet
« Épaves de navires » (`medievalships:epave_<navire>_<variante>`).

* **Chaque navire du mod a son épave**, dessinée à partir de son propre modèle et vraiment endommagée : coque trouée aux
  planches coupées, mâts brisés couchés sur le pont, voiles déchirées, canons renversés, enveloppe de dirigeable crevée…
  Couchée sur le côté et à moitié enfouie, posée sur terre, dans l'eau ou au fond de la mer, orientée vers le joueur.
* **4 variantes par navire** : `classique` (échouée), `sous_marine` (algues, balanes, coraux, bulles), `jungle` (mousse,
  lianes, racines, fougères) et `maudite` (bois corrompu, veines et cristaux violets) ; plus les épaves des deux navires
  fantômes (`epave_ghost_viking`, `epave_ghost_sloop`).
* **Explorables** : on marche sur les ponts, on entre dans les cales par les trous de la coque.
* **Statiques** : aucune IA, aucune physique, aucun butin, aucun mob, aucune génération naturelle. Effets légers et
  désactivables (section `server.wrecks`). Commandes `/epave give|place|remove|list|types|nearest` (+ `/tent remove`).
  Voir [docs/EPAVES.md](docs/EPAVES.md).

La version 1.37.0 ajoute **140 objets de décor** et la **végétation nécromantique** (`medieval-ships-1.37.0.jar`) :

* **20 décorations de jungle** (onglet « Décorations de jungle », `medievalships:jungle_<nom>`) : charrette renversée,
  camp abandonné au feu éteint, statues moussues, totem, pont de corde où l'on marche, pièges, cage, arches sous
  lesquelles on passe, plateforme d'observation avec échelle, bassin, lanternes, bannières… Voir [docs/JUNGLE.md](docs/JUNGLE.md).
* **20 nouvelles décorations nécromantiques × 4 variantes** (80 objets `medievalships:necro_<nom>_<variante>`) : charrette
  brisée, camp, statue de gardien, autel, tombes, stèles, mausolée, potence, sarcophage entrouvert, table du nécromancien,
  trône, cercle rituel… Les tombes n'invoquent jamais de monstres. Voir [docs/NECRO.md](docs/NECRO.md).
* **Quatre onglets par variante** : « Décorations nécromantiques – Sang », « – Impie », « – Nécrotique », « – Spectral »
  (l'onglet « Décorations nécromantiques » garde tout).
* **Végétation nécromantique** : 40 plantes (10 modèles × 4 variantes) et 4 terres, posées comme la végétation vanilla,
  compatibles Axiom et WorldEdit, sans collision, sans propagation, extrémités lumineuses, particules rares
  désactivables. Voir [docs/VEGETATION.md](docs/VEGETATION.md).

Pose comme les tentes (un objet, clic droit, tournée vers le joueur), collisions, retrait administrateur
(`/jungle remove`, `/necro remove`), sauvegarde, indestructibles en Aventure, aucune génération naturelle.

La version 1.36.1 rend les décorations nécromantiques **résistantes aux explosions** (creepers, TNT, Wither, charges de vent) et aux pistons ; ni le Wither ni le dragon ne les détruisent.

La version 1.36.3 achève cette correction : le serveur freine aussi sa propre copie de la vitesse du joueur (il la renvoyait lors d'un coup, par exemple celui du poison, et le joueur tombait d'un coup jusqu'au fond).

La version 1.36.2 corrige la nage dans les liquides nécromantiques : le joueur y coule de nouveau **lentement** (il touchait le fond en une seconde), au lieu de tomber comme dans l'air.

La version 1.36.0 ajoute les **décorations nécromantiques** (`medieval-ships-1.36.0.jar`, onglet créatif
« Décorations nécromantiques ») : vingt décorations sombres (cristal géant, amas et cristaux flottants, obélisque
runique, fissure lumineuse, racines tordues, crâne géant, crâne de dragon, cage thoracique, main squelettique,
monticule d'ossements, colonne vertébrale, arbre mort, champignons lumineux, plante griffue, œufs de corruption,
statue encapuchonnée, sarcophage ouvert, puits maudit, arche en ruine), chacune en quatre variantes (nécrotique violet,
sang, impie vert, spectral turquoise) : **80 objets** `medievalships:necro_<nom>_<variante>` (par exemple
`/give @p medievalships:necro_crane_geant_sang`). Un bloc par décoration comme les décorations de rue : pose d'un clic
droit face au joueur, vérification de la place, collisions, lumière, persistance ; retrait par `/tent remove` ou
`/necro remove`, déplacement par `/necro deplacer`, impossibles à casser en aventure. Animation légère côté client
(cristaux qui lévitent, lueurs qui pulsent), particules aux couleurs de la variante (au plus 3 par seconde) et sons
d'ambiance très espacés, seulement près du joueur ; rien côté serveur, aucune génération naturelle. Les quatre variantes
partagent un modèle, chargé une seule fois. Réglages : section `necro` de `config/medievalships.json`. Détails :
[docs/NECRO.md](docs/NECRO.md).

La version 1.36.0 ajoute trois **liquides nécromantiques**, de vrais liquides (source et écoulement, cascades,
rivières) avec leur seau : le **sang** (`/give @p medievalships:seau_sang`, rouge sombre, épais, lent), la **corruption
impie** (`medievalships:seau_corruption_impie`, vert toxique, bulles, poison et lenteur au contact) et l'**essence
nécrotique** (`medievalships:seau_essence_necrotique`, violet profond à filaments d'énergie, faible lumière, faiblesse au
contact). Textures animées dessinées pour eux, brouillard et voile quand on y plonge la tête, particules et sons près du
joueur seulement, freinage et flottaison légère des entités, aucun mélange avec l'eau ou la lave (ni pierre ni
obsidienne), pas de source infinie par défaut ; effets, dégâts, sons et particules réglables dans la section `liquids`
de `config/medievalships.json`. Aucune génération naturelle. Détails : [docs/LIQUIDES.md](docs/LIQUIDES.md).

La version 1.35.1 renforce la **lueur de nuit** des navires fantômes : la nuit, leur coque ne descend plus sous une lumière propre pâle (elle ressort de l'obscurité au lieu de s'y fondre), leur masque lumineux est posé deux fois (fissures, runes, dragon, déchirures des voiles nettement plus lumineux) et leurs particules spectrales sont un peu plus nombreuses ; de jour, rien ne change.

La version 1.35.0 ajoute deux **navires fantômes** (`medieval-ships-1.35.0.jar`), chacun avec son objet et son
entité : le **Drakkar fantôme** (`ghost_viking`), la galère rouge en navire spectral, et le **Sloop fantôme**
(`ghost_sloop`), le petit voilier de commerce. Ils ont exactement la taille, les ponts, les sièges, les collisions,
les animations, la passerelle, les échelles, le pilotage et le pilote automatique de leur navire d'origine (une
variante du même type de navire, `ShipType.variant`) ; seul l'aspect change : texture spectrale (bois sombre fissuré,
voiles pâles déchirées et translucides), lueur turquoise par-dessus (plus forte la nuit, lente pulsation), âmes et
lueurs le long de la ligne de flottaison et des voiles, brume pâle basse, carillon lointain, tout côté client, rien à
plus de 32 blocs, réglage de particules respecté. Aucune apparition naturelle : `/give @p medievalships:ghost_viking`
(ou `ghost_sloop`), `/ship give ghost_viking`, `/ship spawn ghost_sloop`, `/summon medievalships:ghost_viking ~ ~ ~`.
La galère rouge et le sloop ne changent pas. Détails : [docs/FANTOMES.md](docs/FANTOMES.md).

La version 1.34.0 ajoute la **Forge divine steampunk** (`/give @p medievalships:forge_divine`, onglet Ateliers) : un
grand atelier d'environ 13 x 10 x 6 blocs posé d'un seul objet (fourneau sculpté au feu ardent, enclume, colonnes de
chaleur, engrenages dorés, tuyaux de cuivre, statue divine ailée, bannières, établis, presse), **animé** (engrenages,
feu et colonnes, étincelles, vapeur, lueur sacrée ; tout côté client, rien ne brûle) et qui peut passer **en
activité** (tout plus vif, coups d'enclume, son magique à la fin). Elle ne fabrique rien et n'est reliée à rien : clic
droit exactement comme les autres ateliers (`WorkshopUseCallback`, métier `forge_divine`, puis
`workshopCommands.forge_divine`, rien par défaut) ; l'activité se déclenche par `/forge animer [x y z] <secondes>`
(`/forge arreter`, `/forge etat`) ou l'API `DivineForgeApi`, pour le système du serveur. Le champ `extra_models` des
objets posés (plusieurs modèles dessinés ensemble) arrive avec elle. Détails : [docs/FORGE.md](docs/FORGE.md).

La version 1.33.0 refait l'**animation des portes** et rend les clés uniques : à l'ouverture, les anneaux tournent, le
loquet se libère, puis les battants partent d'une poussée et glissent sur leur élan jusqu'à une butée amortie (plus de
dépassement ni de rebond) ; à la fermeture, départ doux, accélération, claquement avec un tout petit rebond amorti, les
anneaux tressautent, puis les pênes rentrent ; les portes sont plus lourdes selon leur taille (0,8 s, 1,4 s, 4 s), le
second battant est décalé, les sons tombent au tick près sur la courbe. Le client dessine les portes avec une horloge
lissée (le recalage d'heure du serveur ne les fait plus sauter) et passe d'un mouvement à l'autre sans saut, même au
demi-tour. **Une clé = une porte** : une clé n'ouvre que la porte à laquelle elle a été liée (serrure et porte
vérifiées), le partage de serrure de la 1.32.0 disparaît (« Cette clé est déjà liée à … Une clé n'ouvre qu'une seule
porte. »), chaque porte a sa propre serrure, les clés de la 1.32.0 continuent de marcher et deviennent la clé de la
première porte qu'elles ouvrent. Détails : [docs/PORTES.md](docs/PORTES.md).

La version 1.32.0 améliore les portes et ajoute les **clés** : les dix modèles sont refaits sans trou ni
z-fighting (vérification automatique à zéro défaut : opacité, transparence, faces coplanaires, balayage des battants),
avec plus de relief, des cadres à feuillure et des anneaux qui tournent ; l'animation se fait en deux temps
(déverrouillage puis battants avec inertie, léger dépassement, claquement à la fermeture, second battant décalé,
engrenages qui suivent la vitesse, grincements des grandes portes). **Clés** (`medievalships:cle`) : l'administrateur
clique une porte avec une clé vierge pour la lier ; seule cette clé (et ses doubles) ouvre la porte, partout dans
l'inventaire du joueur ; accroupi avec une clé liée sur une autre porte, les deux portes partagent la serrure ; sans la
clé : « Vous n'avez pas la clé de cette porte. ». **Passe-partout** (`medievalships:cle_universelle`) : ouvre toutes les
portes entre les mains d'un administrateur ; accroupi, il bascule une porte entre « libre » (tout le monde) et « à clé »
(sans clé distribuée : l'administrateur seul). Commandes `/porte cle donner <joueurs> [porte]` (PNJ, achat d'une maison),
`/porte serrure changer|info`, `/porte acces … cle`. Les portes se referment seules au bout de **1 minute** (réglable,
portes 1.31.0 migrées). Détails : [docs/PORTES.md](docs/PORTES.md).

La version 1.31.0 apporte **dix portes 3D animées et fonctionnelles** (onglet créatif « Portes »,
`/give @p medievalships:porte_chene`…) : trois petites 2x1 (chêne, prison, vapeur), quatre moyennes 4x2 à double
battant (grange, forteresse, industrielle, marchande) et trois grandes 6x4 (château, vapeur, entrepôt). Un seul objet
pose toute la porte (orientée vers le joueur, refus propre faute de place) ; les battants tournent vraiment sur leurs
charnières, lentement pour les grandes, avec engrenages, pênes et pistons animés pendant le mouvement, sons et
bouffées de vapeur. Ouverture au clic droit, à la redstone, par bouton ou levier collé, ou par leviers liés à distance ;
accès libre, verrouillé, levier seul, administrateur seul ou réservé aux joueurs portant un tag de quête (posé par
Easy NPC ou le système de quêtes). Collisions pleines fermée, passage libre ouverte, jamais de fermeture sur un joueur
ou un mob. Commandes `/porte` (ouvrir, fermer, verrouiller, accès, leviers, nommer, supprimer…) pour les blocs de
commande, les PNJ et les quêtes ; état sauvegardé au redémarrage. Détails : [docs/PORTES.md](docs/PORTES.md).

La version 1.30.0 apporte :
- **Éclairage corrigé** sur tous les modèles du mod : les dessus (ponts, toits de tentes) étaient sombres et les dessous clairs, car les faces étaient émises à l'envers pour OpenGL ; ils sont maintenant éclairés comme en vanilla.
- **Huit navires plus enfoncés dans l'eau**, comme chargés : environ un demi-bloc pour le Vieux Corsaire, le bateau à roue, le vapeur à engrenages, le voilier elfique, le petit voilier de commerce et la frégate, un quart de bloc pour le grand galion, 0,2 pour le navire au lion (ses sabords éclairés restent hors de l'eau). Les cales sous la mer restent sèches.
- **Barques utilisables** : le grand galion, le grand vaisseau de guerre, le Vieux Corsaire et le Nautilus mettent réellement leur barque à l'eau. Clic droit sur la barque rangée : la petite barque du mod est posée sur l'eau de votre côté ; clic droit à nouveau (ou sur la coque depuis la barque) pour la hisser à bord avec son équipage. Commande `/ship barque lancer|rembarquer|remplacer`. Voir docs/BARQUES.md.
- **Échelles de coupée** sur les deux flancs de chaque navire qui flotte, de 1,6 bloc sous l'eau jusqu'au pavois : tombé à l'eau, on nage jusqu'à une échelle et on avance ou on saute pour remonter, même navire en marche. Voir docs/ECHELLES.md.
- **Multijoueur sur navire en marche** : chaque joueur reste collé au pont, pour lui comme pour les autres, quel que soit son ping. Un joueur déconnecté à bord revient au même endroit du pont même si le navire a navigué (ou en lieu sûr si le navire a disparu). Compatible avec les mods à plusieurs personnages comme Nexus Characters, sans dépendance. Voir docs/MULTIJOUEUR.md.

La version 1.29.0 est une **passe de performances sur tout le mod**, mesurée avant et après par un banc en jeu (une
ville de 40 accessoires, les six gros navires et le Nautilus à quai, 24 mobs ; voir
[docs/PERFORMANCE.md](docs/PERFORMANCE.md)). Côté client, les os des modèles qu'aucune animation ne bouge (les neuf
dixièmes d'un navire) sont cuits une fois en un maillage plat découpé en cellules de 8 blocs, émis par l'appel de
sommet unique que vanilla et Sodium écrivent directement en mémoire (plus de deux objets alloués par sommet) ; les
cellules hors du champ de la caméra et les faces vues de dos (quand leur cube a la face opposée) ne sont plus émises
— la même image avec bien moins de travail par trame ; les accessoires hors champ ne sont plus soumis du tout ;
au-delà de 160 blocs les cordages et canons s'ajoutent aux détails laissés ; la visée ignore les navires hors de
portée et ne regarde que les accessoires des chunks voisins. Côté serveur, le crochet de collision (chaque mouvement
de chaque entité) ne copie plus la liste vanilla que s'il ajoute une boîte et élimine chaque coque lointaine par son
cercle englobant avant tout calcul ; un navire à l'arrêt ne balaye plus les entités de son pont à chaque tick. Les
chiffres avant / après de la CI sont dans docs/PERFORMANCE.md. Sous Iris/Oculus l'élimination par cellule est
désactivée (passe d'ombre) ; tout le reste s'applique.
La 1.29.0 retravaille aussi la **pierre du navire forteresse en acier riveté** (gris acier à reflets froids, rangs de rivets, plus sombre et mouillée au ras de l'eau) et fait une quatrième passe de textures sur le navire à vapeur.

La version 1.28.1 **cache l'eau du monde dans les pièces aussi avec Sodium** : l'eau n'est plus écartée par un mixin sur le
moteur de rendu de Minecraft (que Sodium, et donc Iris et Nvidium, n'appellent jamais : la nappe de la mer restait visible
dans la cale du navire au lion sur un client ainsi équipé) mais par le gestionnaire de rendu des fluides de Fabric API,
que Sodium honore bloc par bloc, réinstallé à chaque connexion au cas où un mod chargé après celui-ci l'aurait remplacé ;
le mixin reste en secours. Deux filets de sécurité contre les sections dessinées avant
que le navire ne soit connu du client (en rejoignant un serveur, les tronçons de monde et les navires arrivent dans
n'importe quel ordre) : les sections autour d'un navire sont redessinées une seconde fois deux secondes après sa première
apparition, et, tant que le joueur est dans une pièce sèche près du niveau de la mer, toutes les cinq secondes celles de la
bande d'eau autour de la coque qui n'ont pas été redessinées depuis. Un bloc d'eau dont le corps est sous la coque ou dans
un plancher mais dont la face supérieure (la surface de la mer) est entièrement dans la coque est caché quoi qu'il y ait
dessous (plancher plus mince que l'écart des points de mesure, fond en pente d'une coque tournée). Le test en jeu tourne
dans une quatrième variante, avec Sodium, et relit chaque capture `<id>_cale_niveau_mer` pour y compter les pixels bleus.

La version 1.28.0 **enfonce les gros navires dans l'eau** : ils flottaient trop haut, les fonds arrondis de la coque
visibles au-dessus de la mer. La ligne de flottaison est remontée dans le repère de chaque modèle (galion +1,1 bloc,
grand vaisseau +1,0, Vieux Corsaire +0,5, frégate, navire au lion, forteresse et navire à vapeur à engrenages +0,6,
bateau à roue +0,45, galère rouge et voilier elfique +0,25), de sorte que la préceinte ou la bande basse court à la
surface, la quille et le bouchain restant sous l'eau et les sabords, hublots, galeries et ponts au-dessus. Rien ne
change aux ponts, aux pièces ni aux collisions ; les cales qui passent sous la mer restent sèches. Et **l'eau du
monde n'est plus dessinée dans les pièces** : la nappe de la mer que l'on voyait en descendant l'escalier d'une cale
sous la flottaison (ou dans le Nautilus) disparaît, chaque bloc d'eau étant jugé sur 27 points (caché dès qu'un point
est dans une pièce, un plancher ou une cloison et qu'aucun n'est hors coque ; à cheval sur la coque, caché si les
points secs l'emportent), et les sections de rendu sont redessinées dès qu'un navire apparaît, quelle que soit la
distance.

La version 1.28.0 refait aussi le **navire forteresse** (coque de pierre claire à larges bandes et piliers, panneaux rouges biseautés dans des cadres de fer, château contrasté, voiles et bannières retravaillées) ; troisième passe de textures sur le navire au lion et le navire à vapeur ; les **portes du navire à vapeur font 2 blocs** (l'ouverture réelle n'en faisait qu'un, infranchissable de biais) avec un test en jeu de passage du joueur.

La version 1.27.2 termine la passe visuelle des trois navires de ville d'après une relecture des captures en jeu : les **faces lumineuses** (fenêtres éclairées, lanternes, foyers) de **tous les navires** brillent vraiment quelle que soit leur orientation (elles étaient assombries jusqu'à moitié sur les flancs) ; fenêtres ambrées, bagues de mât et proue en blocs carrés sur le navire au lion ; pierre plus claire et plus contrastée, panneaux rouges en carreaux, bras plus épais sur la forteresse ; verre orangé clair, coque charbon, laiton vif, engrenage de proue détaché sur le navire à vapeur.

La version 1.27.1 améliore **le visuel des trois navires de ville** : textures en haute définition avec ombres et matières peintes (joints et coutures sombres, arêtes éclairées, creux ombrés, planches et pierres variées, or et laiton à reflets, rivets, voiles à coutures et plis, emblèmes cernés), relief léger là où il se lit (moulures, cadres, rivets), et corrections propres à chaque navire : coque du navire au lion en bois sombre à bandes bleu roi, pierre et clous plus contrastés sur la forteresse, tôles anthracite chaudes et dôme plus haut sur le navire à vapeur. Silhouettes, pièces, sièges, passerelles et tests inchangés. Comparaisons avant/après dans `docs/comparaison_<id>.png`.

La version 1.27.0 ajoute **trois grands navires de ville** (lot 2), praticables comme les autres vaisseaux du mod (son
propre système de navires : ni Valkyrien Skies, ni GeckoLib ; aucune apparition naturelle) : on marche sur les ponts
pendant la navigation, on visite les pièces meublées, on pilote à la barre, à plusieurs ; chacun a sa **passerelle
d'embarquement à levier** (côté tribord, paquet compact aux couleurs de la coque une fois rangée).

- **Navire royal au lion** (`royal_lion_ship`, cité de **Lion Port**) : coque sombre à bandes bleu roi et préceintes
  d'or, écus et bannières au lion d'or, figure de proue en lion doré bondissant, trois mâts à voiles bleu roi bordées
  d'or au grand lion rampant, auvent rayé bleu et blanc, grand château arrière doré à fenêtres en arc. Pièces : cabine
  du capitaine, salle d'apparat (étage du château), quartiers de l'équipage avec cuisine, cale marchande ; 22 sièges.
  Plan : [docs/RoyalLion_PLAN.md](docs/RoyalLion_PLAN.md), comparaison avec les références :
  [docs/comparaison_royal_lion_ship.png](docs/comparaison_royal_lion_ship.png).
- **Navire forteresse** (`fortress_ship`, **Havre-Fort**, ville déduite du fort des images) : château flottant en bois
  sombre habillé de pierre grise et de fer, panneaux rouges, créneaux, donjon en encorbellement et tourelle au toit de
  tuiles rouges, voiles rouges à la tour blanche crénelée, bannières, grue à caisse suspendue. Pièces : cabine du
  capitaine, salle du conseil (donjon), poste de vigie (tourelle), toit du donjon, réfectoire, quartiers, cale avec
  armurerie ; 24 sièges. Plan : [docs/Fortress_PLAN.md](docs/Fortress_PLAN.md), comparaison :
  [docs/comparaison_fortress_ship.png](docs/comparaison_fortress_ship.png).
- **Navire à vapeur à engrenages** (`gear_steamship`, **Haut-Arsenal, ville probable** : même emblème de l'engrenage
  que la tente de l'arsenal) : coque de tôles noires rivetées, bandes de laiton et tuyaux de cuivre, grands engrenages
  qui tournent en marche, dôme de cuivre, cheminée qui fume, deux mâts à voiles noires à l'engrenage doré, grue de
  poupe. Pièces : salle des machines (chaudière lumineuse, machine animée), cabine du capitaine dans le rouf,
  quartiers de l'équipage, cale, galerie de poupe, passerelle de commandement ; 19 sièges. Plan :
  [docs/GearSteam_PLAN.md](docs/GearSteam_PLAN.md), comparaison :
  [docs/comparaison_gear_steamship.png](docs/comparaison_gear_steamship.png).

```
/ship give royal_lion_ship        /ship spawn royal_lion_ship
/ship give fortress_ship          /ship spawn fortress_ship
/ship give gear_steamship         /ship spawn gear_steamship
```

Passerelles : [docs/PASSERELLES.md](docs/PASSERELLES.md#navires-équipés) et
[docs/PASSERELLES_NAVIRES.md](docs/PASSERELLES_NAVIRES.md) ; tests : [docs/TESTS.md](docs/TESTS.md).

La version 1.26.0 ajoute **dix-sept tentes de marché** pour Lion Port et les autres villes (onglet « Tentes ») : un seul
objet posé d'un clic droit par tente, chacune avec sa propre silhouette et une place libre derrière le comptoir pour un
marchand EasyNPC : les tentes bleues et crème au lion de Lion Port (pavillon, longue tente, tente impériale, tente
drapée, chapiteau royal, tente bleue à la balance), les tentes rouges et crème à la balance (grand chapiteau, pavillon en
ferronnerie, tente à la bourse, tente à l'auvent, tente à pignon), les tentes rouges aux draperies, à la fleur de lys et
aux cordages, et les tentes marchandes de frontière, sylvestre et de l'arsenal. Par exemple :

```
/give @p medievalships:tente_lion_pavillon
/give @p medievalships:tente_balance_chapiteau
/give @p medievalships:tente_arsenal
```

Les dix-sept ids, leur contenu, les places du PNJ et les limites sont dans
[docs/TENTES.md](docs/TENTES.md#tentes-de-marché-de-lion-port-et-des-villes-1260) ; le classement des images de
référence du lot 2 dans [docs/REFERENCES_LOT2.md](docs/REFERENCES_LOT2.md).

La version 1.25.0 ajoute **un camp militaire**, quatre objets posés d'un clic droit (un bloc = tout le modèle) :

- **Pieu défensif** — `/give @p medievalships:pieu_defensif` (onglet « Décorations ») : un seul pieu taillé incliné,
  bande de fer, tissu rouge, pointe de bois clair, planté la pointe vers l'extérieur du camp ; sa pointe blesse
  (4 points de vie) et repousse les mobs hostiles qui la touchent, au plus une fois par seconde par mob (jamais les
  villageois, PNJ ni animaux ; les joueurs seulement si `"stake": {"damagePlayers": true}` dans
  `config/medievalships.json`).
- **Tente militaire** — `/give @p medievalships:tente_militaire` (onglet « Tentes ») : tente à faîtage en toile olive
  camouflée, fenêtre à croisillons, bannière à l'épée d'or, lit de camp, table aux cartes, sacs de jute.
- **Tente de commandement militaire** — `/give @p medievalships:tente_commandement` : grand chapiteau aux bandes
  camouflage, trois bannières aux épées croisées, fanion, table de stratégie, bibliothèques, heaume et roue dehors.
- **Tente marchande** — `/give @p medievalships:tente_marchande` : pavillon à rayures rouges et crème, lambrequin
  doré, deux auvents, comptoir, étagères de potions, place libre pour un marchand EasyNPC.

Voir [docs/DECORATIONS.md](docs/DECORATIONS.md#pieu-défensif-1250) et
[docs/TENTES.md](docs/TENTES.md#camp-militaire-1250).

La version 1.24.0 ajoute le **pont-levis automatique à deux vantaux** : un pont déjà construit (tours, travée entre les
berges) voit **uniquement les deux moitiés de son tablier** devenir mobiles. Elles pivotent vers le haut depuis leur
charnière côté rive, ensemble, quand un bateau **qui ne passe pas dessous** arrive à 50 blocs d'un côté **ou** de
l'autre du chenal (proue comprise, hystérésis), et redescendent quand les navires qui en avaient besoin ont dégagé
la zone (délai réglable, jamais sur un navire dans le passage, inversion si un nouveau arrive pendant la fermeture).
La décision vient du **gabarit réel** du navire (mâts et superstructures du modèle, occupants, largeur entre les
tours) comparé à la hauteur libre mesurée sous le tablier, avec une marge réglable : une barque passe sans rien
déclencher, une galère ouvre. Fermé, le tablier est fait de **ses vrais blocs** ; en mouvement et ouvert, les vantaux
sont de vraies **collisions** (joueurs, PNJ, coques), dessinées tournées à partir des blocs capturés, sans aucune
entité, avec un mouvement amorti, un axe de charnière, une poutre de treuil, des tambours et des chaînes à vrais
maillons qui s'y enroulent. Sécurités (personne sur le tablier avant la montée, rien dans le volume balayé avant et pendant la descente,
barrières aux extrémités), pilote automatique des ferries retenu devant le pont tant qu'il n'est pas ouvert, état
global sauvegardé (reprise cohérente après redémarrage), commandes `/pontlevis` (création, sélection en visant les
blocs, pivots, chenal, réglages, aperçu, vérification du volume balayé contre les tours, conversion, test d'un
navire, débogage, demande scriptée, restauration ciblée). Guide : [docs/PONT_LEVIS.md](docs/PONT_LEVIS.md).

La version 1.23.2 rend la passerelle rangée **presque invisible** : ses deux ailes latérales se rabattent sur la bande
centrale et ses segments coulissent les uns dans les autres, en un petit paquet plat (la moitié de la largeur de la
planche, un segment de haut, un tiers de bloc d'épaisseur) posé à plat contre le flanc, sous le bastingage, et peint
aux couleurs de la coque à cet endroit (bleu et or sur la frégate, noir sur le navire de guerre…) ; rambardes
télescopées, chaînes rentrées, potences enfoncées dans le bastingage. Au levier, le paquet se soulève, les ailes
s'ouvrent, les segments sortent l'un après l'autre et la planche se pose sur le quai, identique à avant.

La version 1.23.1 replie les passerelles **en accordéon** : rangée, la planche n'est plus dressée au-dessus du
bastingage mais pliée en zigzag (segments d'au plus 1,6 bloc reliés par des charnières, rambardes rabattues à plat)
en un paquet compact suspendu contre le flanc, sous le haut du bastingage ; au levier, le paquet se soulève, se
déplie segment par segment et se pose sur le quai exactement comme avant (mêmes règles, mêmes collisions).

La version 1.23.0 ajoute des **passerelles d'embarquement** aux navires (sauf la barque, le petit sloop et le Nautilus) et aux grands dirigeables : une planche
médiévale renforcée (ferrures, charnières, rambardes, chaînes ou cordages) relevée contre le bordé, qu'un **levier**
sur le pont déploie jusqu'au quai ou au ponton puis replie. On y marche vraiment, du quai au pont et retour. Le
déploiement est refusé si le navire avance, si un bloc gêne, si quelqu'un est sur le chemin ou s'il n'y a pas d'appui
au bout (jamais dans le vide) ; passerelle sortie, le navire reste amarré (« Repliez d'abord la passerelle ») et le
pilote automatique la replie lui-même avant de repartir. Détails : [docs/PASSERELLES.md](docs/PASSERELLES.md).

La version 1.22.0 ajoute **l'établi du joaillier**, huitième atelier (`/give @p medievalships:workshop_jeweler`) :
établi en chêne noir d'environ 2 x 1 blocs, tiroirs, ferrures rivetées, chemin violet au diamant d'or, machine à
tailler les gemmes avec sa manivelle, lingots d'or, gemmes taillées lumineuses, plateau de pierres, bagues, outils.
Elle ajoute aussi **un point d'accroche pour relier les ateliers à un système de métiers**, sans recettes ni interface
inventées : un clic droit sur un atelier déclenche l'événement Fabric `WorkshopUseCallback` (pour un autre mod), puis
la commande configurée pour son métier (`"workshopCommands": {"jeweler": "trigger jeweler_menu"}` dans
`config/medievalships.json`), sinon un court message. Voir
[docs/ATELIERS.md](docs/ATELIERS.md#relier-un-atelier-à-un-système-de-métiers).

La version 1.21.0 ajoute **la tente du joaillier** (`/give @p medievalships:tente_joaillier`) : tente violette et
beige à pavillon central pointu, rideaux en arlequin, bannières au diamant, bustes à colliers sertis, vitrine à la
couronne, balance de joaillier, cristaux, coffres et tapis au diamant ; place libre pour un PNJ EasyNPC.
Voir [docs/TENTES.md](docs/TENTES.md).

La version 1.20.0 ajoute **huit décorations de rue en un seul bloc** (onglet « Décorations ») : guirlande festive,
étendoir à linge, draperie rouge, filet suspendu, séchoir à herbes, lanterne suspendue (éclaire la zone),
bannière de la Couronne au lion, toiles d'ombrage. Modèles très légers, seuls les poteaux ont une collision.
`/give @p medievalships:deco_guirlande` (`deco_etendoir`, `deco_draperie`, `deco_filet`, `deco_sechoir`,
`deco_lanterne`, `deco_banniere`, `deco_ombrage`). Voir [docs/DECORATIONS.md](docs/DECORATIONS.md).

La version 1.19.1 ajoute **la barque de décor** (`/give @p medievalships:barque_deco`) : la copie exacte de la
petite barque, en objet immobile à poser sur une plage ou un quai, avec ses deux bancs où l'on s'assoit ; la barque
pilotable reste disponible. Voir [docs/CHARRETTES.md](docs/CHARRETTES.md#barque-de-décor-1191).

La version 1.19.0 ajoute **la taverne nomade** (roulotte à toit de toile arrondi, comptoir ouvert, bannières à la
chope, auvent, enseigne, terrasse de tables, feu de camp et marmite) avec **19 places où l'on s'assoit vraiment**
(clic droit, Maj pour se lever, une personne par place ; aussi le banc de l'aire aux tatamis), et rend les **aires
d'entraînement interactives** : mannequins et sac de frappe réagissent aux coups (bascule, balancement, bouclier
et épée qui bougent, sons, particules), sont indestructibles et ne rapportent ni butin ni expérience ; les aires ne
se cassent plus en survie (retrait admin : créatif, `/tent remove`, `/training remove`).
`/give @p medievalships:taverne_nomade`. Voir [docs/TAVERNE.md](docs/TAVERNE.md) et
[docs/ENTRAINEMENT.md](docs/ENTRAINEMENT.md).

La version 1.18.0 ajoute **trois aires d'entraînement en un seul bloc** (onglet « Entraînement ») : aire aux
frappes (trois mannequins de paille, sac de frappe sur potence, râtelier d'épées, bannières rouges), aire aux
tatamis (tatamis à bordure rouge, échoppe à auvent, banc, armes d'entraînement, bannières au lotus) et aire épée et
bouclier (trois mannequins casqués avec épée et bouclier rond, râteliers d'épées et de boucliers, bannières bleues).
`/give @p medievalships:training_area_dummy`, `training_area_tatami`, `training_area_shield`.
Voir [docs/ENTRAINEMENT.md](docs/ENTRAINEMENT.md).

La version 1.17.0 ajoute **la tente du boulanger** (four à pain en pierre allumé, miches, baguettes, sacs de grain,
tarte et gâteau) et **la tente du poissonnier** (étal long bleu et blanc, filet de pêche, poissons suspendus, étal de
glace, nasse à homard, ancre, algues). `/give @p medievalships:tente_boulanger`, `tente_poissonnier`.
Voir [docs/TENTES.md](docs/TENTES.md).

La version 1.16.0 ajoute **la tente du vendeur de poisons et la tente du boucher** (étals à toit à deux pans :
chaudron vert lumineux, fioles et plantes toxiques ; viandes suspendues, saucisses, billot et couperet) et un
**canon médiéval indépendant** (fût de fonte cerclé, affût de chêne, deux grandes roues à rayons), décoratif pour
l'instant mais prêt pour un futur tir (état sauvegardé, pièces séparées, bouche repérée). Onglet « Artillerie ».
`/give @p medievalships:tente_poison`, `tente_boucher`, `canon_medieval`. Voir [docs/TENTES.md](docs/TENTES.md).

La version 1.15.0 ajoute **cinq nouvelles tentes de marchands** (barde, fusils, archerie, mage, armures) sur le
même pavillon : instruments et harpe, râtelier de fusils et revolver steampunk, arcs, carquois et cible
d'entraînement, cristaux, orbe et bâtons de mage lumineux, quatre styles d'armures. Une place libre derrière le
comptoir accueille un PNJ EasyNPC. `/give @p medievalships:tente_barde` (`tente_fusils`, `tente_archer`,
`tente_mage`, `tente_armures`). Voir [docs/TENTES.md](docs/TENTES.md).

La version 1.14.0 ajoute **six grandes tentes de marchands en un seul bloc** (armurier, alchimiste, herboriste,
forgeron, nourriture, tissus) : pavillons rayés à toit pointu, lambrequins dorés, bannières à emblème, lanternes,
tapis brodé et étals garnis, avec les meubles des mods de décoration quand ils sont installés (tonneaux, caisses,
paniers). Onglet « Tentes », `/give @p medievalships:tente_armurier` (`tente_alchimiste`, `tente_herboriste`,
`tente_forgeron`, `tente_nourriture`, `tente_tissus`) ou `/tent give <id>`. Voir [docs/TENTES.md](docs/TENTES.md).

La version 1.13.0 ajoute **sept ateliers d'artisanat en un seul bloc** (forgeron, tailleur de cuir, tailleur de
lin, ingénieur, cuisinier, alchimiste, enchanteur) : objets de décor à poser, construits comme les tentes et les
charrettes (un bloc posé = l'atelier entier), collisions des établis, forges et étagères, particules discrètes
(fumée, flammes, glyphes), commandes `/workshop` (alias `/atelier`), onglet créatif « Ateliers », aucun tick.
L'artisanat lui-même (interface, recettes, métiers) **n'est pas encore relié** : prévu plus tard. Voir
[Ateliers](#ateliers-un-bloc--un-atelier) et [docs/ATELIERS.md](docs/ATELIERS.md).

La version 1.12.0 ajoute **huit charrettes médiévales en un seul bloc** (charrette couverte blanche, charrette
de foin, roulotte de marchand, charrette de marché, charrette de bûcheron, charrette de transport, charrette
couverte turquoise, charrette à tonneaux) : décors statiques construits comme les tentes (un bloc posé = la
charrette entière, roues à rayons, bâches arrondies, chargement et lanternes), collisions des roues, plateaux et
chargements, vérification de place libre, commandes `/cart` (alias de `/tent`), onglet créatif « Charrettes »,
aucun tick. Voir [Charrettes](#charrettes-un-bloc--une-charrette) et [docs/CHARRETTES.md](docs/CHARRETTES.md).

La version 1.11.0 ajoute **six tentes médiévales en un seul bloc** (grande tente de commandement, petite tente
d'aventurier, grand abri de marché, tente triangulaire de campement, tente d'habitation, grande tente de chef) :
un bloc posé = la tente entière dessinée avec ses meubles des mods de décoration, collisions des poteaux et
planchers, vérification de place libre, commandes `/tent`, onglet créatif « Tentes », aucun tick. Voir
[Tentes](#tentes-un-bloc--une-tente) et [docs/TENTES.md](docs/TENTES.md).

La version 1.10.2 affine encore le navire aux voiles bleues après relecture : fleurs de lys redessinées, poupe plus haute à deux rangs de fenêtres éclairées et galeries de hanche, mosaïque de planches bleues continue, voiles ombrées avec focs, huit sabords par bord, lion de proue plus grand, pavillon rouge à croix blanche à l'artimon.

La version 1.10.1 embellit le grand navire aux voiles bleues : bordé bleu roi en vraies virures entre des bandes dorées, sabords à mantelets rouges et canons, poupe dorée aux fenêtres éclairées, proue courbée avec figure de proue et beaupré, voiles bleu clair gonflées aux grandes fleurs de lys noires, cordages et enfléchures, lanternes et pavillon ; le petit voilier passe son test de marche sur le pont.

La version 1.10.0 ajoute quatre petits véhicules, reproduits d'après leur planche de référence, et les commandes de
scénarios de quêtes / PNJ décrites ci-dessus ([docs/COMMANDES.md](docs/COMMANDES.md#scénarios-de-quêtes--pnj)) :

* **Montgolfière steampunk** (`hot_air_balloon`) : gros ballon rond à fuseaux vert olive et beige au-dessus d'une
  nacelle-barque de bois (≈ 10 blocs) suspendue par des chaînes, brûleur central animé, roue dentée, lanternes ;
  vole lentement. Guide : [docs/BALLOON_PLAN.md](docs/BALLOON_PLAN.md).
* **Petit voilier de commerce** (`trade_sloop`) : sloop marchand à coque brune et virures bleues (15 blocs de coque,
  ≈ 20 hors tout), un mât à grand-voile à corne et grand foc, pont chargé de caisses et de tonneaux, barre franche.
  Guide : [docs/SLOOP_PLAN.md](docs/SLOOP_PLAN.md).
* **Grand navire aux voiles bleues** (`blue_frigate`) : grand trois-mâts (≈ 46 blocs hors tout, 10 de large) à coque
  bleu roi et or, sabords rouges, voiles bleues aux fleurs de lys, pavillons tricolores ; cabine du capitaine et cale
  praticables. Guide : [docs/FRIGATE_PLAN.md](docs/FRIGATE_PLAN.md).
* **Petite barque** (`rowboat`) : barque de pêche à clins de ≈ 5,5 blocs sur 2, deux places, une paire de rames
  animées. Guide : [docs/ROWBOAT_PLAN.md](docs/ROWBOAT_PLAN.md).

La version 1.9.2 retravaille le Grand Dirigeable de Cristal d'après sa planche : poupe en œuf (coque ronde aux épaules qui se resserre vers la quille, château arrière rond à trois rangées de fenêtres éclairées et toit-terrasse), proue large et bombée avec ses deux grandes fenêtres en éventail à vitraux, gaillard d'avant à bande verte et volutes dorées, long beaupré cerclé de laiton, lanternes et pendentifs de cristal sous l'étrave ; intérieur remeublé d'après les images (poste de pilotage, salon aux canapés rouges, salle des machines, réserve).

La version 1.9.1 refait l'arrière de deux véhicules d'après leurs planches. Le Grand Dirigeable de Cristal a une poupe ronde en gradins de bois chaud, trois rangées de fenêtres éclairées, une loggia, des panneaux verts sculptés, un toit vert en mansarde à dorures et joyaux, un médaillon et des moteurs ornés de cristaux ; son ballon est un peu plus bas. La Jonque du Dragon a une maison de poupe retravaillée : un pignon au-dessus du porche, des toits aux pentes latérales plus amples, des fenêtres cintrées sombres à l'arrière et une galerie.

La version 1.9.0 ajoute trois véhicules volants, reproduits d'après leurs planches de référence, et les fonctions
communes décrites ci-dessus :

* **Le Grand Dirigeable de Cristal** (`crystal_airship`) : immense dirigeable steampunk de luxe (≈ 56 × 25 × 41 blocs) ;
  ballon en grappe de sept lobes crème cerclés de sangles dorées, grand anneau doré, coque vert et brun à filets dorés,
  château arrière en gradins, moteurs latéraux à œil de cristal, nacelles flottantes et cristaux bleus lumineux
  (étincelles bleues). On marche en vol dans le poste de pilotage, le carré des officiers, le salon, la réserve, la
  salle des machines (machine à cœur de cristal animée) et la cale ; 40 places assises en plus de la barre. Le plus lent
  et le plus lourd des aéronefs du mod (3,8 blocs/s en allure normale, 5°/s en virage). Guide :
  [docs/CRYSTAL_PLAN.md](docs/CRYSTAL_PLAN.md).
* **Le Navire Volant Rustique** (`rustic_skiff`) : vieille barque de bois rapiécée devenue engin volant (coque de
  26 × 8 blocs, 38 hors tout) ; toit de toile en pagode, quatre ailes de toile à nervures sous les flancs, quatre tubes
  télescopiques à la poupe, chaînes et lanternes. Pont avant, salle commune, chambre, cale de stockage et poste de
  pilotage sur le toit de la cabine ; 8 places assises en plus de la barre. Le plus agile (6,2 blocs/s, 20°/s, montée
  2,4 blocs/s) ; un joueur au sol monte à bord en cliquant la pointe d'une aile ou la pique. Guide :
  [docs/SKIFF_PLAN.md](docs/SKIFF_PLAN.md).
* **La Jonque du Dragon** (`dragon_junk`) : jonque à coque sombre (39 blocs, 44 hors tout), maison de poupe aux murs de
  plâtre crème et poutres sombres sous un toit rouge à rangs superposés, grande voile rouge lattée dont le dragon noir est
  peint dans la texture, voile blanche d'étrave, ancre pendue à sa chaîne. Pont principal, cabine de poupe, salle
  principale, réserve et chambre ; 22 places assises en plus de la barre. Maniement intermédiaire (5 blocs/s, 11°/s) ;
  en pilotage manuel, elle plane au ras de l'eau. Guide : [docs/JUNK_PLAN.md](docs/JUNK_PLAN.md).

Pour les trois : objet avec son icône, pose avec contrôle de la place, intérieurs praticables en vol (grille intérieure
du mod), portes, escaliers et échelles, mobilier des mods de décoration du joueur (boîtes de remplacement sans les mods),
animations, pilote automatique aérien (itinéraires `air` et destinations). Fonctions communes à tous les vaisseaux :
aperçu de placement (vert, rouge ou gris), tableau de bord du pilote, inclinaison visuelle en virage des aéronefs
(par défaut ≈ 3,7° pour le dirigeable de cristal, ≈ 4,2° pour la jonque, 6° pour le navire rustique), permissions de
placement (`placeAdminOnly`, `placeAllowedPlayers`), destinations du pilote automatique (`/ship goto`,
`/ship destination`, `/pilote goto`).

La version 1.8.2 embellit le navire suspendu du Léviathan des Cieux : poupe bombée qui monte en surplomb avec deux galeries superposées à balustres, onze fenêtres plombées éclairées, ornements et engrenages de laiton, lanternons ; ventre profond et arrondi, tonture relevée, proue ronde à longue poulaine ajourée, préceintes courbes, hublots cerclés de laiton, garde-corps à balustres tournés ; on peut marcher sur la dunette prolongée.

La version 1.8.1 corrige le Léviathan des Cieux : le pilote qui lâche la barre est bien déposé sur le château arrière, et l'échelle de la tour mène de nouveau au pont d'observation même quand le dirigeable tourne (les parois de la coque ne se laissent plus traverser pendant un virage) ; documentation et planches comparatives des deux nouveaux véhicules.

La version 1.8.0 ajoute deux nouveaux véhicules, reproduits d'après leurs planches de référence : **Le Vieux
Corsaire** (`old_corsair`), un vieux brick pirate rapiécé aux voiles brique, dont on parcourt le pont, la
cabine du capitaine, la salle commune, la cuisine, la coursive, les postes d'équipage et la cale pendant qu'il
navigue, et **Le Léviathan des Cieux** (`sky_leviathan`), un immense dirigeable pirate steampunk (ballon, navire
suspendu, salle des machines animée) ; tous deux meublés avec les mods de décoration du joueur, animés et
compatibles avec le pilote automatique (itinéraires maritimes pour le corsaire, aériens en 3D pour le
Léviathan).

La version 1.7.20 : voiles du galion et du grand vaisseau gonflées en courbe lisse (sans damier ni marches), drapeaux du galion qui ondulent, grands fanaux de poupe à huit pans, gouvernail du galion affiné ; hélice du dirigeable à pales vrillées, lanternes ouvragées, emblème d'engrenage ailé à la proue, sacs de lest ronds ; galère rouge : écailles continues sur le cou et la queue du dragon, rayures de voile droites, boucliers ronds.

La version 1.7.19 : le joueur qui tient la barre se tient debout à la roue (au lieu d'être assis), et quitter un siège fait descendre juste à côté de ce siège au lieu de téléporter à la barre.

La version 1.7.18 : le grand vaisseau de guerre en détail : peintures et dorures plus fines, sculptures en relief (acanthes, volutes, Renommées ailées et statues à la poupe), poupe sans bords dentelés, canons ronds sur de vrais affûts à roues, mantelets ouverts rouges, cabestan, caillebotis, beffroi et sa cloche, habitacle, hunes rondes à rambarde dorée, nouveau lion couronné en figure de proue, rideaux dans la grande cabine, voiles à bandes de ris.

La version 1.7.17 : le galion en détail : textures plus fines (veinage, dorure sculptée, vitraux en losanges, pont en long), 10 canons de bronze sur affûts, cabestan rond, chaloupe, tonneaux cerclés, roue de barre ronde et habitacle, hunes rondes, caps de mouton et cadènes, ancres neuves, grande chambre avec rideaux de velours, banquette et fauteuils. Le dirigeable meublé : tapis, bancs capitonnés, caisses et lanternes sur le pont, poste de pilotage avec manomètres, transmetteur d'ordres et tabouret, salle des machines avec foyer rougeoyant, pistons, bielles et tuyaux de vapeur, coque doublée de cuivre rivetée avec hublots et volutes dorées.

La version 1.7.16 : tous les véhicules sont lissés et arrondis. Galion et grand vaisseau de guerre : coques plus fluides (plus de couples et de virures, bouchain arrondi, rentrée), poupes et galeries bombées, et les changements de niveau du pont (gaillards, dunette) se font en longues courbes en S au lieu de marches carrées ; la maisonnette du galion devient un étage de château à toit-pont bombé ; proues retravaillées, mâts et vergues ronds. Dirigeable : ballon plus lisse au nez arrondi, ailerons courbes, nacelle ronde, cordages, rambardes, chaudière et tuyaux ronds. Petits bateaux : coques arrondies, poteaux, mâts, cheminées et tourelles ronds, textures plus fines, voiles aux bords courbes avec bandes de ris, sculptures (dragon, volutes elfiques, dais doré de la galère). Nautilus : toit de la timonerie arrondi sans arête, pied évasé dans le pont.

La version 1.7.15 : la salle des machines est plus fournie : conduites de vapeur et d'air (cuivre, laiton, fer) le long de la paroi tribord au-dessus du moteur, qui descendent vers un panneau de vannes à volants ; tableaux de manomètres et bobines de Ruhmkorff le long de la passerelle ; membrures de bois cerclées de laiton sur les parois.

La version 1.7.14 : en plongée, l'hélice laisse un sillage de bulles quand le Nautilus avance, et de l'air s'échappe en bulles du pont quand il plonge ; la mer vue par les vitres est un peu plus transparente (on distingue mieux le fond et les poissons au loin).

La version 1.7.13 : la queue comme sur la planche : deux nageoires seulement, au-dessus et au-dessous de l'hélice, qui naissent de la coque (leur bord d'attaque prolonge la ligne du dos et du ventre par-dessus l'anneau de l'hélice jusqu'aux pointes de la queue de poisson) ; les ailerons latéraux sont retirés.

La version 1.7.12 :
* l'échelle de la timonerie ne bloque plus la coursive avant : son poteau ne descend plus dans le couloir (on passe à côté vers les deux cabines ; on monte en sautant sur l'échelle, puis en avançant dans le puits) ;
* le tapis de la timonerie laisse voir la trappe ;
* vue par les vitres et les hublots en plongée : le bleu clair de la mer que voit un nageur (le brouillard n'est plus presque noir, l'eau derrière la vitre est bleue et lumineuse) ;
* arrière plus fidèle : queue de poisson plus large en cuivre bordée de bronze, fuseau de queue qui porte les ailerons derrière l'hélice, tirants depuis l'anneau de l'hélice.
* moins de lag : les pièces fixes du modèle ne sont plus recalculées à chaque image, les tranches des plaques fines ne sont plus dessinées, et de loin (au-delà de 48 blocs) l'intérieur et les meubles ne sont plus dessinés, ni les petits détails extérieurs au-delà de 80 blocs.

La version 1.7.11 : derrière la timonerie, la pente en diagonale de la planche (carénage riveté du toit jusqu'au pont, arête à pointes, main courante, manche à air ; on peut y monter) ; sur le pont, garde-corps de laiton le long des bords, bittes d'amarrage et manches à air. Textures de la coque refaites : cuivre martelé plus riche avec patine et reflets, dessous bien plus sombre (bronze foncé, joints sombres), vitres plus profondes ; pointes en bronze, arche plus épaisse et rivetée, joints rivetés sur les ailerons, croix de laiton dans la vitre de la grande baie.

La version 1.7.10 :
* timonerie arrondie, dedans et dehors, comme sur la planche : plan arrondi (les collisions le suivent), paroi lambrissée courbe avec plinthe et rambarde de laiton, nervures de bois, fenêtres octogonales, pupitres à instruments de chaque côté de la barre, lanternes, tapis ; coque extérieure plus ronde, lampes aux angles avant ;
* avant : lame sous la proue jusqu'à l'éperon, bordée de laiton, avec ses pointes ; lampes de chaque côté de la proue ;
* arrière : l'hélice dans un anneau de protection sur quatre bras.

La version 1.7.9 : une rangée de fenêtres-meurtrières à cadre de laiton le long des deux épaules de la plate-forme, sous le bord du pont, et un joint riveté qui les suit, comme sur la planche.

La version 1.7.8 :
* la cage du projecteur, grosse et carrée derrière la timonerie, devient une petite lanterne ronde posée sur le toit de la timonerie (tambour de cuivre cerclé de laiton, coupole et évent, lentille vers l'avant), comme sur la planche ;
* flancs plus détaillés : barres de plongée à l'avant, rangée de petites fenêtres rectangulaires dans le haut de la coque, N doré dans un anneau près de la proue, feux de position rouge (bâbord) et vert (tribord) sur la timonerie.
* encore plus proche de la planche : bordé riveté plus serré, grande baie dans un cadre octogonal de bronze riveté à nervures en croix, rangée de fenêtres rectangulaires en bas de coque, arche à pointes plus lisse terminée par une lampe allumée dans sa cage, épi de petites pointes sur le dos et sous la proue, coque en deux tons (cuivre clair au-dessus du bourrelet, brun sombre dessous), éperon rond cerclé de laiton, nervures de laiton sur les ailerons de queue, sangles rivetées sur la timonerie.

La version 1.7.7 :
* hublots vus de l'intérieur : seul le manchon rond est visible (les parois carrées du trou ne sont plus dessinées), boulons et crabots plus fins ;
* coque plus fidèle à la planche : cuivre plus clair, bordé riveté en grandes tôles (joints en relief, sans quadrillage) et bourrelet de ceinture le long de chaque flanc ;
* tenues de plongée : poids de plomb en cœur devant et derrière, couteau à la ceinture, sortie d'air sur le casque, bottes en acier lisse.

La version 1.7.6 continue les finitions du Nautilus :
* tenues de plongée refaites : corps, bras et jambes en toile arrondie, genouillères, gants, bottes lestées arrondies à sangles de laiton, ceinture de plombs, bouteille d'air Rouquayrol cylindrique à sangles et tuyau jusqu'au casque, support à potence ;
* hublots : visière de laiton au-dessus de chaque hublot à l'extérieur, crabots de serrage et charnière à l'intérieur ;
* hélice à pales vrillées et moyeu arrondi.

La version 1.7.5 retravaille le sas et les finitions du Nautilus :
* sortie du sas : le tunnel vers la mer fait 2 blocs de large et 2,5 de haut, s'ouvre par une vraie ouverture dans la coque (cadre de laiton) et plus aucun hublot ne passe devant ;
* les vannes du sas sont sur de vrais panneaux de commande (manomètre, volant rouge pour remplir, volant de laiton pour vider, étiquettes), loin de la porte, dans le sas et dans le couloir ;
* scaphandres et casques de rechange : casques ronds et lisses, hublots ronds à barreaux, plastron bombé boulonné ;
* hublots vus de l'intérieur plus fins et ronds, fenêtres de la timonerie rondes (le trou carré est caché), ailerons arrière en profil d'aile, cône arrière plus lisse.

La version 1.7.4 continue le Nautilus :
* extérieur lisse : la coque, le capot et la timonerie n'ont plus de quadrillage de plaques, la coque a plus de facettes, la timonerie est arrondie avec un toit bombé ;
* hublots extérieurs ronds, à collerette de laiton boulonnée ;
* vue trouble à travers les vitres en plongée : voiles d'eau de mer derrière les vitres et brouillard sous-marin plus dense ;
* trappes texturées (panneau étanche, couronne de laiton, volant, crabots) et trous d'échelle de 2 blocs de large (panneau d'accès, timonerie, canot) ;
* le sas des scaphandres est équipé : banc, étagère de casques de rechange, chaussures lestées, lampes Ruhmkorff, râtelier de fusils électriques, tuyau d'air enroulé ; un hublot ne traverse plus le sas.

La version 1.7.3 améliore encore le Nautilus :
* toutes les portes des salles font 2 blocs de large, avec deux battants en acajou (hublot à collerette de laiton, panneaux moulurés dorés, ferrures de bronze rivetées) dans un cadre de laiton ;
* les petits passages sont élargis : devant le sas, entre le couloir et la coursive du pont inférieur, palier de l'escalier ;
* par les baies et les hublots, la mer se voit comme quand on nage : brouillard et teinte bleue sous l'eau ;
* les tableaux sont les tableaux vanilla de Minecraft ;
* les matériaux sont affinés : or, laiton et acier polis avec un reflet doux au lieu de taches, tuyaux d'orgue à reflet cylindrique, velours à plis, cuir capitonné patiné, parquet en vannerie dans les salons, carrelage jointoyé ;
* les deux grandes baies du salon sont bordées d'un manchon rond et lisse (boiserie, nervures et large moulure dorées) au lieu d'un trou en escalier ;
* le grand salon est enrichi : vasque en tridacne géante avec sa fontaine, fauteuils et longues-vues tournés vers les baies, palmiers, pilastres cannelés, corniche et rosaces dorées.

La version 1.7.2 corrige et enrichit le Nautilus :
* les hublots, vus de l'intérieur, ont un manchon de cuivre, une collerette de laiton boulonnée et une vitre, au lieu d'un trou carré ;
* le canapé du salon est remis dans le bon sens ;
* les vitrines qui bloquaient la porte de l'escalier sont retirées, et le palier derrière cette porte est assez grand pour passer ;
* l'escalier en colimaçon est refait : marches en bois à nez de laiton, colonne ronde, rampe en spirale sur balustres ;
* les cabines et le quartier de l'équipage sont plus meublés (armoires, horloges, porte-manteaux, bibliothèque, fauteuil, tapis, échiquier, cadres, deux couchettes de plus).

La version 1.7.1 améliore le Nautilus :
* l'ordre de plongée referme lui-même les panneaux ouverts, et les messages au pilote ne sont plus masqués par la jauge de profondeur ;
* les couloirs sont plus larges ;
* les murs intérieurs sont lisses (peinture, boiseries, damas), et leur texture court d'un bloc à l'autre sans répétition visible ;
* l'extérieur est caréné : capot à épaules arrondies, timonerie arrondie à toit bombé, capot du projecteur arrondi, quilles et ailerons lisses, coque plus ronde ;
* le mobilier est retravaillé : orgue monumental, globe, scaphandres, lustres, plafonniers, fauteuils, Chesterfield et canot.

La version 1.7.0 ajoute le **Nautilus** (`nautilus`), reproduit d'après la planche de référence,
sans rien changer aux autres navires : intérieur parcourable et étanche, plongée, sas, panneaux
des baies, projecteur, lumières, canot, commandes `/ship nautilus`, itinéraires sous-marins.
La version 1.6.1 améliore le dirigeable (hélice à 8 pales en pagaie, nez à nervures en laiton et
collier doré, cerclages et suspentes plus épais terminés par des chaînes de maillons dorés,
volant d'inertie, tuyau en laiton, couleurs plus chaudes) et donne du relief aux voiles de la
galère, du galion et du vaisseau (ombre vers les bords, coutures et ralingue plus visibles).
La version 1.6.0 ajoute le **dirigeable steampunk** (`steampunk_airship`), un véhicule volant
reproduit d'après l'image de référence, avec sa propre physique de vol, ses itinéraires aériens
en 3D et son pilote automatique, sans rien changer aux six navires.
La version 1.5.6 aménage encore les grandes cabines du galion et du vaisseau : lambris à lisse
dorée, lustres à bougies, carré autour du mât d'artimon et buffets dans le vaisseau.
La version 1.5.5 orne les tambours des roues du bateau à vapeur d'un éventail doré et refait ses
cheminées en viroles de fer rivetées.
La version 1.5.4 sculpte un vrai lion couronné à la proue du galion et du vaisseau, une volute
dorée à celle de la galère, et donne au galion les dorures polies et les voiles patinées du
vaisseau.
La version 1.5.3 refait la tête du dragon de la galère rouge, donne à tous les navires les
lanternes du bateau à vapeur, prolonge le pont jusqu'à la proue et la poupe, et fait suivre les
écoutes quand les voiles sont carguées (plus de cordage qui s'arrête dans le vide).
La version 1.5.2 supprime tout scintillement des textures (z-fighting) sur les six navires,
raccorde la proue et la poupe de la galère, de la galère rouge et du voilier elfique à leur coque
(plus aucun vide entre les deux), garde les voiles du voilier elfique établies à l'arrêt (un ancien
fichier de configuration est mis à jour automatiquement) et refait les lanternes et les textures
du bateau à vapeur.
La version 1.5.1 soigne encore l'aspect des quatre navires de l'image : le bateau à vapeur a
**une roue à aubes de chaque côté**, des canons sur barbettes, une rambarde sur le rouf et des
cheminées couronnées ; le voilier elfique porte une rose des vents dorée, des volutes et des ailes
dorées ; la galère rouge porte la tête du dragon à la proue (crête et moustaches dorées) et sa queue à la poupe, sa voile des bandes
de ris ; les sabords du vaisseau de guerre sont encadrés d'or, sa coque peinte prend la lumière et ses voiles ont des laizes, une patine et des renforts cousus ; le voilier elfique a une coque bleu nuit semée d'étoiles, des voiles aux coutures rayonnantes et un pont incrusté d'or.
La version 1.5.0 ajoute la galère rouge, le bateau à roue à vapeur et le voilier elfique, d'après
l'image de référence ; le galion et le vaisseau de guerre flottent plus haut sur une coque plus
profonde et plus arrondie, et leurs voiles sont orientées et plus gonflées. La galère d'origine
n'a pas changé (géométrie vérifiée au millième de bloc).
La version 1.3.0 ajoute le grand vaisseau de guerre sans rien changer aux deux premiers navires.
La version 1.2.0 avait ajouté le grand galion **sans rien changer à la galère** : même modèle, mêmes
textures, mêmes animations, mêmes réglages, mêmes commandes ; les galères déjà posées dans le
monde et les ferries existants continuent de fonctionner (un test vérifie que la géométrie de
la galère est identique, au millième de bloc, à celle de la version 1.1.1).

## Installation

Serveur **et** clients : `medieval-ships-1.42.0.jar` + [Fabric API](https://modrinth.com/mod/fabric-api)
0.141.6+1.21.11 (ou plus récent pour 1.21.11), Fabric Loader ≥ 0.18, Java 21.

## Compilation

```
./gradlew build          # jar dans build/libs/
./gradlew test           # tests unitaires (physique, collisions, pilote auto, modèle)
./gradlew runClient      # client de développement
./gradlew runServer      # serveur dédié de développement
```

Les versions sont dans `gradle.properties` (Yarn `1.21.11+build.6`, Loom 1.14.10,
Fabric API 0.141.6+1.21.11). Si Gradle ne trouve pas une version, prenez la plus récente
pour 1.21.11 sur <https://fabricmc.net/develop>.

## Documentation

* [Guide des commandes administrateur](docs/COMMANDES.md)
* [Le pont-levis automatique : installation sur votre tablier, détection, gabarit, cycle, sécurités, réglages](docs/PONT_LEVIS.md)
* [Les dix portes animées (1.31.0) : pose, accès, redstone, leviers liés, commandes `/porte`, quêtes et PNJ](docs/PORTES.md)
* [Le Nautilus : salles, équipements, commandes, itinéraires sous-marins](docs/NAUTILUS.md)
* [Le Grand Dirigeable de Cristal](docs/CRYSTAL_PLAN.md), [le Navire Volant Rustique](docs/SKIFF_PLAN.md),
  [la Jonque du Dragon](docs/JUNK_PLAN.md) : plans, pièces, pilotage, réglages, limites
* [Le Navire royal au lion](docs/RoyalLion_PLAN.md), [le Navire forteresse](docs/Fortress_PLAN.md),
  [le Navire à vapeur à engrenages](docs/GearSteam_PLAN.md) (1.27.0) : plans, pièces, passerelle, pilotage, limites
* [Créer un ferry automatique](docs/FERRY.md)
* [Modèle Blockbench, textures et animations](docs/MODELE.md)
* [Architecture technique (marche sur le pont, collisions, IA, performances)](docs/ARCHITECTURE.md)
* [Tests effectués et non effectués](docs/TESTS.md)
* [Les tentes en un bloc : pose, retrait, commandes, meubles, tentes de marchands, camp militaire, tentes de marché](docs/TENTES.md)
* [Références du lot 2 : classement des images (bateaux, tentes marchandes)](docs/REFERENCES_LOT2.md)
* [Les huit charrettes en un bloc : ids, pose, retrait, commandes, performances](docs/CHARRETTES.md)
* [Les huit ateliers d'artisanat en un bloc : ids, pose, retrait, commandes, particules, point d'accroche des métiers](docs/ATELIERS.md)
* [La Forge divine steampunk (1.34.0) : pose, retrait, animation et activité, clic droit, `/forge`, API, modèles](docs/FORGE.md)
* [Les navires fantômes (1.35.0) : Drakkar fantôme et Sloop fantôme, invocation, aspect, effets, limites](docs/FANTOMES.md)
* [Les décorations nécromantiques (1.36.0) : 80 objets (20 décorations × 4 variantes), pose, retrait, `/necro deplacer`, animation, effets, réglages](docs/NECRO.md)
* [Les liquides nécromantiques (1.36.0) : sang, corruption impie, essence nécrotique, seaux, comportement, réglages, limites](docs/LIQUIDES.md)
* [Les décorations de jungle (1.37.0) : 20 objets, pose, pont et plateforme praticables, échelle, retrait, animation](docs/JUNGLE.md)
* [La végétation nécromantique (1.37.0) : 40 plantes et 4 terres, ids, patterns Axiom/WorldEdit, sols, réglages](docs/VEGETATION.md)
* [Les épaves de navires (1.38.0) : 82 objets, variantes, pose, exploration, commandes, réglages, limites](docs/EPAVES.md)
* [Les décorations « Champ de bataille » (1.39.0, 1.40.0) : 195 objets en deux séries (60 dont 27 en six couleurs), pose, commandes, animations déclenchées des engins de siège, effets, réglages, limites](docs/BATAILLE.md)
* [Les engins de siège interactifs (1.41.0) : tir, rechargement, munitions portées, stocks, visée, mode combat, événements de bataille, API](docs/SIEGE.md)
* [La caméra de pilotage et les sons des véhicules (1.42.0) : commandes, réglages, distances par navire, profils sonores](docs/CAMERA_ET_SONS.md)
* [Les caravanes de voyage (1.42.0) : invocation, pilotage, passagers, commandes, API, réglages](docs/CARAVANES.md)
* [Les chevaux et armures des caravanes (1.42.0) : cheval externe ou de secours, robes, contrat des armures](docs/CARAVANES_CHEVAUX.md)
* [Les sons des véhicules (1.42.0) : événements, profils, synthèse](docs/SONS_VEHICULES.md)

## Configuration

`config/medievalships.json` (créé au premier lancement, rechargeable avec `/ship reload`) —
la configuration par défaut se trouve dans [`config/medievalships.json`](config/medievalships.json).
Elle a trois parties : `server` (réglages communs), `drawbridges` (ponts-levis : défauts et profils de gabarit, voir
[docs/PONT_LEVIS.md](docs/PONT_LEVIS.md#configuration-configmedievalshipsjson-section-drawbridges-ship-reload)) et `ships` (un bloc par navire, `galley`,
`galleon`, `warship`, `medieval_galley`, `steam_paddleboat` et `elven_sailboat` ; les blocs des
nouveaux navires sont ajoutés automatiquement à un fichier existant). Un ancien fichier (version 1.0/1.1, réglages « à plat ») est converti
automatiquement : ses valeurs deviennent celles de la galère.
La section `liquids` (1.36.0) règle les trois liquides nécromantiques : voir [docs/LIQUIDES.md](docs/LIQUIDES.md#configuration-configmedievalshipsjson-section-liquids).

**`server`**

| Clé | Défaut | Rôle |
|---|---|---|
| `announceDepartures`, `announceRadius` | true, 40 | annonces de départ / d'arrivée |
| `chunkLoadAutopilotShips`, `chunkLoadRadius` | true, 2 | garder chargés les chunks des ferries |
| `adminPermissionLevel` | 2 | niveau requis pour `/ship` et la récupération des navires |
| `placeRequiresAdmin` | false | réserver la mise à l'eau aux administrateurs (et aux joueurs de `placeAllowedPlayers`) |
| `placeAdminOnly` | `[]` | vaisseaux réservés aux administrateurs, ex. `["sky_leviathan"]` |
| `placeAllowedPlayers` | `[]` | joueurs (pseudo ou UUID) autorisés à placer même quand c'est réservé aux administrateurs |
| `playerDestinations` | true | les joueurs à bord peuvent donner une destination (`/pilote goto`) |
| `playerDestinationMaxDistance` | 1000 | distance maximale d'une destination donnée par un joueur non administrateur |

**`ships.galley` / `ships.galleon` / `ships.warship`**

| Clé | Galère | Galion | Vaisseau | Rôle |
|---|---|---|---|---|
| `slowSpeed` / `normalSpeed` / `fastSpeed` | 2.5 / 5.5 / 8.5 | 2 / 4.5 / 7.5 | 1.8 / 3.8 / 6.5 | allures (blocs/s) |
| `reverseSpeed` | 1.8 | 1.0 | 0.8 | marche arrière |
| `acceleration`, `braking` | 0.9, 1.8 | 0.35, 0.6 | 0.22, 0.4 | blocs/s² |
| `waterDrag` | 0.18 | 0.07 | 0.05 | perte de vitesse en roue libre (plus bas = plus d'inertie) |
| `maxTurnRate`, `minTurnFactor` | 16, 0.3 | 8, 0.1 | 5.5, 0.08 | rotation max (°/s), part disponible à l'arrêt |
| `helmRate`, `helmReturnRate`, `turnResponse`, `turnSpeedLoss` | 1.6, 1, 1.6, 0.22 | 0.9, 0.6, 0.6, 0.12 | 0.6, 0.4, 0.4, 0.08 | réactivité de la barre, inertie de rotation, ralentissement en virage |
| `waveRocking` | 1.0 | 1.0 | 1.0 | amplitude du roulis visuel (0 = désactivé ; les grands navires roulent naturellement moins) |
| `aiWaypointRadius`, `aiStopRadius`, `aiLookahead`, `aiProbeDistance` | 7, 2, 12, 36 | 12, 3, 22, 64 | 18, 4, 32, 90 | pilote automatique : rayons, anticipation, portée de détection |
| `aiDefaultWaitSeconds`, `aiStuckSeconds`, `aiTurnAroundSpeed` | 300, 6, 0.4 | 300, 10, 2 | 300, 15, 2.4 | attente par défaut, détection de blocage, vitesse en demi-tour |
| `furlSailWhenStopped` | true | true | true | carguer les voiles à l'arrêt |

**`ships.medieval_galley` / `ships.steam_paddleboat` / `ships.elven_sailboat`** (mêmes clés)

| Clé | Galère rouge | Bateau à vapeur | Voilier elfique |
|---|---|---|---|
| `slowSpeed` / `normalSpeed` / `fastSpeed` | 2.8 / 6 / 9.5 | 2.2 / 5 / 7.5 | 3 / 6.8 / 10.5 |
| `reverseSpeed` | 2.0 | 2.5 | 1.5 |
| `acceleration`, `braking` | 1.1, 2.0 | 0.5, 1.4 | 0.8, 1.2 |
| `waterDrag` | 0.2 | 0.12 | 0.1 |
| `maxTurnRate`, `minTurnFactor` | 18, 0.35 | 13, 0.5 | 13, 0.15 |
| `helmRate`, `helmReturnRate`, `turnResponse`, `turnSpeedLoss` | 1.8, 1, 1.8, 0.22 | 1.4, 1, 1.3, 0.15 | 1.2, 0.8, 1.1, 0.1 |
| `waveRocking` | 1.0 | 0.8 | 0.9 |
| `aiWaypointRadius`, `aiStopRadius`, `aiLookahead`, `aiProbeDistance` | 8, 2, 14, 40 | 9, 2, 16, 48 | 9, 2, 16, 48 |
| `aiDefaultWaitSeconds`, `aiStuckSeconds`, `aiTurnAroundSpeed` | 300, 6, 0.4 | 300, 8, 1 | 300, 6, 1.2 |
| `furlSailWhenStopped` | true | false (pas de voile) | false (voiles toujours établies ; un ancien fichier est mis à jour automatiquement) |

**`ships.steampunk_airship`** : mêmes clés de vitesse, d'inertie et de pilote automatique
(vitesses 2,5 / 5 / 8 blocs/s, accélération 0,55, virage maximal 12°/s, peut tourner sur place),
plus un bloc **`flight`** propre aux aéronefs (ajouté automatiquement à un fichier existant) :

| Clé de `flight` | Défaut | Rôle |
|---|---|---|
| `climbSpeed` / `descendSpeed` | 1.6 / 1.3 | vitesses de montée et de descente (blocs/s) |
| `verticalAcceleration` | 0.9 | accélération verticale (blocs/s²) : montée et descente progressives |
| `maxAltitude` | 300 | plafond : hauteur (Y) que le haut du dirigeable ne dépasse jamais |
| `aiClearance` | 5 | pilote automatique : hauteur gardée sous la quille au-dessus du relief et des bâtiments |
| `aiApproachDistance` | 26 | pilote automatique : distance d'une escale où il commence à descendre à sa hauteur |
| `aiLandingClearance` | 1.2 | pilote automatique : hauteur gardée sous la quille en descendant à une escale |
| `sway` | 1.0 | balancement visuel de la nacelle (0 = aucun) |
| `bankAngle` | 6.0 | inclinaison maximale en virage (degrés, visuelle ; bornée selon la taille du vaisseau ; 0 = aucune) |

**`ships.nautilus`** : mêmes clés de vitesse, d'inertie et de pilote automatique (vitesses 2 / 4,5 / 7
blocs/s, accélération 0,35, virage maximal 6°/s), plus un bloc **`dive`** propre aux sous-marins :

| Clé de `dive` | Défaut | Rôle |
|---|---|---|
| `riseSpeed` / `diveSpeed` | 1.1 / 1.1 | vitesses de remontée et de plongée (blocs/s) |
| `verticalAcceleration` | 0.35 | accélération verticale (blocs/s²) : les ballasts répondent lentement |
| `maxDepth` | 120 | profondeur maximale sous la surface |
| `aiClearance` | 3 | pilote automatique : eau gardée sous la quille au-dessus du fond |
| `aiCruiseDepth` | 24 | pilote automatique : profondeur de croisière des étapes sans profondeur indiquée |
| `aiApproachDistance` | 40 | pilote automatique : distance d'une escale où il remonte à sa profondeur |

## Le Vieux Corsaire (`old_corsair`)

![Le Vieux Corsaire : planche de référence et captures en jeu](docs/comparaison_old_corsair.png)

Vieux brick pirate d'un capitaine expérimenté : coque noire à bandes crème, rapiécée (bordages remplacés
d'autres essences, tôles rivetées, plaque crème en travers des bandes), château arrière à galeries et fenêtres
éclairées, deux mâts aux voiles carrées brique délavées et rapiécées de beige, brigantine, focs, beaupré à
lanternes, pavillons noirs à tête de mort. Le guide complet (pose, pilotage, pièces, portes, sièges,
itinéraires, réglages, mobilier pièce par pièce, rapport de test) est dans
[docs/CORSAIR_PLAN.md](docs/CORSAIR_PLAN.md).

* **Obtenir / poser** : objet *Le Vieux Corsaire* (créatif) ou `/ship give old_corsair` ; clic droit sur
  l'eau : il est mis à l'eau seulement s'il y a assez d'eau profonde et de place pour toute la coque, la quille
  (3,9 blocs sous la flottaison), le beaupré et le gui (≈ 55 × 10 blocs).
* **Piloter** : clic droit sur la roue du gaillard d'arrière (le pilote se tient debout derrière la roue) ;
  Z/S vitesse (S ralentit puis recule), Q/D barre, Espace / Ctrl allure supérieure / inférieure, Maj quitter.
  Lourd : il met longtemps à prendre son erre et à s'arrêter, vire large, ralentit en virage.
* **À bord** : clic droit sur la coque pour monter ; on marche sur le pont, le gaillard d'arrière et dans toutes
  les pièces pendant la navigation (la cale reste sèche sous la flottaison) ; escaliers entre les niveaux ;
  portes au clic droit (cabine du capitaine à deux battants, salle commune, cuisine, deux postes d'équipage) ;
  23 places assises (Maj pour se lever, on se relève à côté du siège).
* **Animations et effets** : voiles qui respirent au vent et se carguent à l'arrêt, cordages lâches (bras des
  vergues, étais entre les mâts, garde de la corne, haubans du bout-dehors) qui se balancent, roue et safran qui suivent la barre,
  deux pavillons noirs qui ondulent, lanternes qui se balancent, roulis et tangage légers avec gîte dans les
  virages, écume à l'étrave et sillage ; sons de vieille coque qui grince, de gréement, de toile, de vague
  d'étrave, et le feu de la cuisine qui crépite et fume.
* **Pilote automatique** : itinéraires maritimes (`/ship route create <nom> [pingpong|loop|once]`,
  `addpoint`, `addstop <nom> [secondes] [nom]`, `edit <nom> <n°> speed|wait|yaw`, `assign`) ; il quitte le
  port, suit l'itinéraire en évitant côtes et rochers, anticipe les virages, ralentit, accoste, attend et repart.
* **Réglages** : bloc `ships.old_corsair` de `config/medievalships.json` (vitesses 1,8 / 4,2 / 7 blocs/s,
  marche arrière 0,9, accélération 0,28, virage maximal 7°/s, roulis 0,8).

## Le Léviathan des Cieux (`sky_leviathan`)

![Le Léviathan des Cieux : planche de référence et captures en jeu](docs/comparaison_sky_leviathan.png)

Immense dirigeable pirate steampunk : un ballon en œuf de plaques turquoise et de grands panneaux de bois,
cerclé, drapé de toiles noires, une ferrure à engrenage et pointe au nez, des ailerons noirs en aile de
chauve-souris à la queue, et dessous, pendu à ses chaînes, cordages et filets, un vrai navire pirate aux
voiles noires. Le guide complet (pose, pilotage, pièces, portes, sièges, itinéraires, réglages, mobilier,
limites) est dans [docs/LEVIATHAN_PLAN.md](docs/LEVIATHAN_PLAN.md).

* **Obtenir / poser** : objet *Le Léviathan des Cieux* (créatif) ou `/ship give sky_leviathan` ; clic droit
  sur le sol, l'eau ou un toit : il apparaît au-dessus, s'il y a la place pour tout le vaisseau
  (≈ 67 × 25 × 48 blocs).
* **Piloter** : clic droit sur la roue du château arrière ; Z/S vitesse, Q/D cap, **Espace monter, Ctrl
  descendre** (relâchées : il garde son altitude), Maj quitter. Très lourd : forte inertie, larges virages,
  changements d'altitude progressifs, il se stabilise seul.
* **À bord** : clic droit sur la coque pour monter ; on marche sur les ponts et dans toutes les pièces en
  vol ; portes et trappes au clic droit ; échelles de la tour (jusqu'au pont d'observation) et de la cale ;
  26 places assises.
* **Animations et effets** : ailerons qui suivent la barre et la montée / descente et frémissent au vent,
  voiles noires qui respirent, pavillon pirate, banderoles et draperies qui se balancent, engrenages de la
  tour et de la salle des machines et pistons qui tournent avec la vitesse (immobiles à l'arrêt), chaudière
  qui vibre, vapeur aux soupapes, aux vannes, aux tuyaux de la tour et aux évents, sons de machine (vanilla),
  léger flottement du vaisseau.
* **Pilote automatique** : itinéraires aériens 3D (`/ship route create <nom> air`, `addstop`, `addpoint`,
  `edit … altitude|speed|wait|yaw`, `assign`), comme le dirigeable steampunk.
* **Réglages** : bloc `ships.sky_leviathan` de `config/medievalships.json` (vitesses 2 / 4,2 / 6,8 blocs/s,
  accélération 0,3, virage maximal 6,5°/s) et son bloc `flight` (montée 1,2, descente 1,0, marge de 8 blocs
  au-dessus du relief pour le pilote automatique).

## Structure du projet

```
blockbench/galley.bbmodel        galère éditable (texture intégrée, 6 animations)
blockbench/galleon.bbmodel       grand galion éditable (2 textures intégrées, 4 animations)
blockbench/warship.bbmodel       grand vaisseau de guerre éditable (2 textures intégrées, 4 animations)
blockbench/medieval_galley.bbmodel   galère rouge éditable (texture intégrée, 5 animations)
blockbench/steam_paddleboat.bbmodel  bateau à roue à vapeur éditable (texture intégrée, 3 animations)
blockbench/elven_sailboat.bbmodel    voilier elfique éditable (texture intégrée, 5 animations)
blockbench/steampunk_airship.bbmodel dirigeable steampunk éditable
blockbench/nautilus.bbmodel          Nautilus éditable (texture intégrée, 23 animations : hélice, moteur, barre, 17 portes, panneaux, eau du sas)
src/main/resources/.../interiors/    salles du Nautilus (grille des cloisons, portes, échelles, sas) et mobilier
config/medievalships.json        configuration par défaut
docs/                            documentation et aperçu
src/main/java/.../core           navigation en Java pur (testée)
src/main/java/...                entité, commandes, données, réseau, mixin
src/client/java/...              rendu, visée, transport du joueur sur le pont
src/test/java/...                tests JUnit
tools/                           générateurs des modèles et rendu d'aperçu (Python)
```

## Tentes (un bloc = une tente)

![Les six tentes](docs/preview_tentes.png)

Six tentes médiévales de décor, chacune étant **un seul bloc** à poser : clic droit au sol, l'entrée face au
joueur, et la tente entière (toile, poteaux, cordes, plancher, lanternes, meubles) est dessinée à partir de ce bloc
comme les navires le sont de leur entité. Casser le bloc d'ancrage (ou `/tent remove`) retire tout. Les meubles des
mods de décoration (Furnish, Farmer's Delight, Farmhouse Decorations, Lands of Icaria, Mebahel Dwarven) sont dessinés
en place, purement visuels, avec un bloc vanilla ou une boîte de substitution quand un mod manque ; poteaux,
planchers, rambardes et meubles pleins ont des collisions ; rien ne « tick ».

| id | nom | emprise (l × h × p, blocs) | cubes |
|----|-----|-----|-----|
| `tent_command` | Grande tente de commandement : 4 gros poteaux penchés, plancher, rambardes, roue de navire, table de stratégie | 10,5 × 8,3 × 8,4 | 449 |
| `tent_adventurer` | Petite tente d'aventurier : A-frame beige, deux pans ouverts, caisse, tonneau, couchage | 8,3 × 3,8 × 8,8 | 154 |
| `tent_market` | Grand abri de marché : grande toile sur poteaux, fanions rouges, étals, marchandises, tonneaux | 11,5 × 5,7 × 10,7 | 318 |
| `tent_camp` | Tente triangulaire de campement : A-frame rustique, entrée ouverte, couchage, rangements | 7,7 × 4,3 × 8,4 | 153 |
| `tent_dwelling` | Tente d'habitation : intérieur au tapis rouge, lit, table, coffres, et pavillon à tables et bancs | 7,9 × 4,8 × 9,7 | 441 |
| `tent_chief` | Grande tente de chef : plan polygonal, cône rayé beige/rouge/sombre, piliers, mobilier riche | 10,3 × 8,1 × 10 | 673 |

Onglet créatif « Tentes », `/tent give|place|remove|list|types` (admin, `/ship give <id>` marche aussi), réglages
`tentDecorDistance` / `tentRenderDistance`. Détails, liste des meubles par tente et tests dans
[docs/TENTES.md](docs/TENTES.md).

## Charrettes (un bloc = une charrette)

Huit charrettes médiévales de décor, **statiques** (pas de déplacement, pas d'IA, pas d'animation), chacune étant
**un seul bloc** à poser comme les tentes : clic droit au sol, l'avant (timon ou brancards) face au joueur, après
vérification que l'emprise est libre ; la charrette entière est dessinée à partir de ce bloc. Casser le bloc
d'ancrage (ou `/cart remove`) retire tout.

| id | nom | emprise (l × h × p, blocs) | cubes |
|----|-----|-----|-----|
| `cart_covered_white` | Charrette couverte blanche : grand chariot, bâche blanche sur arceaux, deux lanternes, banc et chargement | 3,0 × 3,3 × 6,0 | 431 |
| `cart_hay` | Charrette de foin : ridelles basses à barreaux, bottes de foin cordées, tonneau | 3,1 × 2,1 × 5,6 | 276 |
| `cart_merchant_wagon` | Roulotte de marchand : parois rouges à pilastres dorés, toit bombé, volets, jardinières, porte, marches | 2,9 × 3,2 × 4,6 | 323 |
| `cart_market` | Charrette de marché : auvent rayé rouge et blanc, cagettes de fruits et légumes, lanterne, tonneau | 3,6 × 2,9 × 5,1 | 293 |
| `cart_logs` | Charrette de bûcheron : plateau robuste, neuf rondins sanglés | 3,0 × 2,6 × 5,7 | 239 |
| `cart_open` | Charrette de transport : ridelles en barrières, deux grandes roues, brancards | 2,7 × 1,8 × 4,8 | 110 |
| `cart_covered_teal` | Charrette couverte turquoise : bâche turquoise bordée d'or, lanterne, quatre roues | 2,6 × 2,9 × 4,3 | 371 |
| `cart_barrels` | Charrette à tonneaux : deux grandes roues, gros tonneaux cerclés, lanterne sur poteau | 2,8 × 2,2 × 4,6 | 280 |

Onglet créatif « Charrettes », `/cart give|place|remove|list|types` (admin ; alias de `/tent`, et `/ship give <id>`
marche aussi), mêmes réglages de distance que les tentes (`tentDecorDistance` / `tentRenderDistance`). Détails et
tests dans [docs/CHARRETTES.md](docs/CHARRETTES.md).

## Ateliers (un bloc = un atelier)

Huit ateliers d'artisanat médiévaux (l'établi du joaillier depuis 1.22.0), **statiques**, chacun étant **un seul bloc** à poser comme les tentes et les
charrettes : clic droit au sol, l'avant face au joueur, après vérification que l'emprise est libre ; l'atelier entier
est dessiné à partir de ce bloc, avec quelques particules discrètes (fumée de la forge, glyphes de l'enchanteur...).
Casser le bloc d'ancrage (ou `/workshop remove`) retire tout. Ce sont **des objets à poser** : le mod n'a ni
recettes, ni interface de fabrication, ni progression. Depuis 1.22.0, un clic droit déclenche un point d'accroche
générique (événement `WorkshopUseCallback`, ou commande du serveur par métier : `"workshopCommands"`), pour relier un
système de métiers existant ; sinon il affiche un court message.

| id | nom |
|----|-----|
| `workshop_blacksmith` | Atelier du forgeron (Blacksmith's Workshop) |
| `workshop_leatherworker` | Atelier du tailleur de cuir (Leatherworker's Workshop) |
| `workshop_tailor` | Atelier du tailleur de lin (Tailor's Workshop) |
| `workshop_engineer` | Atelier de l'ingénieur (Engineer's Workshop) |
| `workshop_cook` | Atelier du cuisinier (Cook's Workshop) |
| `workshop_alchemist` | Atelier de l'alchimiste (Alchemist's Workshop) |
| `workshop_enchanter` | Atelier de l'enchanteur (Enchanter's Workshop) |
| `workshop_jeweler` | Établi du joaillier (Jeweller's Workbench), 1.22.0 |

Onglet créatif « Ateliers », `/workshop give|place|remove|list|types` (admin ; alias `/atelier`, et
`/ship give <id>` marche aussi), mêmes réglages de distance que les tentes. Détails et tests dans
[docs/ATELIERS.md](docs/ATELIERS.md).

Depuis 1.34.0, l'onglet contient aussi la **Forge divine steampunk** (`forge_divine`, environ 13 x 10 x 6 blocs) :
animée, mise en activité par `/forge animer` ou l'API, même clic droit que les ateliers — voir [docs/FORGE.md](docs/FORGE.md).
