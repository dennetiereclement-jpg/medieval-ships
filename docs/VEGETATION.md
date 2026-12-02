# Végétation nécromantique (1.37.0)

Une végétation pour **recouvrir les sols des zones contaminées** : 10 modèles de plantes dans les 4 variantes des
décorations nécromantiques (40 plantes) et une terre par variante (4 terres), soit **44 blocs**. Ce sont de **vrais blocs**
Minecraft, avec des états simples (aucun, ou `half=lower|upper` pour l'herbe haute) : ils se posent au clic droit comme la
végétation vanilla et s'emploient en masse avec **Axiom** et **WorldEdit** (patterns, brosses, `//set`, `//replace`,
`//overlay`…).

**Aucune génération naturelle, aucune propagation, aucune pousse, aucune disparition** (pas de tick aléatoire : ni la
lumière ni l'obscurité ne les touchent). Elles n'existent que là où un joueur, un admin ou un outil de construction les pose.
Elles marchent en solo comme sur un serveur dédié.

| Variante | Couleurs | Plantes | Extrémités lumineuses | Particules (rares) |
|---|---|---|---|---|
| **Sang** | rouge sang, bordeaux ; tiges presque noires | organiques, petites veines sanguines, gouttes | légères (fleurs, plante épineuse, veines des racines) | poussière rouge, goutte de sang qui tombe |
| **Impie** | vert toxique, vert foncé, taches brunes et jaunâtres | pourries, rongées, empoisonnées | légèrement lumineuses (vert acide) | spores toxiques vertes qui montent |
| **Nécrotique** | noir et violet | tiges noires, éclats violets | extrémités magiques violettes lumineuses | étincelles d'énergie violettes |
| **Spectral** | bleu turquoise **légèrement translucide** | fantomatiques | extrémités turquoise lumineuses | âmes qui montent, poussière turquoise |

## Les 44 identifiants (à copier)

Format exact : `medievalships:<modèle>_<variante>`.

| Modèle | Sang | Impie | Nécrotique | Spectral |
|---|---|---|---|---|
| Herbe courte | `medievalships:herbe_courte_sang` | `medievalships:herbe_courte_impie` | `medievalships:herbe_courte_necrotique` | `medievalships:herbe_courte_spectral` |
| Herbe moyenne | `medievalships:herbe_moyenne_sang` | `medievalships:herbe_moyenne_impie` | `medievalships:herbe_moyenne_necrotique` | `medievalships:herbe_moyenne_spectral` |
| Herbe haute (2 blocs) | `medievalships:herbe_haute_sang` | `medievalships:herbe_haute_impie` | `medievalships:herbe_haute_necrotique` | `medievalships:herbe_haute_spectral` |
| Touffe d'herbe dense | `medievalships:touffe_herbe_sang` | `medievalships:touffe_herbe_impie` | `medievalships:touffe_herbe_necrotique` | `medievalships:touffe_herbe_spectral` |
| Fougère corrompue | `medievalships:fougere_corrompue_sang` | `medievalships:fougere_corrompue_impie` | `medievalships:fougere_corrompue_necrotique` | `medievalships:fougere_corrompue_spectral` |
| Petite plante épineuse | `medievalships:plante_epineuse_sang` | `medievalships:plante_epineuse_impie` | `medievalships:plante_epineuse_necrotique` | `medievalships:plante_epineuse_spectral` |
| Buisson mort contaminé | `medievalships:buisson_mort_sang` | `medievalships:buisson_mort_impie` | `medievalships:buisson_mort_necrotique` | `medievalships:buisson_mort_spectral` |
| Petites fleurs nécromantiques | `medievalships:fleurs_necromantiques_sang` | `medievalships:fleurs_necromantiques_impie` | `medievalships:fleurs_necromantiques_necrotique` | `medievalships:fleurs_necromantiques_spectral` |
| Racines rampantes (à plat) | `medievalships:racines_rampantes_sang` | `medievalships:racines_rampantes_impie` | `medievalships:racines_rampantes_necrotique` | `medievalships:racines_rampantes_spectral` |
| Ronces corrompues | `medievalships:ronces_corrompues_sang` | `medievalships:ronces_corrompues_impie` | `medievalships:ronces_corrompues_necrotique` | `medievalships:ronces_corrompues_spectral` |
| **Terre** | `medievalships:terre_sanguine` | `medievalships:terre_impie` | `medievalships:terre_necrotique` | `medievalships:terre_spectrale` |

Noms en jeu : « Herbe courte (sang) », « Fougère corrompue (nécrotique) », « Terre sanguine »… (anglais : « Short Grass
(Blood) », « Corrupted Fern (Necrotic) », « Sanguine Soil »…).

## Les obtenir

* Onglet créatif vanilla **Blocs naturels** : les 4 terres après la terre racinée, les 40 plantes après le buisson mort.
* Onglets **Décorations nécromantiques – Sang / – Impie / – Nécrotique / – Spectral** (`medievalships:necro_<variante>`,
  ajoutés par les décorations 1.37) : après les décorations de la variante, ses 10 plantes puis sa terre.
* `/give @p medievalships:fleurs_necromantiques_spectral 64`, ou la molette (choix du bloc) en créatif.

## Exemples pour WorldEdit et Axiom

Un champ de chaque variante, posé sur la couche au-dessus du sol (`//overlay` pose sur le dessus des blocs de la sélection ;
avec `//set`, sélectionner la couche d'air au-dessus du sol). Les pourcentages sont des poids relatifs.

**Sang**
```
//overlay 30%medievalships:herbe_courte_sang,20%medievalships:herbe_moyenne_sang,10%medievalships:touffe_herbe_sang,8%medievalships:fleurs_necromantiques_sang,6%medievalships:fougere_corrompue_sang,5%medievalships:plante_epineuse_sang,4%medievalships:ronces_corrompues_sang,3%medievalships:buisson_mort_sang,6%medievalships:racines_rampantes_sang,8%air
```
**Impie**
```
//overlay 30%medievalships:herbe_courte_impie,20%medievalships:herbe_moyenne_impie,10%medievalships:touffe_herbe_impie,8%medievalships:fleurs_necromantiques_impie,6%medievalships:fougere_corrompue_impie,5%medievalships:plante_epineuse_impie,4%medievalships:ronces_corrompues_impie,3%medievalships:buisson_mort_impie,6%medievalships:racines_rampantes_impie,8%air
```
**Nécrotique**
```
//overlay 30%medievalships:herbe_courte_necrotique,20%medievalships:herbe_moyenne_necrotique,10%medievalships:touffe_herbe_necrotique,8%medievalships:fleurs_necromantiques_necrotique,6%medievalships:fougere_corrompue_necrotique,5%medievalships:plante_epineuse_necrotique,4%medievalships:ronces_corrompues_necrotique,3%medievalships:buisson_mort_necrotique,6%medievalships:racines_rampantes_necrotique,8%air
```
**Spectral**
```
//overlay 30%medievalships:herbe_courte_spectral,20%medievalships:herbe_moyenne_spectral,10%medievalships:touffe_herbe_spectral,8%medievalships:fleurs_necromantiques_spectral,6%medievalships:fougere_corrompue_spectral,5%medievalships:plante_epineuse_spectral,4%medievalships:ronces_corrompues_spectral,3%medievalships:buisson_mort_spectral,6%medievalships:racines_rampantes_spectral,8%air
```

Le sol contaminé d'abord (les terres sont des blocs pleins) :
```
//replace grass_block,dirt 70%medievalships:terre_necrotique,15%coarse_dirt,15%podzol
//set 40%medievalships:herbe_courte_sang,30%medievalships:herbe_moyenne_sang,15%medievalships:touffe_herbe_sang,15%air
```

Dans **Axiom**, les mêmes identifiants se tapent dans le choix du bloc (ou dans un « block pattern » de la brosse Paint /
Scatter) ; les plantes se posent sur le dessus du terrain comme n'importe quelle herbe.

**L'herbe haute** est un bloc double (`half=lower` en bas, `half=upper` en haut), comme l'herbe haute vanilla. Un pattern qui
la contient pose la moitié basse (`medievalships:herbe_haute_spectral` = `[half=lower]`) ; **la moitié basse fait pousser
toute seule sa moitié haute** quand le bloc au-dessus est de l'air (dès qu'elle est posée par un `/setblock`, `/fill` ou un
outil qui appelle les rappels de pose du jeu). Un outil qui écrit les blocs sans aucun rappel ne pose que ce qu'on lui donne :
une moitié basse seule disparaît alors à la première mise à jour de son voisin du dessus (comme une herbe haute vanilla
incomplète). Dans ce cas, poser les deux couches : `medievalships:herbe_haute_impie[half=lower]` puis, une couche plus haut,
`medievalships:herbe_haute_impie[half=upper]`.

## Sols acceptés

Une plante se pose (et reste) sur tout bloc du tag **`medievalships:sol_vegetation_necromantique`** :

* `#minecraft:dirt` (terre, bloc d'herbe, podzol, terre stérile, mycélium, terre racinée, mousse, mousse pâle, boue,
  racines de palétuvier boueuses), `#minecraft:base_stone_overworld` (pierre, granite, diorite, andésite, tuf,
  ardoise des abîmes), `#minecraft:base_stone_nether` (netherrack, basalte, roche noire), `#minecraft:sand` (sable, sable
  rouge, sable suspect), `#minecraft:nylium` ;
* pierre taillée, moussue, fissurée, pierre (cobble) et pierre moussue, ardoise des abîmes taillée, gravier, sable et terre
  des âmes, boue, boue compactée, argile, terre labourée, chemin de terre, calcite, basalte lisse, pierre de l'End ;
* les **4 terres** du mod.

Ailleurs (verre, air, dalles, blocs de décoration…) la pose est refusée ; si le bloc dessous disparaît, la plante se
casse comme l'herbe vanilla. Le tag se complète par un datapack (fichier
`data/medievalships/tags/block/sol_vegetation_necromantique.json` avec `"replace": false`).

## Comportement

* **Aucune collision** : joueurs et mobs traversent les plantes (même les ronces : elles ne blessent pas et ne ralentissent
  pas). Le cadre de sélection est petit (les racines : une plaque d'un pixel au ras du sol).
* **Décalage aléatoire** : comme l'herbe vanilla, chaque plante est un peu décalée dans son bloc (sauf les racines, posées à
  plat sur la grille) ; chaque plante tire aussi au hasard (selon sa position) une de ses **3 formes** dessinées et une de
  **4 rotations** : un grand champ ne montre pas de motif répété.
* **Remplaçables** : les 4 herbes (courte, moyenne, haute, touffe) se remplacent en posant un bloc dessus, comme l'herbe
  vanilla ; fougère, plante épineuse, buisson, fleurs, racines et ronces ne se remplacent pas.
* **Ce qu'elles donnent** : les herbes se récupèrent avec des **cisailles** (ou Toucher de soie), comme l'herbe vanilla ;
  les 6 autres plantes et les 4 terres se donnent **toujours** elles-mêmes. En créatif : molette (choix du bloc).
* **Herbe haute** : poser l'objet pose les deux blocs ; casser l'une des moitiés casse l'autre.
* **Terres** : blocs pleins comme la terre, minées à la **pelle** ; fissures où luit l'énergie de la variante (lueur sur la
  face, pas de lumière émise : aucun calcul d'éclairage). Les endermen ne les prennent pas. Elles ne sont pas de la « terre »
  pour le jeu (pas dans `#minecraft:dirt`) : la houe ne les laboure pas, l'herbe vanilla ne s'y propage pas.
* **Pistons** : une plante poussée se casse (comme l'herbe). La lave ne les enflamme pas.

## Rendu

* Plantes : deux plans **croisés** à texture transparente 16 x 16 (l'herbe haute : deux moitiés d'un dessin 16 x 32), comme
  l'herbe vanilla, dessinées avec le terrain (aucun calcul par image) : des milliers de plantes coûtent comme des milliers
  d'herbes vanilla.
* Couches : sang, impie, nécrotique en **cutout** (chaque texel opaque ou vide, comme l'herbe vanilla) ; **spectral en
  translucide** (texels partiellement transparents, alpha 150 à 225 : le sol se voit à travers, effet fantôme). En
  translucide, le jeu trie les faces par distance : deux plantes spectrales vues l'une derrière l'autre peuvent, sous
  certains angles, se mélanger un peu moins bien que des vitres (limite connue des plans croisés translucides).
* **Extrémités lumineuses** : une texture séparée posée sur les **mêmes plans** que la plante (élément de modèle avec
  `"light_emission"`, comme l'œil de nuit vanilla), dont les texels ne recouvrent jamais ceux de la plante ; elle brille dans
  le noir sans émettre de lumière (aucune mise à jour d'éclairage, même pour des milliers de plantes). Intensités : sang 7,
  impie 10, nécrotique 15, spectral 14. **Animation lente** des lueurs (4 images interpolées, une pulsation douce, chaque
  texel avec sa phase).
* Textures et modèles générés par `tools/vegetation/generate_vegetation.py` (reproductible : relancer donne les mêmes
  fichiers). `python3 tools/vegetation/generate_vegetation.py --preview <dossier>` écrit aussi des planches agrandies.

## Configuration

Dans `config/medievalships.json`, section `server` :

```json
"vegetation": {
  "particles": true,
  "particleChance": 0.01
}
```

* `particles` : les particules rares des fleurs, des touffes et des plantes épineuses (les 7 autres modèles n'en émettent
  jamais) ; `false` les coupe toutes. Le réglage « Particules » du jeu s'applique aussi.
* `particleChance` : la chance (0 à 0.25) qu'un « tick d'affichage » d'une telle plante donne une particule. Le jeu ne fait
  ce tick que pour quelques blocs pris au hasard autour du joueur (dans un rayon de 32 blocs) ; avec 0.01, un champ entier
  autour du joueur donne une particule toutes les quelques secondes. Jamais d'émission permanente.

Comme la section `necro`, **chaque client lit son propre fichier** (les particules sont calculées par le client ; le
serveur n'a rien à faire pour ces plantes). En solo, c'est le même fichier.

## Performances

* Aucun tick serveur, aucun tick aléatoire, aucune entité de bloc : un champ de 10 000 plantes ne coûte rien au serveur.
* Côté client : des plans croisés dans le maillage du terrain (vanilla et Sodium), comme l'herbe. Les textures animées des
  lueurs sont de petites images 16 x 16 (Sodium peut n'animer que celles qui sont visibles).
* Les plantes **spectrales** sont dans la couche translucide : comme l'eau ou les vitres, le jeu retrie leurs faces quand la
  caméra bouge ; un très grand champ spectral coûte donc un peu plus au client que les trois autres variantes (cutout, sans
  tri). Pour un immense tapis, mêler des herbes spectrales à des terres spectrales nues ou à d'autres variantes allège.
* Particules : uniquement par le tick d'affichage vanilla (limité à la distance du joueur), avec une faible chance, et
  réglables / désactivables.

## Ce qui est vérifié, ce qui ne l'est pas

Vérifié par les tests JUnit (`VegetationTest`) : les 44 identifiants, les noms FR / EN, la configuration (valeurs par défaut,
bornes, lecture), les ressources (3 formes x 4 rotations par plante, les deux moitiés de l'herbe haute qui tirent la même
forme, textures cutout à alpha 0 / 255, spectrales partiellement transparentes, lueurs jamais sur un texel de la plante,
animations, loot tables, tags).

Vérifié en jeu (`-PgametestOnly=vegetation`, et dans le scénario complet, solo et serveur dédié) : modèles chargés,
onglets, pose à l'objet en survie sur terre, podzol, pierre, terre stérile et la terre de la variante, refus sur le verre et
au-dessus du vide, absence de collision (un joueur traverse un champ), herbe haute (deux blocs, une moitié cassée casse
l'autre, cisailles), obscurité complète avec ticks aléatoires accélérés (rien ne disparaît, rien ne se propage),
persistance après redémarrage, captures d'un champ de chaque variante de jour et de nuit et des quatre terres.

Non vérifié automatiquement : l'apparition effective des particules (seul leur réglage l'est), l'usage réel d'Axiom et de
WorldEdit (non installés dans les tests : ce sont des blocs ordinaires, ils devraient se comporter comme tout bloc vanilla),
le rendu avec des packs de shaders.
