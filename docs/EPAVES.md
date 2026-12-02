# Épaves de navires (1.38.0)

Chaque navire du mod a son **épave** : un décor posé en un bloc, dessiné à partir du modèle du navire lui-même, réellement
endommagé (coque trouée aux planches coupées, mâts brisés et couchés, voiles déchirées, canons renversés, enveloppe de
dirigeable crevée et affaissée…), couché sur le côté et à moitié enfoui, sur terre, dans l'eau ou au fond de la mer. Elle
existe en **4 variantes** : classique, sous-marine, jungle et maudite (aux couleurs nécrotiques, violet) ; les deux navires
fantômes ont aussi la leur. **82 objets** `medievalships:epave_…` (20 navires × 4 variantes + 2 épaves fantômes), tous dans
l'onglet créatif
**Épaves de navires**.

Une épave est **statique** : aucune IA, aucune physique, aucune gravité, aucun butin, aucun mob ; **aucune génération
naturelle** (elle n'existe que là où un joueur ou un administrateur la pose). Rien ne tourne côté serveur.

> État de la 1.38.0 : les épaves du **grand galion** et du **dirigeable steampunk** (les deux pilotes) sont faites. Les
> 18 autres navires (et donc les deux épaves fantômes, qui reprennent la géométrie de la galère rouge et du sloop) ont
> déjà leurs objets, leurs noms et des icônes provisoires, mais **ne peuvent pas encore être posés** : un message rouge le
> dit (« … n'est pas encore disponible : la géométrie de l'épave de ce navire (wreck/<id>.patch.json) n'a pas encore été
> générée »). Leurs géométries viendront des générateurs `tools/wreck/generate_wreck_<id>.py`.

## Les objets

`medievalships:epave_<navire>_<variante>` pour les 20 navires de base, `medievalships:epave_ghost_viking` et
`medievalships:epave_ghost_sloop` pour les navires fantômes.

| Navire (`<navire>`) | Nom français de l'épave | Disponible |
|---|---|---|
| `galley` | Épave de galère | non (à venir) |
| `galleon` | Épave de grand galion | **oui** |
| `warship` | Épave de grand vaisseau de guerre | non |
| `medieval_galley` | Épave de galère rouge | non |
| `steam_paddleboat` | Épave de bateau à roue à vapeur | non |
| `elven_sailboat` | Épave de voilier elfique | non |
| `steampunk_airship` | Épave de dirigeable steampunk | **oui** |
| `nautilus` | Épave de Nautilus | non |
| `old_corsair` | Épave de Vieux Corsaire | non |
| `sky_leviathan` | Épave de Léviathan des Cieux | non |
| `crystal_airship` | Épave de Grand Dirigeable de Cristal | non |
| `rustic_skiff` | Épave de Navire Volant Rustique | non |
| `dragon_junk` | Épave de Jonque du Dragon | non |
| `hot_air_balloon` | Épave de montgolfière steampunk | non |
| `blue_frigate` | Épave de grand navire aux voiles bleues | non |
| `rowboat` | Épave de petite barque | non |
| `trade_sloop` | Épave de petit voilier de commerce | non |
| `royal_lion_ship` | Épave de navire royal au lion | non |
| `fortress_ship` | Épave de navire forteresse | non |
| `gear_steamship` | Épave de navire à vapeur à engrenages | non |
| (fantômes) `epave_ghost_viking`, `epave_ghost_sloop` | Épave de drakkar fantôme, Épave de sloop fantôme | non |

### Les 4 variantes (`<variante>`)

| Suffixe | Nom affiché | Aspect |
|---|---|---|
| `classique` | (classique) / *(Classic)* | navire échoué, abandonné : bois vieilli et grisé, taches d'eau, cordages qui pendent, lambeaux de voiles, brume |
| `sous_marine` | (sous-marine) / *(Sunken)* | coulé depuis longtemps : teinte bleu-vert, algues hautes qui ondulent, varech, balanes, coquillages, coraux, rouille sur le fer, bulles |
| `jungle` | (jungle) / *(Jungle)* | envahi : mousse en relief, lianes pendantes qui ondulent, racines, fougères, fleurs, feuilles qui tombent, insectes |
| `maudite` | (maudite) / *(Cursed)* | bois sombre corrompu, fissures et veines violettes, cristaux violets lumineux qui pulsent, flammes spectrales, ossements, chaînes, brume, murmures |

La maudite prend les matériaux et les teintes de la variante **nécrotique** des [décorations nécromantiques](NECRO.md)
(violet `#9B3BFF`). Les quatre couleurs des premières versions (sang, impie, nécrotique, spectral) ont été abandonnées :
leurs identifiants `epave_<navire>_maudite_<couleur>` n'existent plus. L'épave fantôme a la géométrie de l'épave
de son navire de base et l'aspect du navire fantôme (sa texture spectrale, sa lueur pulsée, sa pâle lumière la nuit).

Les 4 variantes d'un navire ont **la même géométrie et la même pose** ; seuls leurs détails (algues, mousse, cristaux…) et
leurs textures diffèrent.

### Les pilotes

* **Épave de grand galion** (49 × 21 blocs, 20 de haut) : couchée sur tribord (gîte 16°), proue basse (3,5°), quille
  enfouie de 1,15 bloc (la coque repose sur le sol sur toute sa longueur, seule la proue en surplomb) ; grand trou à tribord **au ras du sol**, par lequel on entre à pied dans la **cale** ; autre trou à tribord vers la
  poupe, coque éventrée sous la proue à bâbord et au milieu, bordages arrachés, pont principal crevé (planches soulevées
  autour), bastingage cassé, galerie de poupe enfoncée ; grand mât brisé au-dessus du pont et couché vers la poupe sur la
  dunette, misaine cassée qui pend le long de tribord jusqu'au sol, beaupré arraché planté dans le sol, gouvernail arraché,
  un canon tombé par le trou, deux renversés sur le pont, sabords arrachés ; voiles déchirées (quelques grands trous aux
  bords irréguliers et brûlés, bas effiloché en lanières), cordages arrachés, drapeaux en lambeaux, lanternes éteintes.
* **Épave de dirigeable steampunk** (25 × 19 blocs, 14 de haut) : tombé et posé au sol, nacelle inclinée et **écrasée à
  l'avant** (bordages tassés, soulevés, éventrée des deux côtés, pont crevé) ; **enveloppe crevée et affaissée** sur la
  nacelle, retombant sur les flancs jusqu'au sol, plissée, percée de grands trous et de trous dans sa toile ; filet et
  suspentes détendus et en partie arrachés ; empennage tombé au sol, aileron supérieur arraché, aileron de tribord plié,
  **hélice vrillée** et une pale arrachée par terre ; échappement tordu, lanternes tombées.

## Obtenir

- **Onglet créatif** « Épaves de navires » : les 82 objets, navire par navire (ses 4 variantes à la suite), puis les deux
  épaves fantômes.
- **Commande vanilla** : `/give @p medievalships:epave_galleon_classique`.
- **Commande du mod** (administrateurs) : `/epave give <id> [joueurs]`.

## Poser

- **À la main** : clic droit avec l'objet sur le sol (ou au fond de l'eau). L'épave est posée **la proue vers le joueur**,
  le reste s'étend devant lui (4 orientations). Tant que l'objet est tenu, un **aperçu** translucide de l'épave entière est
  dessiné là où elle irait, vert si elle peut y être posée, rouge sinon, avec la raison dans la barre d'action.
- Une épave peut **chevaucher le terrain** (elle est en partie enfouie) et se poser **sur terre, dans l'eau peu profonde ou
  sous l'eau** : son bloc d'ancrage garde l'eau (aucune bulle d'air). Elle est refusée seulement si : son navire n'est pas
  encore disponible ; le bloc d'ancrage n'est pas libre (air, eau, plantes, neige le sont) ; rien de solide n'est sous
  l'ancre ; plus de 40 % des blocs du bas de sa coque (les 4 couches au-dessus du niveau de l'ancre) sont du terrain plein ;
  moins de 35 % de son emprise a du sol à moins de 4 blocs sous l'ancre (elle surplomberait le vide).
- En survie l'objet est consommé.
- **Commande** (administrateurs) : `/epave place <id> [x y z] [south|west|north|east]` (même contrôle).

## Retirer, déplacer, lister

Une épave ne se casse **ni en survie ni en aventure** (seul le mode créatif le peut), ne saute pas (TNT, creepers, charges
de vent), ne se pousse pas au piston, et ni le dragon ni le Wither ne la détruisent (tags `dragon_immune`,
`wither_immune`). Les administrateurs :

| Commande | Effet |
|---|---|
| `/epave remove [nearest]` ou `/epave remove <x y z>` | retire l'épave la plus proche / celle dont l'ancre est en x y z (l'eau reste) |
| `/tent remove …` | retire aussi les épaves (comme tous les décors posés en un bloc) |
| `/epave deplacer <de x y z> <à x y z> [orientation]` (`move`) | déplace une épave en une commande (refusé, et laissée en place, si la nouvelle place ne convient pas) |
| `/epave list` | les épaves chargées, de la plus proche à la plus lointaine |
| `/epave nearest` (`proche`) | l'épave la plus proche : nom, position, orientation, distance |
| `/epave types` | les 82 identifiants et leurs noms |
| `/epave give <id> [joueurs]` | donne l'objet |

`/wreck` est le même arbre de commandes sous un nom anglais.

## Explorer

Les **collisions** de l'épave sont calculées sur sa géométrie posée et endommagée (coque, ponts, châteaux, cabines,
nacelle ; pas les cordages, voiles, mâts couchés ni petits détails) : voxels d'un quart de bloc fusionnés en boîtes (2 900
pour le galion, 570 pour le dirigeable). On marche sur les ponts même inclinés (marches d'un quart de bloc), on entre dans
la cale du galion par le grand trou de tribord, on passe par les trous de la coque. Côté Java, les boîtes d'une épave sont
rangées dans une grille (cellules de 4 blocs) : un joueur ou un mob ne teste que celles autour de lui.

## Effets (client)

Rien côté serveur ; chaque client, près d'une épave (32 blocs par défaut) :

- os animés des détails : lambeaux de voile et algues qui ondulent, lianes, cordages et chaînes qui se balancent, flammes
  spectrales qui vacillent, cristaux et veines qui pulsent (la lueur de la maudite) ;
- particules (rares, quelques-unes par seconde au plus) : bulles (variante sous-marine, et toute épave posée sous l'eau),
  feuilles qui tombent et insectes (jungle), brume (classique, maudite), flammes spectrales et étincelles violettes
  (maudite ; flammes d'âme et âmes pour les épaves fantômes), âmes, gouttes ;
- sons rares et discrets : grincements de vieux bois (toutes, 30 à 90 s d'intervalle, plus sourds sous l'eau), murmures pour
  la maudite (60 à 150 s).

## Réglages

Section `server.wrecks` de `config/medievalships.json`, lue par **chaque client** (comme `necro`) :

| Clé | Défaut | Effet |
|---|---|---|
| `renderDistance` | 192 | distance de rendu des épaves (16 à 512 blocs) |
| `detailDistance` | 48 | au-delà, les petits détails (os `detail*`) et le gréement du navire ne sont plus dessinés (0 à 256) |
| `animationDistance` | 48 | au-delà, les os animés sont dessinés immobiles (0 à 256) |
| `effectsDistance` | 32 | particules et sons seulement en deçà (0 à 96) |
| `particles` | true | particules (suit aussi le réglage de particules du jeu) |
| `particleChance` | 1.0 | densité des particules (0 aucune, jusqu'à 3) |
| `sounds` | true | grincements et murmures |
| `animation` | true | animation des détails (false : tout immobile) |

## Fonctionnement (pour les développeurs)

- **Pas de copie des modèles** (le jar fait déjà 68 Mo) : une épave = le `.bbmodel` du navire + un **patch géométrique**
  `assets/medievalships/wreck/<navire>.patch.json` (plages d'éléments retirés, éléments ajoutés — morceaux des planches
  coupées avec leurs UV recalculées, éclats, parties déplacées, détails —, os ajoutés et posés, textures ajoutées, pose de
  repos, zones de voiles déchirées). Le client l'applique quand l'épave est dessinée pour la première fois (`WreckPatch`,
  sur un fil de travail : aucune saccade), puis garde le modèle en cache (un par navire, partagé par ses 4 variantes).
- **Textures** : calculées au chargement à partir de celles du navire (`WreckTexture` : transformation par texel et bruit à
  graine fixe ; le même algorithme existe en Python pour les aperçus, un test JUnit vérifie qu'ils donnent les mêmes
  texels), enregistrées comme textures dynamiques ; les voiles déchirées sont des trous alpha 0/255 (bruit basse fréquence
  dont les cellules font le quart du petit côté de la zone déchirée, 6 à 48 texels : quelques grands trous ; bas de chaque
  colonne effiloché en lanières de longueurs inégales ; aucun texel isolé ; bordure de toile brûlée ; les texels qu'utilisent
  d'autres faces du modèle, rangés entre les voiles dans la texture, ne sont jamais touchés) ; les détails utilisent
  un atlas commun `textures/entity/wreck_details.png`.
- **Pose fixe** par navire (gîte, assiette, enfouissement), appliquée par la matrice du rendu et par le calcul des
  collisions, identique pour les 4 variantes.
- **Descripteurs** `assets/medievalships/wreck/epave_<navire>_<variante>.json` : modèle, patch, étendue, boîtes de collision
  en entiers de quarts de bloc (`colliders_q`, lues une fois par navire et partagées par ses variantes), points nommés.
- **Rendu** : renderer d'entité de bloc (`medievalships:wreck`), maillage statique cuit et culture par cellules, os animés du
  contrat des décorations (`sway_`, `wave_`, `flicker_`, `pulse_`…), détails masqués au loin, dessiné hors de son bloc.
- **Outils** : `tools/wreck/` (voir son [README](../tools/wreck/README.md)) ; un générateur par navire.

## Limites et ce qui n'est pas testé

- 18 navires et les 2 épaves fantômes n'ont pas encore leur géométrie : leurs objets existent mais sont refusés à la pose ;
  leurs icônes sont provisoires (le navire intact, teinté selon la variante).
- Le rendu des **épaves fantômes** (texture spectrale, passe émissive du masque, lumière de nuit) est écrit mais **n'a pas
  pu être vu en jeu** : aucune géométrie d'épave fantôme n'existe encore.
- Les collisions suivent la géométrie au quart de bloc : de petits décrochés peuvent gêner par endroits (les ponts encombrés
  du dirigeable surtout) ; les mâts couchés, les voiles et les cordages n'ont pas de collision.
- L'éclairage d'une épave est celui de son bloc d'ancrage (comme les navires et les autres décors) : l'intérieur de la cale
  n'est pas plus sombre que l'extérieur (une plaque sombre peinte au fond de la cale du galion le suggère).
- Les sons et particules sont vérifiés par compteurs dans le test en jeu, pas à l'oreille ; la compatibilité Iris / shaders
  n'est pas testée (la culture par cellules s'y désactive, comme pour les navires).
- Non testé : serveur avec beaucoup d'épaves chargées en même temps (seules 14 à la fois dans le test), résistance réelle à
  une explosion de TNT et au Wither (vérifiée par la valeur de résistance et les tags, pas par une explosion).
