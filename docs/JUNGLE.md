# Décorations de jungle (1.37.0)

Vingt décorations sur le thème d'une **ancienne civilisation** et d'**expéditions disparues** : charrette renversée,
camps abandonnés (feu éteint), statues moussues, totem, pont de corde effondré, pièges, cage, arches, colonnes, autel,
disque à runes, bannières, lanternes, paniers, plateforme d'observation avec son échelle, bassin… **20 objets**
`medievalships:jungle_<nom>`, tous dans l'onglet créatif **Décorations de jungle**. Une seule variante : couleurs
naturelles de la jungle (bois ancien, pierre grise, mousse, lianes, tissus décolorés, végétation tropicale).

Comme les [décorations nécromantiques](NECRO.md) et les [décorations de rue](DECORATIONS.md), **chaque décoration est UN
seul bloc** : on pose le bloc d'ancrage, la décoration entière (jusqu'à 8 blocs de large) est dessinée à partir de lui,
tournée vers le joueur qui la pose. Elles utilisent le même bloc, la même entité de bloc et le même rendu animé que les
décorations nécromantiques : lianes et tissus qui ondulent, lanternes et cage qui se balancent, flammes animées, eau du
bassin animée, runes légèrement lumineuses, insectes, feuilles qui tombent — tout côté client.

**Aucune génération naturelle** : elles n'existent que là où un joueur ou un administrateur les pose.

## Les vingt décorations

| n° | Décoration | Groupe | Taille prévue (l × h × p, blocs) | Objet (`medievalships:` + …) |
|---|---|---|---|---|
| 1 | Charrette d'explorateur renversée (*Overturned Explorer's Cart*) | A | 4 × 2,5 × 3 | `jungle_charrette_renversee` |
| 2 | Petit camp abandonné (*Small Abandoned Camp*) | A | 4,5 × 3 × 4 | `jungle_camp_abandonne` |
| 3 | Statue ancienne moussue (*Mossy Ancient Statue*) | B | 3 × 4,5 × 3 | `jungle_statue_moussue` |
| 4 | Totem tribal cassé (*Broken Tribal Totem*) | A | 2,5 × 4,5 × 2,5 | `jungle_totem_casse` |
| 5 | Pont de corde effondré (*Collapsed Rope Bridge*) — on marche dessus | C | 8 × 3,5 × 3 | `jungle_pont_corde` |
| 6 | Piège à pointes (*Spike Trap*) | A | 4 × 1,6 × 3 | `jungle_piege_pointes` |
| 7 | Cage de prisonnier (*Prisoner Cage*) | A | 3,5 × 4 × 2 | `jungle_cage_prisonnier` |
| 8 | Caisses d'exploration (*Expedition Crates*) | A | 4 × 2,5 × 3 | `jungle_caisses_exploration` |
| 9 | Arche ruinée (*Ruined Arch*) — on passe dessous | B | 5 × 5 × 2 | `jungle_arche_ruinee` |
| 10 | Colonne brisée (*Broken Column*) | B | 5 × 4 × 2,5 | `jungle_colonne_brisee` |
| 11 | Autel sacrificiel (*Sacrificial Altar*) | B | 4 × 2,5 × 2,5 | `jungle_autel_sacrificiel` |
| 12 | Disque ancien (*Ancient Disc*) | B | 4 × 4 × 1,5 | `jungle_disque_ancien` |
| 13 | Bannières rituelles (*Ritual Banners*) | C | 4 × 4 × 1 | `jungle_bannieres_rituelles` |
| 14 | Lanternes suspendues (*Hanging Lanterns*) | C | 4 × 3,5 × 1 | `jungle_lanternes_suspendues` |
| 15 | Paniers tressés (*Woven Baskets*) | C | 3,5 × 2 × 2,5 | `jungle_paniers_tresses` |
| 16 | Plateforme d'observation (*Lookout Platform*) — on marche dessus, échelle | C | 3,5 × 5 × 3,5 | `jungle_plateforme_observation` |
| 17 | Statue serpent (*Serpent Statue*) | B | 4 × 3,5 × 4 | `jungle_statue_serpent` |
| 18 | Arche naturelle (*Natural Arch*) — on passe dessous | B | 4,5 × 3,5 × 3 | `jungle_arche_naturelle` |
| 19 | Épave de tente (*Tent Wreck*) | A | 4 × 3 × 3,5 | `jungle_epave_tente` |
| 20 | Bassin ancien (*Ancient Basin*) | C | 4 × 1,3 × 4 | `jungle_bassin_ancien` |

Groupes de modélisation (un atlas de texture par groupe, `textures/entity/jungle_<a|b|c>.png`) : **A** camps et
expéditions, **B** pierre et ruines, **C** cordes, tissus, paniers et eau. La taille réelle est l'emprise (`extent`) du
descripteur de chaque décoration ; celle du tableau est la taille prévue, utilisée seulement si le descripteur manque.

Noms affichés : « Charrette d'explorateur renversée », « Pont de corde effondré »… en français, « Overturned Explorer's
Cart »… en anglais. Le camp de jungle (`jungle_camp_abandonne`) et le camp nécromantique (`necro_camp_abandonne_<variante>`)
sont deux objets différents.

## Obtenir

- **Onglet créatif** « Décorations de jungle » : les 20 objets, dans l'ordre du tableau.
- **Commande vanilla** : `/give @p medievalships:jungle_pont_corde` (`/give @p medievalships:jungle_lanternes_suspendues 4`…).
- **Commande du mod** (administrateurs) : `/jungle give jungle_pont_corde [joueurs]`.

## Poser

- **À la main** : clic droit avec l'objet sur le sol. La décoration fait face au joueur (son avant vers lui). Il faut la
  place de toute son emprise (air, plantes, neige : recouvertes, jamais détruites) et un sol plein dessous ; sinon un
  message rouge dit ce qui gêne et rien n'est posé. En survie l'objet est consommé.
- **Par commande** (administrateurs) :

```
/jungle place jungle_statue_moussue                      (à sa position, tournée selon son regard)
/jungle place jungle_pont_corde ~ ~ ~6 north             (position et orientation : north, south, east, west)
/jungle list                                             (les décorations de jungle chargées, les plus proches d'abord)
/jungle types                                            (les 20 ids et leurs noms)
```

- **Lumière** : le bloc d'ancrage éclaire selon le champ `light` du descripteur (lanternes, bougies de l'autel, runes du
  disque), par le moteur de lumière vanilla ; les cubes lumineux du modèle (`glow*`) sont dessinés en pleine lumière.
- **Persistance** : c'est un bloc (type et orientation dans son état) : la décoration reste après un redémarrage, ses
  collisions reviennent avec son tronçon.
- **Résistance** : comme les décorations nécromantiques, elles résistent aux explosions et aux pistons, ni le Wither ni le
  dragon ne les détruisent (tags `minecraft:wither_immune` et `minecraft:dragon_immune`) ; elles se cassent à la main en
  survie (elles rendent leur objet) et en créatif ; en aventure, impossible de les casser.

## Collisions, pont, plateforme, arches et échelle

- **Collisions** : celles du descripteur (`colliders`, boîtes simplifiées), tournées avec la décoration ; les
  particules, le feuillage, les tissus et les petits éléments ne bloquent pas. Côté client elles sont prédites comme
  pour les tentes (pas d'à-coups).
- **Pont de corde** et **plateforme d'observation** : leurs planches sont des boîtes de plancher ; on y marche et on y
  reste à la hauteur du plancher. Sur un serveur dédié, un joueur debout sur le plancher d'une décoration (ou accroché à
  son échelle) n'est pas pris pour un joueur qui vole : le contrôle anti-vol du serveur tient compte de ces boîtes.
- **Arches** (arche ruinée, arche naturelle) : le passage dessous reste libre (au moins 2,1 blocs de haut et 1 bloc de
  large).
- **Échelle** (plateforme d'observation) : champ `ladders` du descripteur, une boîte qui couvre l'échelle du sol
  jusqu'au plancher + 0,2. Un joueur ou un mob dans cette boîte grimpe **comme à une échelle vanilla** : avancer contre
  l'échelle fait monter, s'accroupir fait tenir, relâcher fait redescendre lentement, pas de dégâts de chute. La face de la
  boîte tournée vers le centre de la décoration est un **appui mince** (1/8 de bloc, toute la hauteur de la boîte) contre
  lequel on pousse, comme le mur derrière une échelle vanilla ; en haut, on passe par l'ouverture du garde-corps. La même
  zone est calculée côté client (qui prédit la montée) et côté serveur, à partir des décorations connues (pas de
  balayage du monde, rien par tick).

## Animation et effets (côté client)

- **Animation** (sans entité) : os `sway_*` qui se balancent comme un pendule autour de leur pivot (± 5° et ± 2°, 3 s :
  lanternes, cage), `wave_*` / `wavez_*` qui ondulent autour de leur bord haut (± 5°, 2,2 s : bannières, tissus, lianes),
  `flicker_*` (flammes : étirement vertical irrégulier, lueur qui scintille), `bob_*` (± 0,5 pixel, 3 s : surface de
  l'eau, nénuphars), `flip_<nom>_f<k>` (images successives, environ 5 par seconde : eau du bassin, flammes), `pulse_*`
  (runes du disque). Chaque décoration a sa propre phase. Voir le contrat des os dans [NECRO.md](NECRO.md#contrat-des-fichiers-pour-modifier-ou-ajouter-un-modèle).
- **Particules** aux points `fx_*` des modèles, couleurs naturelles : runes turquoise (`fx_rise`, `fx_glint`), flammes
  normales (`fx_flame`), gouttes d'eau (`fx_drip`), bulles (`fx_bubble`), feuilles vertes qui tombent (`fx_leaf`), petits
  insectes et lucioles (`fx_insect`, la luciole du jeu quand elle existe). **Au plus 3 particules par seconde** par
  décoration (réglage « Toutes »), 40 % en « Réduites », aucune en « Minimales ».
- **Sons d'ambiance** discrets et espacés (25 à 75 s), sons vanilla : grincements de bois et de cordes (cage, lanternes,
  pont, plateforme), clapotis (bassin), insectes (paniers) ; les autres décorations sont silencieuses.
- **Seulement près du joueur** : effets à moins de 24 blocs, animation à moins de 32 blocs (au-delà la décoration est
  dessinée immobile), petits détails (`detail`) à moins de 24 blocs, rien au-delà de 64 blocs ni hors du champ de
  vision. **Rien n'est calculé par tick côté serveur.**

## Configuration

Section `jungle` de la partie `server` de `config/medievalships.json` (lue par **chaque client** dans son propre fichier,
comme la section `necro`, mêmes champs et mêmes bornes ; en solo, `/ship reload` la recharge) :

```json
"jungle": {
  "renderDistance": 64.0,
  "detailDistance": 24.0,
  "animationDistance": 32.0,
  "effectsDistance": 24.0,
  "particles": true,
  "sounds": true
}
```

| réglage | effet | bornes |
|---|---|---|
| `renderDistance` | distance de dessin (blocs) | 8 – 512 |
| `detailDistance` | petits détails (os `detail`) | 0 – 256 |
| `animationDistance` | balancements, ondulations, flammes, eau ; au-delà, immobile | 0 – 256 (0 : jamais animées) |
| `effectsDistance` | particules et sons | 0 – 64 |
| `particles` | particules des décorations de jungle (suit aussi le réglage de particules du jeu) | |
| `sounds` | sons d'ambiance des décorations de jungle | |

Un fichier sans cette section reçoit les valeurs par défaut.

## Retirer, déplacer

- **Casser** le bloc d'ancrage (au pied, au centre de l'emprise) : en créatif il disparaît, en survie il rend l'objet.
- **Retrait administrateur** : `/jungle remove x y z` ou `/jungle remove nearest` (seulement les décorations de jungle),
  ou `/tent remove x y z` / `/tent remove nearest` (toutes les décorations, tentes, charrettes…). Rien ne reste : ni
  bloc, ni collision, ni lumière, ni objet lâché. `/tent list` les liste aussi.
- **Déplacer** : `/jungle deplacer <x y z de départ> <x y z d'arrivée> [north|south|east|west]` (alias `/jungle move`).
  Sans orientation, elle garde la sienne ; si la nouvelle place n'est pas libre, elle **reste où elle était** et le message
  dit ce qui gêne.

## Contrat des fichiers

- **Descripteur** : `assets/medievalships/jungle/jungle_<nom>.json`, au format des décorations : `model`, `texture`,
  `decor` (null), `extent`, `colliders`, `light`, `group`, et `ladders` (facultatif : liste de boîtes
  `[x0, y0, z0, x1, y1, z1]` où l'on grimpe). Repère : blocs, origine au centre du bloc d'ancrage, y = 0 dessus du sol,
  +z vers le joueur qui pose, +x à droite vue de face ; les boîtes tournent avec la décoration.
- **Modèle** : `models/entity/jungle_<nom>.bbmodel` (généré par `tools/jungle/generate_jungle_<nom>.py`), atlas du
  groupe `textures/entity/jungle_<a|b|c>.png`, icône `textures/item/jungle_<nom>.png`.
- **Fichiers d'enregistrement** (états de bloc sur le modèle invisible `block/jungle`, définitions et modèles d'objet, noms
  fr_fr / en_us, tags d'immunité) : `python3 tools/jungle/write_jungle_registry.py` (idempotent).
- **Liste fixe** : `fr.medievalships.core.JungleTypes` (dans l'ordre de la planche). Un descripteur absent ou illisible
  n'empêche jamais le démarrage : l'objet est enregistré avec une enveloppe par défaut (la taille prévue, sans collision)
  et le serveur écrit un avertissement (« Jungle decoration without a valid descriptor… »).

## Tests

- **JUnit** (`JungleTest`, `NecroMotionTest`) : 20 ids dans l'ordre fixe, famille `jungle`, même liste que l'outil
  d'enregistrement, descripteurs lus quand présents (sinon enveloppe par défaut et liste des manquants), noms et accords,
  fichiers d'enregistrement et tags d'immunité, section de configuration, échelles lues et tournées comme les
  collisions avec leur appui, contrat des os des modèles présents ; mouvements des nouveaux os (balancement, ondulation,
  flamme, va-et-vient, images successives) petits, à leur période, déphasés.
- **En jeu** (`JungleGameTest`, branché dans `ShipClientGameTest`, solo, après redémarrage et serveur dédié,
  `-PgametestOnly=jungle` pour le jouer seul) : onglet et 20 objets ; 20 descripteurs et modèles ; trois décorations
  posées par le clic droit d'un joueur en survie (objet consommé, orientation), les autres par `/jungle place` ; bloc,
  orientation, entité de bloc, collisions (serveur et client), lumière ; marcher sur le pont et sur la plateforme (hauteur
  du plancher), cinq secondes sur la plateforme sans être expulsé par le serveur dédié, passer sous les deux arches,
  grimper à l'échelle en tenant « avancer » jusqu'au plancher ; aventure : impossible à casser ; particules et sons
  comptés ; animation de près, immobile de loin ; `/tent list`, `/jungle list`, `/jungle deplacer`, `/jungle remove` (et
  son refus pour une décoration de rue), `/tent remove` ; quatre décorations retrouvées après le redémarrage ; captures
  `jungle_1_les_vingt_jour`, `jungle_2_les_vingt_nuit`, `jungle_3_paniers_lanternes_pres`, `jungle_4_pont_cage_arche_pres`,
  `jungle_5_sur_la_plateforme`, `jungle_6_echelle_plateforme`, `jungle_7_apres_redemarrage`.

## Limites (honnêtes)

- Les collisions, le plancher du pont et de la plateforme, le passage des arches et la boîte d'échelle viennent des
  descripteurs écrits avec les modèles : le code les lit tels quels.
- L'échelle demande de pousser contre son appui (comme une échelle vanilla contre son mur) : arrivé latéralement sans
  pousser vers la plateforme, on ne monte pas.
- Les réglages sont **par client** (chacun lit son fichier) : un serveur ne peut pas imposer les distances ni couper les
  effets de ses joueurs.
- Particules et sons sont des effets vanilla : leur aspect exact dépend du jeu (et des packs de ressources) ; la luciole
  n'est utilisée que si la version du jeu la fournit.
- Pas de recette : les objets s'obtiennent en créatif ou par commande.
- Le rendu n'a pas été regardé à l'œil par l'auteur de cette page : voir les captures du test en jeu.
