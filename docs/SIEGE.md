# Engins de siège interactifs (1.41.0)

Les engins du [champ de bataille](BATAILLE.md) ne sont plus seulement des décors : le **trébuchet**
(`bataille_trebuchet_<couleur>`) et la **baliste** (`bataille_baliste`) **tirent**, se **rechargent** avec une munition que
le joueur **porte dans ses bras** depuis un stock, et **pivotent** sous la main d'un pilote. Tout se fait au clic, **sans
commande ni interface**, y compris en **mode Aventure** (serveur de jeu de rôle). Les administrateurs et les mods
d'événements de l'utilisateur pilotent le tout par des **commandes** et une **API Java** (événements de bataille).

Rien ne touche jamais le monde : **aucun bloc n'est modifié, aucune entité projectile n'est créée** ; le projectile est l'os
animé du modèle (tourné avec l'engin), l'impact est un son et de la poussière. En mode **combat** (réglage), l'impact blesse
les ennemis **PvE seulement**.

## Les états d'un engin

| État | Mot des commandes | Ce qu'on voit | Ce qu'on peut faire |
|---|---|---|---|
| Chargé | `charge` | trébuchet : pose de repos, boulet dans la fronde ; baliste : fin de `tension`, carreau en place, corde tirée | tirer (clic droit), le manœuvrer |
| En tir | `tir` | l'animation `tir` (le projectile part avec le mécanisme), sons et poussière à l'impact | rien (il tire) |
| Déchargé | `decharge` | fin de `tir` (bras levé / corde relâchée), **sans munition** | le recharger avec la bonne munition, le manœuvrer |
| En rechargement | `rechargement` | l'animation de rechargement (`rechargement` ~8 s pour le trébuchet, `rechargement_arme` ~5 s pour la baliste) ; le joueur qui recharge actionne le treuil | rien (personne ne tire) |
| Endommagé | `endommage` | le modèle `bataille_trebuchet_endommage` / `bataille_baliste_endommagee` à la même place | ne tire jamais |
| En construction | `construction` | le modèle `bataille_trebuchet_construction` / `bataille_baliste_construction` | ne tire jamais |

* Un engin **nouvellement posé** est **chargé** (réglage `engineInitialState`). Les engins déjà posés sur la carte avant la
  1.41.0 gardent leur id, leur modèle, leur taille et leurs collisions ; ils deviennent simplement utilisables (chargés).
* L'état, le lacet et le pilote sont tenus **par le serveur** (entité de bloc), **sauvegardés** et **synchronisés** à tous
  les clients qui voient l'engin.
* Si un modèle n'a pas encore son animation de rechargement, le mod prend l'ancienne : `retour` pour le trébuchet,
  `rechargement` puis `tension` pour la baliste (elle finit tendue). Sans aucune, le rechargement dure 8 s / 5 s sans
  animation.
* Tant que les modèles de la baliste endommagée et en construction ne sont pas dans le mod, `endommage` / `construction`
  laissent la baliste à sa place, déchargée, et elle **ne tire plus** (règle de secours) ; le bon modèle apparaît dès qu'il
  est livré, sans rien changer d'autre.

## Pour les joueurs (aucune commande, aucune interface)

| Geste | Effet |
|---|---|
| **Clic droit** sur un engin **chargé**, mains libres | **tir** : le projectile part avec le mécanisme, sons, poussière à l'impact ; l'engin devient **déchargé** |
| Clic droit sur un engin **déchargé**, mains libres | message discret dans la barre d'action : « **Cet engin doit être rechargé.** » |
| **Clic droit sur un stock** (tas de boulets, stock de projectiles, stocks des tentes de ravitaillement), mains libres | la munition apparaît **dans les bras** (boulet pour le trébuchet, grande flèche pour la baliste, selon la zone cliquée) |
| Clic droit sur un engin déchargé **en portant la bonne munition** | **rechargement** : la munition quitte les bras, apparaît sur le modèle, animation de rechargement, le joueur actionne le treuil, puis l'engin est **chargé** |
| **Maj + clic droit au sol** en portant une munition | elle est **posée au sol** (elle reste là, sauvegardée) |
| **Clic droit** sur une munition au sol, bras vides | la ramasser (n'importe quel joueur) |
| **Maj + clic droit** sur un engin, mains libres | prendre le **contrôle** (un seul pilote à la fois) |
| En contrôle : **regarder** | l'engin **pivote progressivement** vers le regard (lacet seulement), dans sa plage autour de son orientation de pose : trébuchet **±30°** à **15°/s**, baliste **±60°** à **45°/s** ; sons de bois et de roues |
| En contrôle : **clic droit** | tirer (s'il est chargé), où qu'on regarde |
| En contrôle : **Maj + clic droit**, **Échap** (ou tout autre écran : inventaire, discussion), **trop loin** (> 6 blocs), **mort**, **déconnexion** | lâcher l'engin |

* « Mains libres » = rien dans la main principale.
* Le clic sur **n'importe quelle partie visible** de l'engin compte : le client lance un rayon sur les boîtes de collision
  de la décoration, ses zones de stock et (pour un engin) son enveloppe entière, puis envoie le clic au serveur, qui
  **revérifie tout** (distance, ligne de vue, état, mains libres). Un client tricheur n'obtient rien.
* Le lacet de l'engin est sauvegardé. Ses **collisions restent celles de son orientation de pose** (les boîtes ne tournent
  pas) ; le modèle, le projectile et le point d'impact tournent avec lui.
* Un engin ne pivote ni pendant un tir ni pendant un rechargement.

### Porter une munition

* La munition portée **n'est pas un objet d'inventaire** : c'est un état attaché au joueur (côté serveur), synchronisé à
  tous les joueurs qui le voient. **Une seule** à la fois.
* Tout le monde la voit **dans ses bras** (boulet contre la poitrine, grande flèche à l'horizontale, les deux bras posés pour
  la porter), et le joueur la voit **en première personne** (rien d'autre dans les mains pendant ce temps).
* Pendant le port : **vitesse −25 %** (`carrySlowdown`), **pas de sprint**, **pas d'attaque** (y compris Better Combat :
  `PlayerEntity#attack` est annulé), **pas d'utilisation d'objet** (donc pas de sort lancé depuis un objet, Spell Engine).
* **Mort ou déconnexion** en portant : la munition est **posée au sol** là où était le joueur.
* **Anti-duplication** : tout se passe sur le serveur, en une étape : un stock n'est décompté qu'une fois, une munition au sol
  disparaît au moment où on la ramasse (deux joueurs ne l'ont jamais tous les deux), une munition chargée dans un engin
  n'existe plus nulle part.

## Les stocks

* Interactifs : `bataille_tas_boulets` (boulets), `bataille_stock_projectiles` (boulets **et** grandes flèches selon la zone
  cliquée), les stocks de la tente de ravitaillement (agent tentes). Zones lues du descripteur :
  `"stocks": [{"ammo": "boulet"|"fleche", "box": [x0,y0,z0,x1,y1,z1], "bones": ["stock_boulet_0", …]}]` (boîte en blocs
  du modèle ; os dans l'ordre où ils disparaissent). Sans ce champ : le tas entier donne des boulets ; le stock de projectiles
  donne des boulets à gauche, des flèches à droite.
* Chaque stock posé a un **mode** : `illimite` (par défaut, réglage `stockMode`) ou `limite` : autant de munitions que d'os
  (ou `stockLimitedCount` sans os) ; chaque munition prise **cache un os** ; à 0 : « Ce stock est vide. ».
* **Réapprovisionnement** automatique (une munition toutes les `stockResupplySeconds`), **désactivé par défaut** pour les
  stocks limités (`stockResupply`).
* Commande admin **par stock** : `/bataille stock <x y z> info | illimite | remplir | limite [n] | reappro oui [secondes] | reappro non`.

## Mode combat

Réglage `server.bataille.siegeCombat` : `decoratif` (par défaut : personne n'est blessé) ou `combat`.

* **Trébuchet** : dégâts de **zone** au point et au moment de l'impact (`trebuchetDamage`, rayon `trebuchetRadius`, la moitié
  au bord du rayon).
* **Baliste** : dégâts **directs** à la **première cible valide** le long de la trajectoire du carreau (`balisteDamage`) ; un
  mur arrête le carreau.
* **Cibles** : monstres hostiles, entités portant le **tag** `enemyTag` (`/tag @e add ennemi`) ou dans l'**équipe**
  `enemyTeam` (scoreboard). **Jamais un joueur**, **jamais l'équipe du tireur** ; jamais un villageois, un animal ou un
  golem non marqués.
* La **règle d'hostilité** des mods de l'utilisateur (`BatailleApi.setRegleHostilite`) a le dernier mot (sauf pour les
  joueurs et l'équipe du tireur) : groupes, factions…
* Dans les deux modes : **aucun bloc modifié, aucune entité projectile**.

## Événements de bataille (commandes admin, blocs de commande, scripts de quêtes)

Les objets **liés** à un événement (engins, stocks, tentes, autres décorations du champ de bataille, munitions au sol)
gardent leur état **au moment du lien** ; l'événement peut les remettre tous dans cet état ou leur donner un état.
Les objets **non liés ne sont jamais touchés**.

| Commande | Effet |
|---|---|
| `/bataille evenement lier <id> <x y z>` | lie l'objet (son ancre ou n'importe quel bloc dedans) |
| `/bataille evenement lier <id> rayon <r>` | lie tous les objets et munitions au sol à moins de `r` blocs |
| `/bataille evenement delier <x y z>` | délie l'objet |
| `/bataille evenement reinitialiser <id>` | **tous les objets liés reviennent à leur état du lien** : type, état de l'engin, lacet, comptes des stocks, état des tentes ; les munitions au sol liées sont supprimées ; les munitions portées venant de ces stocks sont retirées des bras |
| `/bataille evenement etat <id> <état>` | donne l'état à tous les objets liés qui le prennent |
| `/bataille evenement liste` | les événements, leurs objets, leur génération, ceux en attente |
| `/bataille etat <x y z> <état>` | un engin `charge`, `decharge`, `endommage`, `construction` ; une tente de guerre `intacte`, `endommagee`, `detruite` — **même position, même orientation** ; le type d'origine est retenu (un engin endommagé redevient le bon trébuchet coloré) |
| `/bataille engin <x y z> info \| tirer \| recharger` | état et lacet, un tir, un rechargement sans munition |
| `/bataille munition <joueurs> boulet \| fleche \| aucune` | met une munition dans les bras (ou les vide, sans rien poser) |

* Objets dans des **tronçons non chargés** : le changement leur est appliqué **à leur chargement** (compteur de génération
  par événement ; le dernier « réinitialiser » puis le dernier état).
* Identifiants d'événement : lettres, chiffres, `_ - . :` (64 au plus). Un objet appartient à un seul événement (le lier
  ailleurs le déplace).
* Événements sauvegardés avec le monde (`data/medievalships_bataille_evenements.dat`).

## API Java : `fr.medievalships.api.BatailleApi`

Tout s'appelle sur le fil du serveur.

* **Événements** : `lier(server, id, world, pos)`, `lierRayon(server, id, world, centre, rayon)`, `delier(server, world, pos)`,
  `reinitialiser(server, id)`, `etatEvenement(server, id, état)`, `etat(world, pos, état)`, `etatActuel(world, pos)`,
  `evenements(server)`, `objetsLies(server, id)`.
* **Engins et munitions** : `tirer(world, pos, tireur)`, `recharger(world, pos)`, `donnerMunition(joueur, munition)`,
  `munitionPortee(joueur)`.
* **Règle d'hostilité** : `setRegleHostilite((world, tireur, cible) -> Boolean.TRUE | Boolean.FALSE | null)`.
* **Soins** (lits des tentes de guerre, agent tentes) : `setSoinsActifs(boolean)`, `soinsActifs()`.
* **Rappels** (`Event` Fabric) : `TIR`, `IMPACT` (point, cibles touchées), `RECHARGEMENT` (début / fin), `MUNITION_PRISE`,
  `MUNITION_DEPOSEE` (« depose », « mort », « deconnexion »), `LIT` et `ENCLUME` (appelés par les tentes de guerre).

```java
BatailleApi.lier(server, "vague_1", world, pos);
BatailleApi.IMPACT.register((world, engin, point, tireur, touches) -> MesVagues.impact(point, touches));
BatailleApi.setRegleHostilite((world, tireur, cible) -> MesFactions.ennemis(tireur, cible) ? Boolean.TRUE : null);
BatailleApi.reinitialiser(server, "vague_1");
```

## Descripteur `"engine"` (modèles)

```json
"engine": {"kind": "trebuchet", "ammo": "boulet", "ammo_bone": "projectile", "fire": "tir", "reload": "rechargement",
           "loaded_pose": "repos", "unloaded_pose": "tir", "impact": "fx_impact_0", "yaw_limit": 30, "turn_speed": 15,
           "damaged": "bataille_trebuchet_endommage", "construction": "bataille_trebuchet_construction"}
```

Chaque champ absent prend la valeur par défaut de l'engin (celles du tableau ci-dessus) ; tant que le descripteur n'a pas de
bloc `"engine"`, le trébuchet et la baliste utilisent ces valeurs. Le temps de l'impact est celui de l'événement `impact` de
l'animation `fire` dans `"anims"` (trébuchet 3,3 s, baliste 0,55 s), le point celui de l'os `impact` (`fx_impact_0`).

## Nouveaux ids (1.41.0)

| Id | Rôle |
|---|---|
| `bataille_baliste_endommagee` | état endommagé de la baliste (onglet, après la série 2) |
| `bataille_baliste_construction` | état en construction de la baliste (onglet) |
| `bataille_munition_boulet` | modèle du boulet porté et posé au sol (ne se pose pas comme décoration, hors onglet) |
| `bataille_munition_fleche` | modèle de la grande flèche portée et posée au sol (idem) |

Leurs modèles viennent de la branche des modèles du siège ; tant qu'un descripteur manque, l'objet ne se pose pas (message
rouge) et la munition est dessinée avec le modèle du **grand boulet** / de la **grande flèche de baliste**. Entité de la
munition au sol : `medievalships:munition_siege` (sauvegardée, jamais invoquée par `/summon`).

## Réglages (`config/medievalships.json`, `"server": {"bataille": {...}}`, lus par le serveur)

| Clé | Défaut | Rôle |
|---|---|---|
| `siegeInteract` | `true` | les joueurs peuvent tirer, recharger, manœuvrer, porter (sinon : décors ; commandes et API restent) |
| `siegeCombat` | `"decoratif"` | `"decoratif"` ou `"combat"` |
| `trebuchetDamage`, `trebuchetRadius` | `20.0`, `4.0` | dégâts (demi-cœurs) et rayon (blocs) de l'impact du trébuchet |
| `balisteDamage` | `16.0` | dégâts du carreau |
| `enemyTag`, `enemyTeam` | `"ennemi"`, `"ennemi"` | le tag et l'équipe qui marquent un ennemi |
| `engineInitialState` | `"charge"` | état d'un engin nouvellement posé (`charge` / `decharge`) |
| `trebuchetYawLimit`, `trebuchetTurnSpeed`, `balisteYawLimit`, `balisteTurnSpeed` | `-1` | plage (°) et vitesse (°/s) ; `-1` = celles du descripteur (±30° à 15°/s, ±60° à 45°/s) |
| `controlDistance` | `6.0` | au-delà, le pilote lâche l'engin |
| `carrySlowdown` | `0.25` | ralentissement pendant le port |
| `stockMode` | `"illimite"` | mode d'un stock nouvellement posé |
| `stockLimitedCount` | `6` | munitions d'une zone limitée sans os |
| `stockResupply`, `stockResupplySeconds` | `false`, `300` | réapprovisionnement des stocks limités |

Les réglages d'affichage existants (`siegeAnimations`, `siegeSounds`, distances) restent ceux de chaque client.

## Limites connues

* Les collisions d'un engin tourné restent celles de son orientation de pose.
* Les modèles `rechargement` (trébuchet, 8 s, treuil) / `rechargement_arme` (baliste, 5 s), les états de la baliste, les
  zones et os des stocks (tas de boulets : une zone de 9 boulets ; stock de projectiles : boulets 6, râtelier de flèches 5,
  caisse de flèches 3 — chaque zone a son propre compte) et les modèles des munitions viennent de la branche des modèles du
  siège (fusionnée). Sans eux, les animations et modèles de secours ci-dessus sont utilisés.
* La munition portée n'est pas sauvegardée avec le joueur : elle est posée au sol à la déconnexion (un arrêt brutal du
  serveur la perd ; le stock a déjà été décompté).
* Un pilote qui change de dimension lâche l'engin (trop loin) ; une munition portée le suit.
