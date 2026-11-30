# Liquides nécromantiques (1.36.0)

Trois **vrais liquides** de Minecraft (source et écoulement, comme l'eau et la lave), chacun avec son seau, ses
textures animées dessinées pour lui, son brouillard quand on y plonge la tête, ses particules, ses sons et ses effets.
Aucune génération naturelle : on les pose au seau ou par commande.

| | Sang | Corruption impie | Essence nécrotique |
|---|---|---|---|
| Liquide (source) | `medievalships:sang` | `medievalships:corruption_impie` | `medievalships:essence_necrotique` |
| Écoulement | `medievalships:sang_ecoulement` | `medievalships:corruption_impie_ecoulement` | `medievalships:essence_necrotique_ecoulement` |
| Bloc | `medievalships:sang` | `medievalships:corruption_impie` | `medievalships:essence_necrotique` |
| Seau | `medievalships:seau_sang` (« Seau de sang ») | `medievalships:seau_corruption_impie` (« Seau de corruption impie ») | `medievalships:seau_essence_necrotique` (« Seau d'essence nécrotique ») |
| Aspect | rouge foncé à bordeaux, épais, assez opaque, tourbillons organiques et caillots, reflets sombres, quelques bulles lentes | vert toxique trouble, particules sombres en suspension, reflets verdâtres lumineux, petites bulles qui gonflent et éclatent | violet profond, nuances magenta et noires, filaments d'énergie qui circulent et se croisent, légère pulsation |
| Animation | lente, visqueuse (3 ticks par image, images fondues) | 2 ticks par image | 2 ticks par image |
| Ambiance | bulles et caillots rouges en surface, coulures rouges sous les cascades, écoulement lourd et sourd, gros bouillon de temps en temps | bulles vertes qui remontent et éclatent, légère fumée toxique, coulures vertes, bouillonnement et bruits de bulles occasionnels | petites étincelles violettes et magenta au-dessus, larmes violettes sous les cascades, murmure mystique |
| Lumière du bloc | 0 | 0 | 5 (faible) |
| Écoulement (par défaut) | une étape toutes les 10 ticks | toutes les 8 ticks | toutes les 7 ticks |
| Effets par défaut | aucun (faim prête à activer) | poison I (4 s) et lenteur I (3 s) | faiblesse I (6 s) |

L'eau s'écoule toutes les 5 ticks : les trois liquides sont plus lents, le sang le plus lent.

## Les obtenir et les poser

Les trois seaux sont dans l'onglet créatif vanilla **Outils et utilitaires** (après le seau de lait) et dans l'onglet
**Décorations nécromantiques** (`medievalships:necro`) quand celui-ci existe.

```
/give @p medievalships:seau_sang
/give @p medievalships:seau_corruption_impie
/give @p medievalships:seau_essence_necrotique

/setblock ~ ~ ~ medievalships:sang                       # une source
/fill ~-5 ~-2 ~-5 ~5 ~ ~5 medievalships:corruption_impie # un bassin rempli de sources
```

* **Seau plein** : clic droit sur un bloc, la source est posée (comme un seau d'eau ; en survie il redevient un seau vide).
* **Seau vide** : clic droit sur une source, le seau se remplit du liquide (`seau_<id>`) et la source disparaît.
  Un distributeur avec un seau vide devrait les ramasser aussi (comportement vanilla du seau vide, non testé en jeu) ;
  un distributeur avec un seau plein éjecte le seau (il ne le vide pas).
* Dans le Nether, ils devraient se poser sans s'évaporer (le seau vanilla n'évapore que l'eau ; non testé en jeu).

## Comportement

* **Écoulement** : comme l'eau, jusqu'à 7 blocs à l'horizontale sur un sol plat, vers le bas sur n'importe quelle
  hauteur (cascades), en cherchant les trous à 4 blocs autour. Sources et écoulements sont enregistrés avec le monde et
  synchronisés en multijoueur comme l'eau (le bloc du liquide porte son niveau).
* **Pas de source infinie par défaut** : deux sources côte à côte ne fabriquent pas une troisième source (comme la lave
  dans le monde normal). C'est le choix le plus sûr sur un serveur (pas de duplication au seau, pas de nappe qui se
  remplit d'elle-même) et il ne gêne pas la construction : un bassin ou une rivière se remplit d'un coup avec `/fill`
  (que des sources), et une rivière qui « coule » se fait avec un lit en escalier, une source en haut de chaque marche.
  L'option `infiniteSources` rend le comportement de l'eau (deux sources posées sur un sol solide en créent une
  troisième entre elles) pour ceux qui remplissent de grandes étendues au seau.
* **Aucun mélange, aucune transformation** :
  * ils ne portent **aucun tag vanilla** (ni `minecraft:water`, ni `minecraft:lava`) mais leur propre tag de fluides
    `medievalships:liquides_necrotiques` ;
  * **avec la lave** : rien ne se passe. Aucun bloc n'est créé (ni pierre, ni roche, ni obsidienne, ni basalte) : la
    lave ne réagit qu'au tag de l'eau, et ces liquides ne remplacent jamais un autre liquide et ne se laissent remplacer
    par aucun. Côte à côte, chacun s'arrête au bord de l'autre ; la lave qui tombe dessus reste au-dessus (elle peut
    s'étaler sur sa surface, comme sur un sol), le liquide qui tombe sur la lave s'arrête à sa surface (et peut s'étaler
    dessus de même). La lave garde ses effets habituels (elle peut toujours enflammer ce qui est inflammable autour
    d'elle) ;
  * **avec l'eau** : rien non plus. L'eau s'arrête à leur bord ; une cascade de sang qui tombe dans un lac s'arrête à la
    surface de l'eau, l'eau reste de l'eau ;
  * ils ne s'infiltrent pas dans les dalles et escaliers (seule l'eau les « imbibe ») ;
  * aucune contamination : aucun bloc voisin n'est jamais changé (ni herbe, ni pierre, ni bois). Le béton en poudre et
    les terres labourées les ignorent (ils ne réagissent qu'à l'eau) ;
  * comme l'eau, l'écoulement emporte les petits blocs qui ne lui barrent pas le passage (torches, fleurs, herbes
    hautes, feu) : ils tombent en objets (le feu s'éteint).
* **Entités dans le liquide** : on ne s'y déplace pas comme dans l'air.
  * on y marche au fond à environ la moitié de sa vitesse, comme dans l'eau (sang 2,2 blocs/s, corruption 2,4,
    essence 2,6 ; 4,4 sur la terre ferme), on y avance à environ 1 bloc/s quand on flotte (deux fois moins que dans
    l'eau) ;
  * on s'y enfonce lentement (sang 0,2 bloc/s, corruption et essence 0,4) et on remonte en maintenant la touche de saut
    (environ 1,4 bloc/s) ; contre une berge, on remonte dessus comme dans l'eau ;
  * le courant d'une rivière pousse doucement (moins que l'eau) ;
  * une chute dans le liquide est amortie (pas de dégâts de chute au fond d'un bassin profond) ;
  * les objets jetés remontent à la surface et y flottent à moitié enfoncés ;
  * on ne s'y noie pas (pas de jauge d'air), on n'y nage pas en position allongée, les bateaux et les navires du mod
    n'y flottent pas (ils ne flottent que sur l'eau) ; les joueurs en vol créatif, les spectateurs, les cavaliers et les
    planeurs (élytres) ne sont pas freinés.
  * **Pourquoi cette solution** : c'est la plus sûre. Prêter aux liquides le tag de l'eau leur aurait donné toute la
    physique de l'eau, mais aussi l'obsidienne avec la lave, la noyade, les endermen blessés, les bateaux, le béton
    durci, etc. Remplacer le code de déplacement du jeu (des mixins dans les déplacements des entités) aurait pu entrer
    en conflit avec d'autres mods. Ici, rien n'est remplacé : le jeu déplace l'entité comme d'habitude, puis le liquide
    freine sa vitesse, depuis le point d'entrée prévu par le jeu pour le contact d'un fluide avec une entité
    (`Fluid.onEntityCollision`), sur le côté qui déplace l'entité (le client du joueur, le serveur pour les créatures et
    les objets). La vitesse n'est jamais remise à zéro (contrairement aux toiles d'araignée) : le recul et l'élan
    continuent de fonctionner. La touche de saut est lue par réflexion (sans mixin) ; si elle ne pouvait pas l'être dans
    une version future, seule la remontée à la nage serait perdue (message dans le journal).
* **Effets** (serveur, au contact uniquement) : pour les joueurs (jamais en créatif ni en spectateur) et, si
  `affectMobs`, les créatures. Les effets de la liste sont redonnés au plus toutes les `effectIntervalTicks` ticks
  (et durent `durationSeconds` après la sortie du liquide), les dégâts au plus toutes les `damageIntervalTicks` ticks,
  avec leur propre type de dégâts et message de mort (« X s'est noyé dans le sang », « X a été dissous par la corruption
  impie », « X a été vidé de sa vie par l'essence nécrotique »). Une entité en feu est éteinte (`extinguishFire`).
* **Sous la surface** (client) : brouillard de la couleur du liquide qui se referme en quelques blocs (sang 2,5,
  corruption 4, essence 5 ; un spectateur voit plus loin) et voile coloré sur l'écran (pas pour un spectateur ni HUD
  masqué, comme le voile de l'eau). La cécité et l'obscurité gardent la priorité.

## Rendu

Les textures (`textures/block/<id>_still.png` 16 x 16 et `<id>_flow.png` 32 x 32, 32 images chacune, avec leur
`.mcmeta`) sont dessinées en pixel art par `tools/fluids/generate_fluid_textures.py`, à partir de la palette propre à
chaque liquide : aucune n'est une teinte de l'eau. Elles bouclent sans à-coup et se raccordent dans les deux sens.
Les icônes des seaux (`textures/item/seau_<id>.png`) sont dessinées par le même script.

![Textures des trois liquides : quatre images de la texture immobile, une mosaïque 3 x 3, deux images de l'écoulement, l'icône du seau](preview_liquides_textures.png)

```
python3 tools/fluids/generate_fluid_textures.py                     # régénère et vérifie
python3 tools/fluids/generate_fluid_textures.py --check             # vérifie seulement (tailles, images, boucle, raccords, couleurs)
python3 tools/fluids/generate_fluid_textures.py --preview=/tmp/apercu   # + planche d'aperçu
```

Le dessin passe par le gestionnaire de rendu des fluides de Fabric API (`FluidRenderHandlerRegistry`,
`SimpleFluidRenderHandler`, sans teinte), le chemin que suivent le constructeur de chunks vanilla **et Sodium** ; les
liquides sont dans la couche translucide (les textures portent leur propre opacité : le sang est le plus opaque). Le
brouillard est un `FogModifier` ajouté à la liste du jeu juste avant celui de l'eau (trouvé par réflexion : si une
version future changeait cette liste, seul ce brouillard manquerait, sans planter). Les mixins de l'eau des salles
sèches (`FluidRendererMixin`, `WaterFluidMixin`, `FogRendererMixin`, `WaterFogModifierMixin`, `DryWater*`) ne
concernent que le tag de l'eau : ils ne voient pas ces liquides et ne changent pas.

## Performances (grandes rivières)

* aucun tick serveur ajouté : seul l'écoulement vanilla tourne (et seulement là où le liquide bouge encore) ;
* aucun tick aléatoire ;
* particules et sons : depuis le tick d'affichage du fluide, que le client n'appelle que pour des blocs pris au hasard
  autour du joueur (comme les bulles de la lave), avec de faibles probabilités ; une grande étendue ne coûte que
  quelques particules par seconde ;
* effets sur les entités : seulement au contact (le crochet de contact du fluide, appelé par le jeu pour les entités qui
  touchent un bloc de liquide), une fois par tick et par entité, effets et dégâts avec un délai.

## Configuration (`config/medievalships.json`, section `liquids`)

Une section par liquide (`sang`, `corruption_impie`, `essence_necrotique`). Une clé absente garde sa valeur par défaut ;
le fichier est réécrit au lancement avec toutes les clés. `/ship reload` recharge tout (les joueurs connectés reçoivent
les nouveaux interrupteurs de sons et de particules).

```json
"liquids": {
  "corruption_impie": {
    "damage": false, "damageAmount": 1.0, "damageIntervalTicks": 20,
    "effects": true, "effectIntervalTicks": 20,
    "effectList": [
      {"effect": "minecraft:poison", "level": 1, "durationSeconds": 4.0, "enabled": true},
      {"effect": "minecraft:slowness", "level": 1, "durationSeconds": 3.0, "enabled": true}
    ],
    "affectMobs": true, "sounds": true, "particles": true, "extinguishFire": true,
    "infiniteSources": false, "flowTicks": 8
  }
}
```

| Clé | Défaut | Rôle |
|---|---|---|
| `damage` | false | le liquide blesse (son propre type de dégâts et message de mort) |
| `damageAmount` | 1.0 | dégâts d'un coup, en demi-cœurs (0 à 100) |
| `damageIntervalTicks` | 20 | délai entre deux coups sur la même entité (1 à 1200 ; 20 = 1 s) |
| `effects` | true (sang : false) | interrupteur général des effets de `effectList` |
| `effectList` | voir le tableau du haut | effets donnés au contact : `effect` (id, `minecraft:` par défaut), `level` (1 = niveau I, jusqu'à 10), `durationSeconds` (durée après la sortie, 0,05 à 3600), `enabled` (interrupteur de l'effet). Un id invalide est ignoré ; un effet inconnu du jeu est signalé une fois dans le journal |
| `effectIntervalTicks` | 20 | délai entre deux rafraîchissements des effets sur la même entité (1 à 1200) |
| `affectMobs` | true | les créatures aussi (les joueurs toujours, sauf créatif et spectateur) |
| `sounds` | true | sons d'ambiance (écoulement, bulles, murmure) |
| `particles` | true | particules (bulles, fumée, coulures, étincelles) |
| `extinguishFire` | true | éteint les entités en feu, comme l'eau |
| `infiniteSources` | false | deux sources en créent une troisième, comme l'eau |
| `flowTicks` | 10 / 8 / 7 | ticks entre deux étapes de l'écoulement (2 à 60 ; eau : 5) |

Les dégâts, effets, `flowTicks` et `infiniteSources` sont appliqués par le serveur. Les sons et les particules sont
affichés par chaque client : un liquide les montre quand le fichier du client **et** celui du serveur les autorisent (un
serveur dédié envoie ses deux interrupteurs aux joueurs à la connexion et après `/ship reload`).

Exemples :

* la corruption qui brûle vraiment : `"damage": true, "damageAmount": 2.0, "damageIntervalTicks": 20` ;
* le sang qui affame : `"sang": {"effects": true}` (la faim est déjà dans sa liste) ;
* l'essence qui flétrit au lieu d'affaiblir : `"effectList": [{"effect": "minecraft:wither", "level": 1, "durationSeconds": 3}]` ;
* aucun effet nulle part : `"effects": false` dans les trois sections ;
* moins de particules sur un serveur chargé : `"particles": false`.

## Limites connues

* Pas de noyade, pas de nage allongée, pas de bateau : ce ne sont pas de l'eau (voir plus haut).
* La lumière de l'essence est constante (5) : sa « pulsation » est dans l'animation de la texture, la lumière des blocs
  ne change pas (pas de tick ajouté).
* Pas de chaudron, pas de bouteille : seuls les seaux contiennent ces liquides. Un distributeur ne vide pas leurs seaux.
* Le brouillard est ajouté par réflexion dans la liste des brouillards du jeu ; avec un mod qui remplace entièrement le
  brouillard (certains packs de shaders), il peut ne pas apparaître : le voile reste.
* Les fluides de ce mod ne sont rangés dans aucun tag commun (`c:`) : un mod de tuyaux ou de réservoirs peut ne pas les
  reconnaître.

## Tests

* **JUnit** (`NecroFluidsTest`, lancé par la CI à chaque push) : identifiants, valeurs par défaut, lecture du fichier
  (clés manquantes, inconnues, types faux, valeurs bornées), réécriture, exemple `config/medievalships.json` à jour,
  interrupteurs envoyés aux clients, règles de contact (qui est touché, délais), physique (enfoncement lent, remontée,
  marche freinée, sortie sur une berge, objets qui flottent, courant), ressources (textures animées de 32 images,
  icônes, modèles, états de bloc, sons, traductions, tag propre et pas celui de l'eau, types de dégâts).
* **En jeu** (`FluidGameTest`, branché dans `ShipClientGameTest`, en solo et sur serveur dédié ; seul :
  `./gradlew runProductionClientGameTest -PgametestOnly=liquides`) : rendu par le gestionnaire de Fabric avec les
  textures du liquide (pas la texture manquante), brouillard installé ; chaque liquide posé au seau par un joueur en survie (seau vidé), étalé sur le
  fond d'un bassin, cascade le long d'un pilier, ramassé au seau vide (seau rempli, source disparue, écoulement qui se
  retire jusqu'à rien) ; contacts avec la lave (tranchée, chute dans les deux sens) et l'eau (chute) sans aucun bloc de
  pierre, roche, obsidienne ou basalte créé, lave et eau intactes ; pas de source infinie par défaut, une troisième avec
  `infiniteSources` ; effets par défaut, désactivés par la config, dégâts du sang activés, joueur en feu éteint ;
  enfoncement lent et remontée à la touche de saut ; caméra sous la surface reconnue ; source et écoulement conservés
  après un redémarrage (solo) ; captures du bassin et de la cascade de chaque liquide de jour, et sous la surface, avec
  leurs couleurs comptées. Voir [TESTS.md](TESTS.md) pour l'état de ces tests.
