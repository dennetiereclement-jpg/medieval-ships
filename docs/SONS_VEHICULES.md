# Sons des véhicules (1.42.0)

Tous les navires, dirigeables et caravanes pilotables ont un paysage sonore qui suit leur allure : clapotis à
l'arrêt, sillage et vent quand ils filent, cordages et gouvernail dans les virages, machines qui montent en régime,
chocs adaptés à la taille et au matériau. Le moteur sonore commun (`client/vehicle/VehicleSounds`, côté client
seulement) lit un **profil** par famille de véhicules et joue des **événements** de `sounds.json`.

Les caravanes suivent leurs paliers de vitesse (pas, trot, galop) : roues au caractère différent à chaque allure,
gravier dès le trot, cheval qui souffle plus fort au galop, lanternes qui tintent et dont la chaîne cliquette quand on
accélère, freine ou tourne. Le code des caravanes joue lui-même les **pas des sabots** (à chaque pose animée) et les
**réactions du cocher** au changement de palier (claquement de langue, bisou, rênes, sifflement, « hooo »).

## Origine et licence

* **Synthèse maison, à 100 %** : chaque fichier `.ogg` sous `assets/medievalships/sounds/vehicle/` est calculé par nos
  scripts Python (`tools/audio/`, numpy seul) puis encodé par ffmpeg/libvorbis. Aucun enregistrement, aucune banque de
  sons, aucun fichier audio téléchargé.
* Quelques événements **vanilla** sont **référencés** (pas copiés) dans `sounds.json` quand le jeu a déjà le bon son :
  souffle, hennissement et galop du cheval (`entity.horse.breathe`, `entity.horse.ambient`, `entity.horse.gallop`), une
  rame dans l'eau (`entity.boat.paddle_water`, mélangée à nos coups de rame), le piston (`block.piston.extend` /
  `contract`, mélangés à nos cliquetis). Les roues utilisent le **bruit de pas du bloc** sous l'ancre (jeton
  `@surface_step_heavy`, résolu par le moteur). Le jeton `@surface_step` reste disponible pour les sabots, mais depuis
  les paliers de vitesse c'est le **code des caravanes** qui joue les pas à chaque pose de sabot animée : aucun profil
  n'a plus de couche de sabots (sinon les pas seraient doublés ; le validateur le refuse).
* Licence : celle du mod (licence MIT du dépôt, fichier `LICENSE`). Les scripts, les sons et les profils en font partie.

## Régénérer, vérifier

```
python3 tools/audio/vehicle_sounds.py            # les 322 fichiers OGG + les entrées "vehicle.*" de sounds.json + sous-titres
python3 tools/audio/vehicle_profiles.py          # les 16 profils de assets/medievalships/vehicles/sounds/
python3 tools/audio/check_profiles.py            # validateur (code de sortie 1 en cas d'erreur)
python3 tools/audio/analyze.py <dossier>         # planches de spectrogrammes, niveaux, raccords des boucles
```

* Reproductible : graines fixes (dérivées du nom de l'événement et du numéro de variante), ffmpeg en mode
  `bitexact` ; deux générations successives donnent des fichiers identiques octet pour octet (mêmes versions de numpy
  et de ffmpeg). `--only water,wood` ne recalcule qu'une partie ; `--wav <dossier>` garde les WAV intermédiaires.
* `vehicle_sounds.py` **fusionne** : il remplace seulement les clés `vehicle.*` de `sounds.json` (les autres entrées,
  comme les liquides, restent telles quelles) et **ajoute** les clés `subtitles.medievalships.vehicle.*` aux fichiers de
  langue sans toucher aux autres (et retire celles d'un événement qui n'existe plus : `caravan.wheels_loop`, remplacé
  en 1.42.0 par les trois boucles d'allure).
* Test JUnit `VehicleSoundAssetsTest` : chaque fichier OGG nommé par `sounds.json` existe et est un Vorbis **mono** ;
  chaque événement de véhicule a ses sous-titres FR/EN et 3 à 6 variantes ; budget ≤ 8 Mo ; les 16 profils sont du
  JSON valide avec les champs requis (couches, inclusions résolues sans cycle, sons connus, impact) ; les événements du
  cocher (4 à 6 variantes), des lanternes, du gravier et des trois allures existent ; les caravanes n'ont aucune couche
  de sabots, leurs boucles de roues couvrent toutes les vitesses par bandes, et les lanternes sont à l'ancre `lanterns`.

## Format des fichiers

* Ogg Vorbis **mono** (sons spatialisés), `-q:a 3`, 22 050 Hz (la plupart) ou 44 100 Hz (métal, verre, cristaux,
  sifflets, vapeur, bruits de bouche et de cuir du cocher : ils ont besoin des aigus). 322 fichiers, **4,6 Mo** au
  total (budget 8 Mo).
* Niveaux homogènes entre familles : un son ponctuel est normalisé sur ses 100 ms les plus fortes (−15 dBFS RMS), une
  boucle sur son RMS global (−21 dBFS), avec un écart par événement pour ce qui doit rester discret (murmures −6 dB,
  ambiance fantôme et flamme de lanterne −5 à −6 dB, tissus et chaîne de lanterne −4 dB, harnais, essieux, sifflement
  et claquement de langue −3 à −5 dB…) ou plus marqué (chocs +1 à +2 dB). Un limiteur à
  anticipation garde chaque crête sous −1 dBFS, puis la crête **après décodage** de l'OGG est mesurée et ramenée sous
  0,94 si l'encodeur a fait déborder un transitoire : aucun écrêtage (crête maximale décodée −0,6 dBFS).
* **Boucles sans clic** : elles sont construites périodiques (bruits générés dans le domaine fréquentiel, filtres et
  réverbérations circulaires, modulations à nombre entier de cycles, événements placés avec repli au début), leur
  longueur est un multiple de 1024 échantillons, et l'analyse vérifie sur l'OGG **décodé** que le saut au raccord n'est
  pas plus grand que les pas ordinaires du signal (pire cas 0,38 fois le 99,9ᵉ centile).
* `attenuation_distance` (par défaut 16 blocs) est porté à 24–64 pour les sons de grands navires (craquements profonds,
  machines, vagues, chocs violents, sifflet, souffle et plainte de la créature).

## Méthodes de synthèse

| Famille | Méthode |
|---|---|
| `water` | bulles de Minnaert / van den Doel (sinus amorti dont la hauteur monte) en nuages ; clapets de vague (bruit filtré + résonance creuse de la coque) ; lavage le long de la coque (bruit rose dont la coupure descend de ~2,5 kHz à ~350 Hz) ; sillage (bruit rose, résonances mobiles par STFT, gargouillis, brassage grave) |
| `wood` | frottement collé-glissé (train d'impulsions dont la cadence glisse, avec gigue) passé dans un corps modal de bois (modes amortis tirés au hasard) ; plus la cadence est basse et les modes graves et longs, plus le craquement est profond ; réverbération de cale pour les grandes coques |
| `rope`, `oar` | même frottement, cadences hautes et modes aigus (fibres de chanvre, tolets), crépitement de fibres ; coups de rame = claque + « ploc » + balayage filtré + gouttes |
| `sail` | claquements (bouffée de bruit large bande + bosse grave), battement irrégulier (modulation d'amplitude dont la cadence et l'amplitude de chaque cycle varient) |
| `chain`, `metal`, `impact` | modes métalliques inharmoniques (rapports de barre libre / plaque), maillons en grappes, coups de bois modaux, débris, éclaboussure et craquement de traîne pour le choc violent |
| `steam` | ronronnement (harmoniques d'une fondamentale de 38–55 Hz + halètement), pistons (cycle en deux temps : coup sourd + jet de vapeur), engrenages (dents régulières, motif par tour, sifflement de roue), roue à aubes (pales qui frappent l'eau à cadence fixe), sifflet (accord de trois tuyaux, attaque qui monte de 3 %), changement de régime (frottement métallique + choc) |
| `ghost` | vieux bois et grincements à glissés lents dans une longue réverbération sombre ; souffles et murmures = bruit filtré par des **formants** de voyelles et de consonnes chuchotées (aucune voix réelle, aucun mot), éloignés (passe-bas, réverbération) ; ambiance = résonances lentes et bourdon battu, très bas |
| `air` | vent dans le gréement (bruit rose, rafales, cordes qui « chantent » quand la rafale forcit), brûleur (rugissement turbulent + allumage), hélices (passage des pales 14–22 Hz : battement grave + harmoniques), rafales |
| `caravan` | **trois boucles d'allure** : au pas, grondement brun discret, cailloux isolés et longs grincements de bois à chaque tour de roue ; au trot, grondement plus dense, gravillons, coups réguliers des tours de roue et des foulées dans les brancards, grincements courts ; au galop, grondement dense qui enfle à chaque foulée, pluie de gravier, caisse qui claque, à-coups de temps en temps (tours de roue et foulées en nombre entier par boucle, événements rares dosés sur le RMS du fond et non sur leur nombre) ; gravier (nuage de grains : bande pierreuse claire et bande de terre sourde, quelques gros cailloux, écrasement grave) ; cuir (frottement très amorti), harnais et lanterne sur son crochet (petits modes métalliques et verre), bagages (caisses modales + contenu qui cliquette), toile (bruissement modulé + froissements) |
| `driver` | **bruits de bouche et de cuir, aucune voix de synthèse** : claquement de langue (relâchement bref qui résonne dans la bouche : deux ou trois résonances de 1,3 à 3 kHz très amorties, relâchement mouillé bruité, petits clics de salive, « toc » sourd de la langue ; même bouche pour les deux ou trois clics) ; bisou (lèvres pincées qui aspirent : couinement soufflé dont la hauteur monte, puis claquement des lèvres) ; rênes (sifflement des lanières, deux claques de cuir à quelques ms d'écart sur un dos sourd et amorti, rebonds, anneaux du mors) ; sifflement (son presque pur avec attaque glissée, glissé ou courte coupure vers la 2ᵉ note, vibrato et dérive légers, souffle autour du son) ; « hooo » (souffle par les formants de o → ou, voix grave très douce et instable : harmoniques à −12 dB/octave, gigue et scintillement, souffle pulsé par la voix, hauteur qui descend de 120 à 85 Hz, le souffle dure plus que la voix ; une variante n'est qu'une expiration grave chuchotée) ; un soupçon d'espace en plein air |
| `lantern` | tintement (anse de fer contre le crochet : modes métalliques ; boîtier de fer-blanc sourd et bref ; vitres qui cliquettent dans le cadre quelques ms après : modes de verre) ; chaînette (maillons fins de 2,4 à 5,2 kHz, en une ou deux grappes : l'aller et le retour du balancement) ; flamme (boucle très basse : léger souffle grave dont le scintillement irrégulier de 4 à 14 Hz est périodique sur la boucle, un peu de sifflement, petites bouffées, rares crépitements de mèche) |
| `magic` | bourdonnement (quinte et octaves à battements lents, scintillement aigu), tintements de cristal (modes de verre sur une gamme pentatonique), énergie (crépitement + balayage filtré + scintillement modulé), pulsation (sinus grave qui retombe + résonance) |
| `creature` | souffle grave (formants bas qui descendent, infra-grave, battement des lèvres en fin), plainte lointaine (son harmonique qui glisse d'environ 70 à 115 Hz puis retombe vers 85 Hz, formants, réverbération) |
| `stone`, `bone` | pierre : frottement rugueux très amorti + grains ; chocs secs ; os : clics creux (tube) et secs en grappes |

## Événements

`medievalships:vehicle.<famille>.<nom>`, sous-titre `subtitles.medievalships.vehicle.<famille>.<nom>` (FR/EN). Les
fichiers sont `sounds/vehicle/<famille>/<nom>_<n>.ogg`.

| Événement | Sous-titre (FR) | Fichiers |
|---|---|---|
| `vehicle.air.burner` | Le brûleur rugit | 4 × 1,9 à 2,9 s, 22050 Hz, 60 Ko |
| `vehicle.air.propeller_loop` | Les hélices vrombissent | 3 × 4,0 s, 22050 Hz, 68 Ko |
| `vehicle.air.rigging_wind_loop` | Le vent siffle dans le gréement | 3 × 10,0 s, 22050 Hz, 150 Ko |
| `vehicle.air.wind_gust` | Une rafale de vent | 4 × 2,2 à 3,2 s, 22050 Hz, 63 Ko |
| `vehicle.bone.rattle` | Des ossements cliquettent | 4 × 0,4 à 0,5 s, 44100 Hz, 28 Ko |
| `vehicle.caravan.body_rattle` | La caisse bringuebale | 4 × 0,4 à 0,5 s, 22050 Hz, 23 Ko |
| `vehicle.caravan.fabric` | La toile bruisse | 5 × 0,5 à 1,0 s, 22050 Hz, 38 Ko |
| `vehicle.caravan.gravel` | Le gravier crisse sous les roues | 6 × 0,4 à 0,7 s, 22050 Hz, 46 Ko |
| `vehicle.caravan.harness_jingle` | Le harnais tinte | 4 × 0,4 à 0,5 s, 44100 Hz, 24 Ko |
| `vehicle.caravan.horse_breath` | Le cheval souffle | vanilla seulement ; vanilla : `entity.horse.breathe` |
| `vehicle.caravan.horse_gallop` | Le cheval galope | vanilla seulement ; vanilla : `entity.horse.gallop` |
| `vehicle.caravan.horse_neigh` | Le cheval hennit | vanilla seulement ; vanilla : `entity.horse.ambient` |
| `vehicle.caravan.horse_snort` | Le cheval s'ébroue | vanilla seulement ; vanilla : `entity.horse.breathe` |
| `vehicle.caravan.rain_canvas_loop` | La pluie tambourine sur la bâche | 3 boucles × 6,7 à 7,0 s, 22050 Hz (1.44.0) |
| `vehicle.caravan.whistle_call` | Un joueur siffle sa caravane | 5 × 0,7 à 1,1 s, 44100 Hz (1.44.0) |
| `vehicle.caravan.lantern` | Une lanterne grince sur son crochet | 5 × 0,4 à 0,7 s, 44100 Hz, 30 Ko |
| `vehicle.caravan.luggage` | Les bagages s'entrechoquent | 5 × 0,4 à 0,6 s, 22050 Hz, 33 Ko |
| `vehicle.caravan.strap` | Les sangles de cuir crissent | 6 × 0,3 à 1,0 s, 22050 Hz, 40 Ko |
| `vehicle.caravan.wheels_fast_loop` | Les roues grondent au galop | 3 × 8,0 s, 22050 Hz, 203 Ko |
| `vehicle.caravan.wheels_medium_loop` | Les roues roulent au trot | 3 × 8,0 s, 22050 Hz, 191 Ko |
| `vehicle.caravan.wheels_slow_loop` | Les roues roulent au pas | 3 × 8,0 s, 22050 Hz, 145 Ko |
| `vehicle.chain.clank` | Une lourde chaîne cogne | 4 × 0,6 à 1,2 s, 44100 Hz, 36 Ko |
| `vehicle.chain.rattle` | Des chaînes cliquettent | 5 × 0,6 à 0,9 s, 44100 Hz, 52 Ko |
| `vehicle.creature.breath` | Souffle grave de la créature | 4 × 3,7 à 4,6 s, 22050 Hz, 69 Ko |
| `vehicle.creature.groan` | Plainte lointaine de la créature | 4 × 5,0 à 5,9 s, 22050 Hz, 85 Ko |
| `vehicle.driver.click` | Le cocher claque de la langue | 5 × 0,4 à 0,6 s, 44100 Hz, 36 Ko |
| `vehicle.driver.kiss` | Le cocher encourage le cheval d'un bisou | 5 × 0,3 à 0,7 s, 44100 Hz, 38 Ko |
| `vehicle.driver.rein_snap` | Les rênes claquent | 5 × 0,4 à 0,9 s, 44100 Hz, 43 Ko |
| `vehicle.driver.whistle` | Le cocher siffle | 5 × 0,4 à 0,6 s, 44100 Hz, 39 Ko |
| `vehicle.driver.whoa` | Le cocher calme le cheval | 5 × 0,9 à 1,3 s, 22050 Hz, 36 Ko |
| `vehicle.driver.tune_1` … `tune_6` | Le cocher sifflote un air | 6 airs × 3 façons, 5,7 à 9,3 s, 44100 Hz, ~1,2 Mo en tout (1.44.0) |
| `vehicle.ghost.ambience_loop` | Ambiance spectrale | 3 × 12,0 s, 22050 Hz, 172 Ko |
| `vehicle.ghost.breath` | Souffle spectral | 5 × 3,4 à 4,4 s, 22050 Hz, 92 Ko |
| `vehicle.ghost.eerie_creak` | Grincement inquiétant | 4 × 4,0 à 4,6 s, 22050 Hz, 77 Ko |
| `vehicle.ghost.old_wood` | Le vieux bois craque | 5 × 2,6 à 3,0 s, 22050 Hz, 64 Ko |
| `vehicle.ghost.whisper` | Murmures lointains | 5 × 3,9 à 4,7 s, 22050 Hz, 99 Ko |
| `vehicle.impact.metal` | Choc métallique | 4 × 0,5 à 0,9 s, 44100 Hz, 29 Ko |
| `vehicle.impact.wood_large` | Choc violent contre la coque | 4 × 1,2 à 1,4 s, 22050 Hz, 40 Ko |
| `vehicle.impact.wood_light` | Choc de bois | 4 × 0,2 à 0,4 s, 22050 Hz, 19 Ko |
| `vehicle.impact.wood_medium` | Choc contre la coque | 4 × 0,9 à 1,0 s, 22050 Hz, 33 Ko |
| `vehicle.lantern.chain` | La chaîne de la lanterne cliquette | 5 × 0,2 à 0,5 s, 44100 Hz, 26 Ko |
| `vehicle.lantern.clink` | Les vitres de la lanterne tintent | 6 × 0,2 à 0,3 s, 44100 Hz, 30 Ko |
| `vehicle.lantern.flame` | La flamme de la lanterne frémit | 3 × 6,0 s, 22050 Hz, 94 Ko |
| `vehicle.magic.chime` | Tintement cristallin | 6 × 1,2 à 1,7 s, 44100 Hz, 71 Ko |
| `vehicle.magic.energy` | Crépitement d'énergie | 5 × 0,7 à 1,2 s, 44100 Hz, 70 Ko |
| `vehicle.magic.hum_loop` | Bourdonnement arcanique | 3 × 8,0 s, 22050 Hz, 125 Ko |
| `vehicle.magic.pulse` | Pulsation magique | 4 × 2,3 à 2,4 s, 22050 Hz, 51 Ko |
| `vehicle.metal.creak` | Le métal travaille | 4 × 0,2 à 0,7 s, 22050 Hz, 19 Ko |
| `vehicle.metal.pressure_groan` | La coque gémit sous la pression | 4 × 3,3 à 3,7 s, 22050 Hz, 63 Ko |
| `vehicle.oar.creak` | Le tolet grince | 4 × 0,5 à 0,6 s, 22050 Hz, 24 Ko |
| `vehicle.oar.stroke` | Coup de rame | 6 × 0,9 à 1,1 s, 22050 Hz, 50 Ko ; vanilla : `entity.boat.paddle_water` |
| `vehicle.rope.pulley` | Une poulie couine | 5 × 0,3 à 0,5 s, 22050 Hz, 27 Ko |
| `vehicle.rope.tension` | Les cordages se tendent | 6 × 0,8 à 1,2 s, 22050 Hz, 52 Ko |
| `vehicle.sail.flap_light` | La voile bat | 6 × 0,5 s, 22050 Hz, 36 Ko |
| `vehicle.sail.flap_strong` | La voile claque | 6 × 1,0 à 1,5 s, 22050 Hz, 62 Ko |
| `vehicle.sail.flutter_loop` | Les voiles battent | 3 × 6,0 s, 22050 Hz, 96 Ko |
| `vehicle.steam.clank` | Cliquetis métallique | 5 × 0,1 à 0,4 s, 44100 Hz, 24 Ko ; vanilla : `block.piston.extend`, `block.piston.contract` |
| `vehicle.steam.engine_loop` | Une machine ronronne | 3 × 6,0 s, 22050 Hz, 114 Ko |
| `vehicle.steam.exhaust` | Échappement de vapeur | 5 × 0,3 à 0,7 s, 22050 Hz, 28 Ko |
| `vehicle.steam.gears_loop` | Des engrenages tournent | 3 × 4,0 s, 22050 Hz, 84 Ko |
| `vehicle.steam.hiss` | La vapeur siffle | 4 × 1,2 à 1,6 s, 44100 Hz, 60 Ko |
| `vehicle.steam.paddle_wheel_loop` | La roue à aubes brasse l'eau | 3 × 6,0 s, 22050 Hz, 105 Ko |
| `vehicle.steam.piston_loop` | Des pistons cognent | 3 × 4,8 s, 22050 Hz, 79 Ko |
| `vehicle.steam.shift` | La machine change de régime | 4 × 1,0 s, 44100 Hz, 48 Ko |
| `vehicle.steam.whistle` | Sifflet de chaudière | 3 × 2,7 à 3,4 s, 44100 Hz, 83 Ko |
| `vehicle.stone.grind` | La pierre racle | 4 × 0,9 à 1,3 s, 22050 Hz, 49 Ko |
| `vehicle.stone.knock` | Des pierres s'entrechoquent | 4 × 0,5 à 0,6 s, 22050 Hz, 29 Ko |
| `vehicle.water.bubbles` | Bulles | 4 × 0,5 à 1,1 s, 22050 Hz, 23 Ko |
| `vehicle.water.hull_wave` | Vague contre la coque | 6 × 1,8 à 2,3 s, 22050 Hz, 79 Ko |
| `vehicle.water.lap_loop` | Clapotis contre la coque | 3 × 11,0 s, 22050 Hz, 174 Ko |
| `vehicle.water.splash` | Éclaboussures | 6 × 0,9 à 1,1 s, 22050 Hz, 54 Ko |
| `vehicle.water.wake_loop` | Sillage | 3 × 6,0 s, 22050 Hz, 95 Ko |
| `vehicle.wood.axle_squeak` | Un essieu couine | 4 × 0,4 à 0,6 s, 22050 Hz, 23 Ko |
| `vehicle.wood.creak_deep` | Craquement profond | 6 × 1,7 à 2,5 s, 22050 Hz, 85 Ko |
| `vehicle.wood.creak_large` | Le bois travaille | 6 × 1,0 à 1,6 s, 22050 Hz, 62 Ko |
| `vehicle.wood.creak_small` | Le bois grince | 6 × 0,4 à 0,7 s, 22050 Hz, 35 Ko |
| `vehicle.wood.hull_groan` | La coque gémit | 4 × 3,1 à 3,3 s, 22050 Hz, 77 Ko |
| `vehicle.wood.mast_creak` | Le mât craque | 4 × 1,2 à 1,8 s, 22050 Hz, 40 Ko |
| `vehicle.wood.rudder` | Le gouvernail grince | 4 × 0,8 à 1,3 s, 22050 Hz, 34 Ko |
| `vehicle.wood.strain_loop` | La structure vibre | 3 × 10,0 s, 22050 Hz, 138 Ko |
| `vehicle.wood.wheel_creak` | Une roue grince | 4 × 0,7 à 0,9 s, 22050 Hz, 29 Ko |

### Réactions du cocher (jouées par le code des caravanes, pas par un profil)

Le code des caravanes les joue au changement de palier, à l'ancre `horse` (ou sur le cocher), pour tous les joueurs
proches. Proposition de répartition (volumes de 0,6 à 0,9, hauteur 0,95 à 1,05 au hasard) :

| Transition | Sons |
|---|---|
| vers le pas (1) | `vehicle.driver.click` ou `vehicle.driver.kiss`, puis `vehicle.driver.rein_snap` |
| vers le trot (2) | `vehicle.driver.rein_snap` (les variantes 3 et 5 font « hop, hop »), parfois `vehicle.driver.click` |
| vers le galop (3) | `vehicle.driver.rein_snap` + `vehicle.driver.whistle` ; cabrage : `minecraft:entity.horse.angry` (vanilla) |
| palier inférieur | `vehicle.driver.whoa` (variantes 2 et 5 : « ho… hooo ») |
| arrêt | `vehicle.driver.whoa` ; ébrouement du cheval : `vehicle.caravan.horse_snort` |
| recul | `vehicle.driver.whoa` ou `vehicle.driver.click` |

Hennissement court au départ : `vehicle.caravan.horse_neigh` (vanilla `entity.horse.ambient`). Les pas des sabots :
bruit de pas du bloc sous chaque sabot (`BlockSoundGroup`) au contact animé, ou `vehicle.caravan.horse_gallop` (vanilla)
si l'on veut le son de galop du jeu.

### 1.44.0 : sifflet d'appel, pluie sur la bâche, airs du cocher

- `vehicle.caravan.whistle_call` : le sifflet du joueur qui appelle sa caravane (touche « Appeler ma caravane ») : ton
  presque pur des lèvres, montée puis descente (« fuuuit… fuiiou »), attaques soufflées ; cinq dessins (deux notes, trois
  notes, montée-descente, appel de berger). Joué à la bouche du joueur, même variante pour tous (graine envoyée par le
  serveur), catégorie Joueurs, ~48 blocs.
- `vehicle.caravan.rain_canvas_loop` : pluie sur une bâche tendue entendue de dessous : trains d'impulsions de Poisson
  (petites gouttes) à travers les résonances courtes de la toile, grosses gouttes plus sourdes, filets d'eau bulleux aux
  bords, souffle de la pluie tout autour, rafales lentes ; boucle sans couture. Jouée sans position (autour de l'auditeur)
  aux passagers assis à l'intérieur, catégorie Météo, plus forte par orage.
- `vehicle.driver.tune_1` à `tune_6` : six airs **originaux composés pour le mod** (notation dans le script,
  `DRIVER_TUNES`) : 1 gigue en ré dorien (6/8), 2 marche en mixolydien, 3 air lent en éolien avec appoggiature, 4 air
  insouciant pentatonique, 5 valse en majeur, 6 petite danse dorienne à notes répétées. Sifflement humain : un ton continu
  qui suit la mélodie (glissé de 35 ms entre notes liées, attaque à la langue avec petit relevé de hauteur sinon),
  timing légèrement libre et fins de phrase tenues, vibrato léger arrivant sur les notes longues, hauteur qui erre un peu,
  souffle autour du ton (plus présent dans l'aigu), petite inspiration dans les silences, une touche d'espace extérieur.
  Trois façons de chaque air (telle quelle, un peu plus lente et plus aiguë, un peu plus vive et plus grave) ; tous les
  clients jouent la même (graine = début de la ligne). Joués depuis la bouche du cocher en suivant la caravane, ~24 blocs.
- Réponses du cheval aux paroles du cocher : `vehicle.caravan.horse_snort` et `vehicle.caravan.horse_neigh` (vanilla
  référencés) ; bruit de bouche avant la phrase : `vehicle.driver.click` ou `vehicle.driver.kiss`.
- Sous-titres des familles `caravan` et `driver` : en français dans `fr_fr.json` **et** `en_us.json` (dialogues des
  caravanes en français dans toutes les langues, `FRENCH_EVERYWHERE` dans le script).

## Profils (`assets/medievalships/vehicles/sounds/<id>.json`)

Écrits par `tools/audio/vehicle_profiles.py` au format du moteur (voir plus bas). Affectation proposée (l'équipe du
moteur la règle dans chaque véhicule, `PilotedVehicle.soundProfile()`) :

| Profil | Véhicules | Portée | Couches en boucle | Couches ponctuelles | Choc |
|---|---|---|---|---|---|
| `navire_petit` | rowboat | 32 | clapotis, sillage | rames (rythmées par la vitesse), tolets, léger grincement, éclaboussures, vagues, virage, freinage | bois léger |
| `navire_moyen` | trade_sloop, galley, medieval_galley, elven_sailboat, old_corsair | 56 | clapotis, sillage, vent dans le gréement, voiles | vagues, éclaboussures, cordages, poulies, voiles qui claquent / battent / se gonflent, bois qui travaille, grincements légers (lent), coque, gouvernail, détente (ralentissement) | bois moyen |
| `navire_grand` | galleon, warship, fortress_ship, royal_lion_ship, blue_frigate, dragon_junk | 80 | clapotis, sillage, étrave, vent, voiles, **structure** (vibration sous charge dans les virages) | idem moyen en plus grave + craquements profonds, mâts, chaînes | bois lourd |
| `navire_vapeur` | steam_paddleboat, gear_steamship | 72 | clapotis, sillage, machine, pistons (cadence = vitesse), engrenages, roue à aubes | échappement, vapeur, cliquetis, **sifflet de chaudière** (toutes les 2,5 à 6 min), changement de régime (accélération), vapeur relâchée et régime qui baisse (ralentissement), bois, métal, gouvernail | métal |
| `navire_fantome` | ghost_viking, ghost_sloop | 48 | clapotis, sillage, ambiance spectrale (très basse), voiles en lambeaux | bois ancien, grincements inquiétants, souffles, **murmures lointains** (toutes les 80 à 200 s), chaînes, cordages, vagues, gouvernail, soupir | bois moyen |
| `dirigeable_vapeur` | steampunk_airship, rustic_skiff | 72 | hélices, machine, pistons, engrenages, vent | échappement, vapeur, cliquetis, sifflet, régime, cordages, poulies, rafales, nacelle, enveloppe | métal |
| `dirigeable_cristal` | crystal_airship | 80 | bourdonnement arcanique, hélices, voiles, structure, vent | tintements cristallins, énergie, bois, coque, voiles, gouvernail, élan (accélération), ralentissement | bois lourd |
| `montgolfiere` | hot_air_balloon | 48 | vent | **brûleur**, nacelle d'osier, cordages, enveloppe, rafales | bois léger |
| `leviathan` | sky_leviathan | 112 | vent, structure, engrenages de la tour | craquements profonds, coque, mât, cordages, poulies, chaînes, ailerons, **souffle grave** de la créature, **plainte lointaine** (rare), rafales, gouvernail | bois lourd |
| `nautilus` | nautilus | 64 | machine, pistons, engrenages, clapotis, sillage | **coque sous pression**, métal qui travaille, bulles, ballasts, cliquetis, vagues, régime, gouvernail | métal |
| `caravane_base` | (inclus par les autres) | 40 | **roues au pas / au trot / au galop** (bandes de vitesse 0–0,48, 0,42–0,82, 0,78–1, fondu de 12 ticks), **flamme** des lanternes (très basse) | roues sur le sol (`@surface_step_heavy`), **gravier** (dès le trot), grincement au pas, roues qui grincent (trot, galop), essieux, respiration (jusqu'au trot) et **souffle fort / ébrouement au galop** (vanilla `entity.horse.breathe`, toutes les 3 à 6 s), **hennissements** vanilla (rares), sangles, harnais, **lanternes** : vitres qui tintent, chaînette, crochet (avec la vitesse, les virages et les changements d'allure), bagages, tissus, caisse, bois, départ (sangles qui se tendent), arrêt (souffle) ; **pas de sabots** (joués par le code) | bois léger |
| `caravane_bois` | royale, guerrier, druide, corsaire… | 40 | = base | = base | bois léger |
| `caravane_magique` | arcanique, archimage | 40 | base + bourdonnement | base + tintements cristallins, énergie, élan | bois léger |
| `caravane_vapeur` | ingenieur, industrielle | 40 | base + engrenages, pistons, petite machine | base + échappements, grincements métalliques, métal, vapeur, régime, petit sifflet (très rare) | métal |
| `caravane_ruines` | ruines | 40 | base + magie turquoise | base + pulsations, tintements graves, pierre qui racle, pierres | bois léger |
| `caravane_dragon` | chasseur_dragons | 40 | = base | base + ossements, chaînes, lourde chaîne | bois léger |

### Les situations du tableau

| Situation | Ce qu'on entend |
|---|---|
| Immobile | clapotis (plus fort à l'arrêt), craquements rares (cadences réduites à vitesse nulle) ; caravane : souffle du cheval, hennissement de temps en temps |
| Lent | grincements légers (`max_speed` 0,6), rames ; caravane au pas : roues lentes qui grincent à chaque tour, cailloux isolés, respiration calme |
| Rapide | sillage, étrave, vent dans le gréement, éclaboussures, craquements forts et plus fréquents ; caravane au trot : grondement régulier, gravier, coups des foulées ; au galop : grondement dense, pluie de gravier, caisse qui claque, cheval qui souffle fort |
| Virage | cordages, poulies, gouvernail (`min_turn`), voiles qui claquent, structure qui vibre (grands navires, dirigeables, léviathan) ; caravane : lanternes et chaînette plus fréquentes, essieux, sangles |
| Accélération | couches en boucle qui montent avec la vitesse (volume et hauteur suivis chaque tick) et avec `accel` ; voiles qui se gonflent, changement de régime, échappements plus serrés, brûleur plus fréquent, sangles qui se tendent ; caravane : changement de boucle de roues par fondu, lanternes qui se balancent |
| Ralentissement | descente progressive des boucles ; bois qui se détend, vapeur relâchée, régime qui baisse, rames qui freinent, souffle du cheval, lanternes qui se balancent |
| Collision | `impact` : bois léger, moyen, lourd ou métal selon le profil (seuil `min`) |
| Mer agitée | `rough` : vagues contre la coque bien plus fréquentes, éclaboussures, craquements, chaînes, rafales, clapotis plus fort |

### Densité (rien d'agaçant)

Nombre moyen de sons ponctuels par minute que donnent les profils (calcul sur les intervalles et les taux, hors rames
et roues sur le sol, rythmées par l'allure ; les pas des sabots ne sont plus dans les profils). Lent = vitesse 0,3 (le
pas d'une caravane), Rapide = 1 (le galop) ; au trot (0,65), `caravane_base` donne 74 sons par minute. La plupart
sont joués à des volumes de 0,2 à 0,5 :

| Profil | Immobile | Lent | Rapide | Virage | Accélération | Ralentissement | Mer agitée |
|---|---|---|---|---|---|---|---|
| `navire_petit` | 7 | 23 | 49 | 62 | 30 | 46 | 57 |
| `navire_moyen` | 13 | 30 | 45 | 73 | 45 | 42 | 72 |
| `navire_grand` | 17 | 36 | 59 | 90 | 53 | 51 | 88 |
| `navire_vapeur` | 16 | 27 | 55 | 56 | 49 | 43 | 62 |
| `navire_fantome` | 13 | 16 | 23 | 42 | 18 | 22 | 45 |
| `dirigeable_vapeur` | 21 | 29 | 47 | 57 | 48 | 38 | 51 |
| `dirigeable_cristal` | 16 | 22 | 36 | 69 | 39 | 31 | 43 |
| `montgolfiere` | 16 | 20 | 28 | 35 | 36 | 25 | 41 |
| `leviathan` | 14 | 20 | 35 | 68 | 28 | 30 | 44 |
| `nautilus` | 15 | 21 | 37 | 45 | 37 | 33 | 48 |
| `caravane_base` / `_bois` | 10 | 48 | 85 | 94 | 81 | 77 | 70 |
| `caravane_magique` | 15 | 55 | 98 | 104 | 97 | 86 | 81 |
| `caravane_vapeur` | 21 | 64 | 111 | 117 | 112 | 94 | 90 |
| `caravane_ruines` | 15 | 62 | 111 | 117 | 98 | 95 | 97 |
| `caravane_dragon` | 10 | 59 | 104 | 110 | 94 | 90 | 92 |

Sons rares : sifflet de chaudière toutes les 2,5 à 6 min (navires à vapeur), 3 à 7 min (dirigeables), 4 à 8 min
(caravanes à vapeur) ; hennissement toutes les 1,7 à 4 min ; murmures fantômes toutes les 80 à 200 s ; plainte du
léviathan toutes les 3 à 7,5 min.

## Format lu par le moteur et conventions retenues

```json
{"include": ["caravane_base"], "cull_distance": 40,
 "layers": [{"id": "...", "kind": "loop|random", "sound": "...", "anchor": "...", "spread": [x, y, z],
             "interval": [min, max], "rate": {...}, "volume": {"base": b, "jitter": j, ...},
             "pitch": {...}, "fade_ticks": n, "when": {...}}],
 "impact": {"sound": "...", "anchor": "...", "min": m}}
```

* Courbes `speed`, `turn`, `accel`, `rough` : points `[x, y]` interpolés linéairement, multipliés entre eux et par
  `base`. Les courbes `accel` couvrent **−1 à 1** (négatif = ralentissement) et valent 1 autour de 0 : un moteur qui
  bornerait `accel` à 0..1 perdrait seulement la partie « ralentissement ».
* `when.accelerating` : `true` = accélère, **`false` = ralentit**, `null` = indifférent ; `moving` : `true` = en
  mouvement. Les couches « ralentissement » portent `{"moving": true, "accelerating": false}`. Le moteur (sur la branche
  d'intégration, `VehicleSoundProfile`) lit bien `false` comme « ralentit » (`accel` < −0,15) ; il accepte aussi
  `max_turn`, `min_rough` et `max_rough`, que le validateur connaît.
* Une boucle peut porter un `when` : le moteur la fait alors taire par fondu quand la condition tombe et la relance par
  fondu quand elle revient. Les roues des caravanes s'en servent pour les **paliers** : `speed` vaut la vitesse divisée
  par `topSpeed` (0,26 bloc par tick), donc pas ≈ 0,35, trot ≈ 0,65, galop = 1 ; les bandes `min_speed` / `max_speed`
  se chevauchent un peu (0,42–0,48 et 0,78–0,82) pour un fondu enchaîné pendant le changement de palier. Sans `when`, le
  volume d'une boucle suit déjà les courbes (0 à l'arrêt pour le sillage, la roue à aubes…).
* Aucune courbe `rate` ne vaut 0 (l'intervalle est divisé par le taux) ; aucune couche ponctuelle ne peut se déclencher
  plus souvent que toutes les 3 ticks ; le produit des volumes ne dépasse jamais 1,0 et la hauteur reste entre 0,5 et
  2,0 (bornes de Minecraft) — le validateur le vérifie.
* `include` ajoute les couches du profil inclus (récursivement) ; les identifiants de couche restent uniques après
  inclusion. `cull_distance` et `impact` sont propres à chaque profil (tous les profils les donnent).
* `spread` : décalage aléatoire de ± x, y, z blocs (repère local du véhicule) autour de l'ancre, à chaque déclenchement.
* Ancres utilisées : navires `hull`, `mast`, `sail`, `engine`, `waterline`, `rudder`, `bow`, `stern`, `chimney` ;
  caravanes `horse`, `hooves`, `wheels_front`, `wheels_rear`, `axle`, `body`, `roof`, `lanterns`, `luggage`, `fabric`,
  `chimney`, `crystals`, `engine` (une ancre absente d'un véhicule retombe sur `hull`, puis l'origine).

## Limites connues (écoute impossible pendant la fabrication)

Les sons ont été vérifiés par leurs spectrogrammes, enveloppes, niveaux et raccords, **pas à l'oreille**. Ce qui risque
de sonner faux, par ordre de risque :

* **Murmures fantômes et souffles** : des formants sur du bruit donnent un chuchotement plausible de loin, mais sans
  voix réelle ils peuvent évoquer un souffle de vent ou un « chhh » ; ils sont rares et bas exprès.
* **Plainte de la créature** (léviathan) : synthèse harmonique formantée, peut sonner « synthétique » (corne, orgue)
  plutôt qu'animale ; très rare et lointaine.
* **Vagues, sillage, brûleur, vent** : du bruit filtré peut sembler un peu « soufflé » / grésillant comparé à de vraies
  prises d'eau ; les bulles et gargouillis aident, sans égaler un enregistrement.
* **Craquements profonds et structure** : centrés vers 150–300 Hz, ils peuvent être peu audibles sur de petits
  haut-parleurs (le grain de frottement reste audible dans les médiums).
* **Pistons, engrenages, roue à aubes** : cadence fixe dans le fichier ; elle suit la vitesse par la **hauteur** de
  lecture (0,6 à 1,35), donc le timbre monte avec le rythme (effet « moteur » voulu, mais artificiel aux extrêmes).
* **Sifflet de chaudière** : accord de tuyaux propre ; aucun souci d'agacement (toutes les 2,5 à 6 minutes), mais il peut
  paraître trop « pur ».
* Les noms d'événements vanilla utilisés existent depuis longtemps (1.9 à 1.21) ; ils n'ont pas pu être vérifiés dans
  le jeu 1.21.11 depuis cet environnement (pas de jeu ni d'index d'assets local). Un nom absent ne ferait que se taire
  (avertissement dans le journal).
* **« Hooo » du cocher** : voix de synthèse volontairement très soufflée et instable (formants o → ou, 85–120 Hz) ;
  elle peut rester un peu « artificielle » ; une variante sur cinq n'est qu'une expiration grave. **Bisou** : un
  couinement soufflé qui peut rappeler un petit oiseau. **Claquement de langue** : plausible, mais très bref (crête à
  −1,5 dBFS, niveau moyen plus bas que les autres sons) ; à doser par le volume côté code.
* **Gravier** : il ne dépend pas du bloc sous la roue (il craque aussi sur l'herbe ou le sable) ; il reste discret et
  n'arrive qu'à partir du trot, et le bruit de pas du bloc (`@surface_step_heavy`) donne la vraie matière du sol.
* **Flamme des lanternes** : si basse qu'elle ne s'entend qu'à l'arrêt et tout près ; elle joue aussi de jour (le moteur
  ne sait pas si les lanternes sont allumées).
* Aucun test en jeu de ces sons ici. Le moteur (équipe A) est maintenant sur la branche d'intégration ; son format a été
  vérifié en lisant son code (courbes, `when`, fondus des boucles, jetons), pas en jeu.
