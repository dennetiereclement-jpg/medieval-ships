# Navires fantômes (1.35.0)

Deux navires spectraux, chacun avec son propre objet et sa propre entité :

| | Drakkar fantôme | Sloop fantôme |
|---|---|---|
| Identifiant | `medievalships:ghost_viking` | `medievalships:ghost_sloop` |
| Navire d'origine | la galère médiévale rouge (`medieval_galley`) | le petit voilier de commerce (`trade_sloop`) |
| Taille, ponts, sièges, collisions | ceux de la galère rouge : 28 blocs hors tout, 10 places (barreur, 8 bancs de nage, proue) | ceux du sloop : 15 blocs de coque (≈ 20 hors tout), 5 places (barre, deux bancs, proue, poupe) |
| Animations | rames, vent dans la voile, voile carguée, gouvernail, drapeau | vent dans les voiles, voiles carguées, barre, lanternes et cordages qui se balancent |
| Passerelle, échelles de coupée | celles de la galère rouge | aucune passerelle (comme le sloop), ses échelles de coupée |

Ce sont des **variantes** de leur navire d'origine (`ShipType.variant`) : même géométrie (la même instance), même
disposition, même physique et mêmes allures par défaut, mêmes sièges, collisions du pont, animations, passerelle,
échelles de coupée, pilotage, pilote automatique, itinéraires et destinations, même synchronisation multijoueur et même
sauvegarde. Seuls l'aspect et les effets changent. La galère rouge et le sloop ne changent pas.

## Les obtenir et les invoquer

Dans l'onglet créatif **Navires médiévaux** (et Outils) : *Drakkar fantôme*, *Sloop fantôme*. Clic droit sur l'eau
avec l'objet, comme pour les autres navires.

```
/give @p medievalships:ghost_viking
/give @p medievalships:ghost_sloop
/ship give ghost_viking [joueurs]
/ship give ghost_sloop [joueurs]

/ship spawn ghost_viking                       # sur l'eau, à la position de la commande
/ship spawn ghost_sloop ~ ~ ~ 90               # position et cap
/ship spawn ghost_viking route <nom> wait named "Le Vaisseau des Brumes"
/summon medievalships:ghost_viking ~ ~ ~
/summon medievalships:ghost_sloop ~ ~ ~
```

`/ship spawn` cherche de l'eau libre autour du point et refuse s'il n'y en a pas ; `/summon` pose l'entité exactement
au point donné : sur l'eau, il flotte aussitôt ; sur la terre ferme, il y reste échoué (comme les autres navires).
Toutes les commandes `/ship` (itinéraires, `as`, `test`, `speed`, `ai`, `captain`, `disembark`…) et `/pilote` les
acceptent comme n'importe quel vaisseau ; dans les sélecteurs, leur type s'écrit `ghost_viking` / `ghost_sloop`.

**Aucune apparition naturelle** : ils n'apparaissent que par l'objet, `/ship spawn` ou `/summon`.

## Aspect

* Le **modèle** est celui du navire d'origine (le même modèle chargé une seule fois, son maillage cuit partagé), avec la
  texture spectrale `textures/entity/ghost_<id>.png` (même disposition des UV que l'original) : bois sombre fissuré,
  métal vert-de-gris, voiles pâles déchirées.
* Trois passes : le navire sans ses voiles en **découpe** (trous nets, aucune transparence) ; les **voiles**
  (os `sail` du drakkar, `sail_main` et `sail_jib` du sloop, les seules zones à transparence partielle) dans une passe
  **translucide** ; puis le **masque émissif** `ghost_<id>_glow.png` par-dessus, en pleine lumière (calque
  `entityTranslucentEmissive`, qui lit l'intensité dans l'alpha du masque) : fissures, runes des boucliers, yeux et
  gueule du dragon, bords des déchirures, lanternes, filins. Il luit à moitié le jour et pleinement la nuit, avec une
  lente pulsation (période 5,5 s). Sans masque (pack de ressources qui le retire), le navire est dessiné sans lueur.
* La passe émissive ne dessine que les faces dont les UV touchent un texel allumé du masque (environ un quart des
  faces du drakkar, un tiers de celles du sloop), avec le même maillage cuit, le même tri par cellule et les mêmes
  règles de faces arrière que le navire.
* La passerelle et les échelles de coupée gardent l'atlas partagé `gangplank.png` ; un pack de ressources peut fournir
  `textures/entity/gangplank_ghost_<id>.png` (même disposition) pour les rendre fantômes aussi.

## Effets (côté client uniquement)

* Âmes (particules d'âmes et d'âmes de sculk) et lueurs turquoise le long de la ligne de flottaison et autour des voiles.
* Une brume pâle, basse et lente autour de la coque (quelques volutes à la fois).
* Un carillon spectral très espacé (environ toutes les 20 s la nuit, 40 s le jour).
* Un peu plus visibles la nuit (environ deux fois plus de particules).
* Rien à plus de 32 blocs de la coque, rien avec le réglage de particules « Minimales », moitié moins avec
  « Réduites » ; aucun calcul ni paquet côté serveur.

## Réglages

Chaque fantôme a sa propre section dans `config/medievalships.json` (`ships.ghost_viking`, `ships.ghost_sloop`) :
au premier démarrage en 1.35.0 elle reprend les valeurs de la section de son navire d'origine (vitesses, inertie,
pilote automatique…), puis elle est indépendante. Les autorisations de placement sont par identifiant : pour réserver
un fantôme aux administrateurs, ajoutez `ghost_viking` / `ghost_sloop` à `placeAdminOnly`. Un profil de pont-levis
propre au fantôme est utilisé s'il existe, sinon celui de son navire d'origine.

## Limites

* L'aspect est le seul changement : un fantôme n'est pas intangible (on marche sur son pont, il heurte les quais).
* Les shaders (Iris) peuvent dessiner la lueur différemment ; le découpage par cellules est alors coupé comme pour tous
  les navires.
* Testé automatiquement : JUnit (`GhostShipsTest`) et en jeu, en solo et sur serveur dédié, avec Fabric API seule,
  Lithium, les mods de décoration et Sodium (`GhostShipGameTest`, 98 vérifications par variante, toutes réussies) ;
  le rendu réel des passes translucide et émissive n'est jugé que sur les captures (pas de mesure de pixels), et pas
  sous Iris.
* Tests en jeu seuls : `./gradlew runProductionClientGameTest -PgametestOnly=fantomes`.

## Lueur de nuit (1.35.1)

La nuit (selon l'heure du client), un navire fantôme se donne une lumière propre (niveau de lumière de bloc 9 au cœur de la nuit, `GhostShips.NIGHT_SELF_LIGHT`) : sa coque reste visible dans le noir. Son masque émissif est dessiné deux fois, ce qui rend les texels faibles bien lumineux et sature les plus forts ; ses particules spectrales sont plus nombreuses (jusqu'à x2,8 le long de la coque, x2,6 aux mâts). De jour, rien ne change. Coût : une passe émissive de plus la nuit, sur les seules faces qui luisent.
