# Les Friches — la grande carte (contrat commun)

Demande de l'utilisateur : un open world **très grand, où l'on ne s'ennuie jamais**, et un vrai **petit village** à la
place du camp, dans l'esprit du Refuge du jeu d'origine. `DIRECTION.md` reste la loi pour la beauté ; ce document dit
comment 2 km × 2 km tiennent ensemble. **Une belle carte dense vaut mieux qu'une carte immense et vide.**

## Le terrain

`atlas/` est dessiné par `outputs/Blender/friches/world_map.py` (lead). x vers l'est, z vers le sud, mètres, origine sur
l'ancienne ville, de -1024 à 1024. Un seul niveau d'eau : `-1.6` (mer, rivière, canal du village, marais). Lecture par `atlas.gd` :
`height(x,z)`, `normal`, `share(region,x,z)`, `region(x,z)`, `road`, `trail`, `near_way`, `rock`, `places[key]`, `plan`.

| Région | Lieu-dit d'origine | Caractère |
|---|---|---|
| `town` Les Halles (0, 0) | Les Halles | La ville déjà faite, à ses coordonnées d'origine (±128 m), ouverte à l'est sur la rivière |
| `village` Le Refuge (30, 420) | Le Refuge | Village habité, sur pilotis, des deux côtés du canal (x = 30, axe nord-sud, ~11 m de large) |
| `marsh` Les Serres (-560, 560) | Les Serres | Jardins noyés, grandes verrières effondrées, roseaux, nénuphars, passerelles |
| `coast` Port Azur (640, 560) | Port Azur | Port échoué : grues, cargo couché, conteneurs avalés par les plantes, plage, phare, falaises |
| `highland` Le Beffroi (-40, -640) | Le Beffroi | Hautes landes, bruyère, rochers, gorge de la rivière, barrage, tour de l'horloge, coupole |
| `forest` Le Berceau (-660, -120) | Le Berceau | Futaie géante et sombre, fougères, mousse, l'Arbre-mère, autoroute avalée |
| `rust` Les Fonderies (620, -420) | — | Vallée industrielle : haut fourneau, rails, gazomètre, carrière noyée, feuillages d'automne |
| `meadow` | — | Prairies fleuries, haies, bosquets, vieilles routes entre les régions |

`plan.json` donne 38 lieux : `landmark` (visible de loin, un par région), `outpost` (avant-poste : tente, feu, voyage rapide),
`arena` (terrain dégagé pour une grande bête), `site` (curiosité à explorer). S'y ajoutent routes, sentiers, ponts, panoramas.

## Les douze lieux des chemins (deuxième vague, voir `AMBIANCE.md`)

Douze lieux comblent les prairies vides. Chacun est une petite scène, simple et forte : une silhouette qu'on voit de loin,
un détail qui raconte quelqu'un, un intérieur ou un dessus à explorer, une récompense. Même vieille Europe d'artisans que le
reste de la carte ; noms et enseignes à nous, aucune marque, rien de moderne.

| Clé | Lieu | L'image à réussir |
|---|---|---|
| `cloche` (70, 805) r 66 | La Grande Cloche | Une cloche de bronze verdi colossale (une quarantaine de mètres), couchée de biais dans l'herbe haute, face à la mer (voir plus bas) |
| `roue` (-210, 830) r 40 | La Fête foraine | Grande roue de fer et de bois penchée, avalée par les glycines, que l'on voit du village et que l'on escalade ; manège de chevaux de bois, stands, lampions |
| `theatre` (420, 370) r 30 | Le Théâtre de verdure | Gradins d'herbe, arche de scène en ruine, décors de toile peinte en lambeaux ; la nuit, les feux de la rampe se rallument seuls, et ce sont des lucioles |
| `ecole` (-235, 70) r 24 | L'École du talus | Préau, porte-manteaux, tableau encore écrit, un arbre qui a poussé dans la classe, cloche qui sonne au grappin |
| `bassins` (500, 150) r 24 | Les Bassins bleus | Bains publics de faïence bleue sous une charpente de fer ouverte, devenus mare claire : nénuphars, plongeoir, grenouilles, cabines |
| `relais` (640, 60) r 20 | Le Relais du carrefour | Auberge de poste : cour, écurie, diligence sous le lierre, salle à la table encore mise, enseigne qui grince, une lampe allumée |
| `lilas` (235, 480) r 20 | La Rue des Lilas | Lavoir, barbier, trois maisons à colombages sous les lilas ; du linge récent sur un fil : quelqu'un dort ici |
| `terminus` (-250, 450) r 16 | Le Terminus | Tramway sous la vigne, kiosque, horaires émaillés, lit de fortune sur la banquette arrière |
| `halte` (330, -60) r 22 | La Halte | Petite gare, deux wagons de bois sur une voie noyée de fleurs, passage à niveau qui tinte |
| `roulottes` (770, 200) r 18 | Les Roulottes | Roulottes peintes de voyageurs sous les pins, table commune, cerf-volant pris dans une branche, vue sur la mer |
| `bains` (-430, -420) r 24 | Les Bains du col | Source chaude, vapeur entre les rochers, auberge en bois : s'y baigner rend toute la vie |
| `velodrome` (-330, 290) r 44 | Le Vélodrome | Arène de chasse : anneau de bois relevé et rompu, gradins, tribune à marquise, pelouse redevenue prairie |

**La Grande Cloche.** Elle a roulé là quand elle est tombée ; le sillon est devenu une allée de fleurs. La brèche par
laquelle on entre est fermée par des ronces, qui sèchent quand la Couronne-Ronce est chassée
(`game.progress.cleared.has("q4")`). Dedans : une cathédrale de bronze, fentes de lumière, eau claire au fond, mousse et
lierre, inscriptions en relief sur la paroi, échafaudage des derniers fondeurs. Le battant couché se remet en mouvement
avec un geste publié dans `acts` (voir `CONTRAT.md`) qui appelle `game.vespers(position)` : tout le reste est déjà fait.
Aucun ennemi, aucune frayeur : c'est la récompense de tout le voyage.

## Un lieu = un fichier

`sites/<key>.gd` hérite de `sites/site.gd` (à lire en entier). `sites.gd` le trouve tout seul, appelle `plan()` au chargement
(emprises, services, sans maillage, < 5 ms), `far(node)` une fois (silhouette permanente, quelques centaines de triangles),
puis `build()` en arrière-plan, par tranches : **`await breath()` entre chaque pièce, jamais plus de 5 ms d'affilée**.
`update(camera, delta)` tourne quand le joueur est à moins de 250 m.

- Végétation d'un lieu : appeler `world.flora` (`tree` `bush` `wall_ivy` `ivy_carpet` `curtain` `roof_garden` `seed_plant` `drift`…)
  puis `world.flora.flush(host)` **sans `await` entre les deux**. Le semis naturel de la région se fait tout seul autour,
  hors de `footprints` et réduit dans `clearings`.
- Matières : `world.shader("ruin")`, `props`, `glass`, `timber`… déjà faites pour la ville. Les réutiliser avant d'en créer.
  Un shader partagé ne se modifie pas : s'il manque quelque chose, en créer un nouveau dans `sites/`.
- Modèles réutilisables : `models/props/*.res` (voir `ruins.gd`, `street.gd`, `props.gd`). Nouveaux : `models/<lot>/`, textures `tex/<lot>/`.
- Le jeu lit `climb_walls` `climb_trunks` `anchors` `gather` `relics` `vistas` `spots` `lairs`. Le joueur grimpe, court aux murs, s'accroche
  au grappin, plane et nage : chaque lieu doit offrir **au moins deux façons d'y monter, un point haut et une raison d'y aller**.
- Ce qui rend un lieu intéressant : une silhouette lisible de loin, un chemin qui se découvre, un intérieur ou un dessous,
  un détail raconté (relique), une récompense.

### Aperçu sans attendre le moteur

```
godot --path . --position 9000,9000 --resolution 1600x900 -s res://friches/site_check.gd -- <dossier> <key> [key…] [view=x,y,z,tx,ty,tz,nom …] [hour=18.5] [reach=220]
```

Rend le relief réel, l'eau, la lumière et le lieu ; les plantes sont muettes tant que le moteur n'est pas livré (`sites/quiet.gd`).
Quand le moteur l'est : `-s res://friches/check.gd -- <dossier> at=x,y,z,tx,ty,tz,nom` et `res://friches/friches.tscn -- play at=x,z,yaw`.

## Budgets

| | |
|---|---|
| Images/s, 1080p, qualité haute, RX 9070 XT | 60 au minimum partout, 90 visés |
| À-coup dû au chargement, en planant à 15 m/s ou au grappin à 30 m/s | 8 ms au plus |
| Écran de chargement | 12 s au plus |
| Par lieu, vu de près | 2 M triangles, 400 appels |
| Poids par lot dans le dépôt | 25 Mo, matières de la ville réutilisées d'abord |

## Qui fait quoi

Un fichier n'a qu'un propriétaire. **Aucune écriture git** : le lead s'en charge. Les autres chargent tes fichiers à tout moment :
garde-les analysables.

| Lot | Fichiers |
|---|---|
| Lead | `atlas.gd` `atlas/` `light.gd` `grade.gd` `sky` `water` `life.gd` `friches.gd` `hud.gd` `progress.gd` `stage.gd` `sites.gd` `sites/site.gd` `sites/preview*` `site_check.gd` `check.gd` `batch.gd` `CARTE.md` |
| Moteur et végétation | `world.gd` `terrain.gd` `stream.gd` (nouveau) `flora.gd` `cover.gd` et leurs shaders, `models/plants/` `tex/plants/` `tex/ground/` |
| Village | `sites/refuge.gd` `sites/refuge/` `models/village/` `tex/village/`, plus la ville (`ruins.gd` `street.gd` `camp.gd` `explore.gd` `props.gd` `world_check.gd`) |
| Berceau et Serres | `sites/{mere,cabanes,autoroute,chapelle,clairiere,orangerie,pontons,noria,verger,tunnels}.gd` `models/wilds/` `tex/wilds/` |
| Port, Fonderies, Beffroi | `sites/{cargo,quai,phare,criee,greve,fonderie,triage,gazometre,carriere,beffroi,bergerie,barrage,coupole,lande}.gd` `models/works/` `tex/works/` |
| Monstres, joueur, son | comme dans `DIRECTION.md` |

## API que le moteur doit garder

`world.build(quality)`, `world.update_fx(camera, delta)`, `world.apply_quality`, `world.atlas`, `world.light`, `world.sites`, `world.terrain`
(`height` `normal` `WATER` `street` `wildness` `CAMP` `PLAZA` `LAKE`), `world.flora`, `world.ruins`, `world.explore`, `world.materials`,
`world.solid`, `world.texture`, `world.shader`, `world.surface`, `world.climbable`, `world.anchors`, `world.gather_nodes`, `world.relics`,
`world.vistas`, `world.harvest`, `world.regrow`, `world.ZONES`, `world.camp_points`, `world.walkable`, `world.route`.
S'y ajoutent `world.site_ready(site)` (appelé quand un lieu vient d'être construit) et le signal `world.ready_at(point)`.
