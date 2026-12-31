# Les Friches — contrat entre les modules (v2 : première personne)

Nouveau mode de Vesper dans `outputs/VesperGodot/friches/` (scène `res://friches/friches.tscn`, script `friches.gd`).
Les modes d’origine (main.gd…) ne sont pas touchés.

## Vision

On garde **l’esprit du Vesper d’origine** : FPS solo en vue subjective, **classes de héros** (les héros de Vesper,
leurs armes à la première personne `models/Field0..10.glb`, leurs techniques A/E et leur ultime F, portraits `cast.png`),
**objets** (les objets de la boutique d’origine — Hellfire, Escapement, Hawkeye… — deviennent des talismans à forger),
et on **refait tout le reste** : bestiaire, monde, exploration, déplacements. Genre : chasse de grands monstres
(parties fragiles, points faibles, rage, fuite, dépeçage, forge). Monde : ville en ruines très verdoyante, lumière
chaude, rayons, feuillages translucides. La barre visuelle : faire nettement mieux que `outputs/Grove-Lake.jpg`,
`outputs/Titan0-0.jpg` et `refuge-quais.jpg`. Tout reste original (aucune reprise d’un autre jeu).

## Conventions

- Godot 4.8, Forward+, GDScript typé, tabulations, identifiants en anglais, **textes affichés en français**.
- Pas de `class_name` global : `preload("res://friches/xxx.gd")`.
- Y vers le haut, mètres, modèles orientés vers **-Z**. Couche physique 1 : décor statique. Le joueur est un
  `CharacterBody3D` (couche 2, masque 1). Les monstres n’ont pas de corps physique : ils suivent le terrain et
  exposent des sphères de touche et des cercles de corps.
- Textures brutes via `Image.load_from_file` (fonctionne depuis un clone sans import), comme le reste de Vesper.
- Touches **physiques** (ZQSD en AZERTY = WASD en QWERTY).

Moteur : `outputs/Godot/Godot_v4.8-stable_win64_console.exe`
(`--headless --check-only -s res://friches/x.gd` pour vérifier un script ; rendu : `--resolution 1600x900 -s res://friches/check.gd -- <dossier> [vues]`).

## Monde — `world.gd` (Node3D)

Carte de 2 km × 2 km (x vers l’est, z vers le sud ; plan des lieux dans `CARTE.md`, données dans `atlas/`), chargée par
morceaux autour du joueur. `await world.build(quality)` (0 rapide, 1 équilibrée, 2 haute). API stable :

| Membre | Rôle |
|---|---|
| `terrain.height(x, z)`, `terrain.normal(x, z)`, `terrain.WATER`, `terrain.CAMP`, `terrain.PLAZA`, `terrain.LAKE` | Sol et repères |
| `ZONES` : `[{key, name, center: Vector2, radius}]` | Terrains de chasse (le camp est interdit aux monstres) |
| `route(a, b) -> PackedVector3Array`, `walkable(p) -> bool` | Navigation au sol des monstres |
| `solid(center, basis, size)` | Boîte de collision statique |
| `camp_points` : `{spawn, spawn_yaw, board, forge, chest, tent, rack, fire}` | Points d’interaction du camp (`rack` = râtelier des classes) |
| `climbable(p: Vector3, normal: Vector3) -> bool` | Paroi couverte de lierre escaladable à ce point |
| `anchors : Array[Vector3]` | Points d’ancrage du grappin (branches, poutres, sommets) |
| `gather_nodes : Array` de `{kind, item, at: Vector3, ready: bool}` + `harvest(i)` / `regrow(i)` | Cueillette, minerai, insectes… |
| `relics : Array` de `{id, at: Vector3, title, text}` | Fragments de récit à trouver |
| `vistas : Array` de `{at: Vector3, name}` | Points de vue (découverte de la carte) |
| `update_fx(camera, delta)` | Appelé à chaque image (particules, faune d’ambiance, feu…) |
| `flora.materials.grass/flowers` : `pusher`, `beast`, `beast_radius` ; `materials.water` : `ripple` | Herbe qui plie, rides |
| `apply_quality(level)`, `env`, `sun` | Rendu |
| `await prepare(p)`, signal `ready_at(p)` | Rend prêts les alentours de `p` avant d’y poser le joueur |
| `water_at(x, z) -> float` | Niveau de l’eau, `-INF` au sec |
| `atlas` : `plan`, `places`, `region_at`, `share(région, x, z)` | Régions et lieux (`atlas.gd`) |
| `sites.find(clé)` | Lieu construit : `built`, `spots` (services), `people` (au Refuge) |
| `porte_points` | Services de l’ancien camp, avant-poste de la Porte Sud |
| `light` | Heure, météo et lumière (ci-dessous) |

### Heure et météo — `light.gd` (`world.light`)

`hour` (0..24), `night`, `golden`, `rain`, `wet`, `wind`, `cover`, `flash`, `running` ; `set_hour(h)`,
`set_weather("clair" | "voile" | "brume" | "pluie" | "orage", soudain := false)`, `clock_text()`, `bolt` (appelée avec le
délai du tonnerre). Un jour dure 36 minutes. Uniformes globaux des shaders : `wet`, `rain`, `night`, `wind`.

Sous les arbres, `shafts.gd` (créé par `light.gd`) pose des puits de lumière dans les trouées de la voûte
(`flora.crowns`) : un faisceau doux dans l'axe du soleil et une vraie lampe à son pied. Rien à faire ailleurs : ils suivent
la caméra, l'heure et le temps qu'il fait. Coût mesuré en forêt, 1080p, qualité haute : 0,1 à 0,2 ms.

## Jeu — `friches.gd` (racine) — API appelée par les modules

```
game.world, game.player, game.cam, game.beasts (Array, grands et petits), game.audio
game.input_enabled: bool                    # false : le joueur ignore toute entrée (menus, cinématique, évanouissement)
game.prompt: String                         # invite d’interaction affichée ; non vide ⇒ F interagit (friches.gd), pas d’ultime
game.menu: String                           # "" en jeu ; friches.gd gère Tab (carte), Échap (pause) et la capture de la souris
game.stats : {damage, fire_rate, magazine, weak_point, max_hp, lifesteal, speed, regen, ability, cooldown, storm_coil, ultimate}
             (multiplicateurs, 1.0 = neutre ; max_hp = PV **ajoutés** aux PV de la classe, regen = PV/s, lifesteal = fraction ;
             storm_coil booléen) — calculés depuis les talismans équipés. Sacoche : `potion`, `grande_potion`, `bomb`
game.notify(text, tone := "info")          # info, good, warn, danger
game.damage_number(at, amount: int, weak: bool)
game.shake(strength)  game.hitstop(seconds)
game.sfx(name, at := Vector3.INF, volume_db := 0.0)
game.camp_point(key) -> Vector3
game.ray_beasts(from: Vector3, to: Vector3) -> Dictionary   # {beast, part, point, distance} du plus proche, {} sinon
game.beasts_near(center: Vector3, radius: float) -> Array    # [{beast, part, point}] une entrée par monstre
game.consume(item_id) -> bool                                # objet consommable de la sacoche (potion, bombe…)
game.people() -> Array                     # habitants du Refuge {key, name, role, lines, at, node}
game.talk(key)  game.talk_next()           # conversation et requête d’un habitant
```

- `journey.gd` (`game.journey`) : découverte de la carte, noms des lieux, avant-postes, voyage rapide
  (`await travel(clé)`), réveil à l’abri le plus proche, bêtes qui rôdent dans leur territoire (`LAIRS`) et petites meutes
  par région (`species.gd` : `regions`, `active`, `odds`, `pack`).
- `village.gd` : requêtes des habitants, repas de l’auberge, étal, heures de repos.
- `progress.gd` : chasses `q0`–`q4`, contrats du jour, talismans, sauvegarde `user://friches.cfg`
  (les captures et les contrôles écrivent dans `user://friches_essai.cfg`, jamais dans la partie du joueur).

### Agir sur un lieu, et les vêpres

Un lieu publie ses gestes dans `acts` (site.gd) : `acts.append({"at": Vector3, "text": "Sonner la cloche de l'école",
"do": func(game): …, "reach": 2.8})`. Le jeu affiche l'invite (touche F) et appelle `do(game)`. Aides à disposition :

- `game.bathe(texte)` : fondu, trois quarts d'heure passent, santé pleine, sauvegarde (source, bains) ; refusé en chasse.
- `game.vespers(at)` : la cérémonie de la Grande Cloche (`vespers.gd`). Les heures filent jusqu'à 19 h 30, sept cloches
  répondent l'une après l'autre (`cloche_loin`), une colonne de lumière monte sur chacune, puis la carte de fin. Ensuite
  `game.progress.vespers` vaut vrai et les colonnes reviennent chaque soir de 18 h à 22 h.
- `game.sfx(nom, position, dB)`, `game.notify(texte, ton)`, `game.shake(force)`, `game.progress` (lecture).

Forge : deux onglets (touches A et E). L'onglet Armes lit `Classes.UPGRADES`, paie avec `progress.improve(clé)` et range
l'état dans `progress.arms` ; `player.tiers` est ce même dictionnaire, l'arme en main change donc aussitôt.

Captures : options `rich` (matériaux à foison), `page=1` (onglet Armes), `vespers` (cérémonie sur place), `known` (carte découverte), `won` (toutes les chasses réussies).

### Premiers pas — `guide.gd`

`game.guide.goal()` → `{text, at}` : le prochain but, écrit en haut à droite et marqué sur la boussole
(rien pendant une chasse). `guide.gestures()` : une ligne par geste `[id, touches, texte, quand, fait]` ;
la carte paraît au premier moment utile et disparaît dès que le geste est fait (`progress.lessons`).
Le menu Pause coupe le tout (`progress.tips`).

### Les ajouts — `plus.gd` et `plus/`

Chaque chose à faire entre deux chasses vit seule dans `plus/<nom>.gd` (base : `plus/ajout.gd`). **Pour en
retirer une du jeu, ôter son nom de `LIST` dans `plus.gd`** : rien d’autre n’en dépend. Un ajout peut répondre à
`setup()`, `update(delta)`, `always(réel)` (menus compris), `prompts()` → `[[où, portée, regard, texte, Callable]]`,
`gestures()` (cartes de `guide.gd`), `input(event)`, `holds()` (l’affichage habituel se tait), `draw(hud)`,
`draw_map(hud)`, et pour son menu `"plus_<nom>"` : `menu_event`, `menu_input`, `draw_menu`. `kept` : ce que la
sauvegarde garde pour lui (`progress.plus[nom]`). `game.plus.view` : caméra qui remplace l’œil du chasseur.

- `photo` (P) : temps arrêté, œil libre à 16 m, heure, ciel, flou, cadre, rendu ; images dans Images/Les Friches.
  Une bête bien cadrée entre au carnet (1 à 3 étoiles).
- `carnet` (N) : douze aquarelles dont il faut retrouver le point de vue. `plus/vues/pages.gd` les décrit,
  `plus/vues/peindre.gd` les repeint depuis le monde (à relancer si un des lieux peints change). Troisième onglet,
  « La vallée » : tout ce qu’il reste à trouver. Un ajout y inscrit ses lignes par `tally()` → `[[texte, eu, total], ...]`.
- `vent` : dix-huit airs montants (mât et manche à air) qui portent le planeur au-dessus des toits, et sept
  courses d’anneaux chronométrées (`WELLS`, `way` = les anneaux, `best`/`good` = secondes pour Vent et Plume).
  Le joueur les ressent par `player.lift_air` et `player.lift_calm`. Garder dégagée la colonne au-dessus de chaque mât.
- `rencontres` : en marchant loin du village, toutes les 150 à 290 s, une étoile tombe (matière rare), un follet
  mène à un secret encore inconnu, ou un colis des villageois descend en parachute (`LETTERS`).
- `echos` : la nuit ou dans la brume, quatorze moments du dernier dimanche des gens d’avant, figés dans la lumière,
  s’animent quand on approche. `echos/scenes.gd` : les textes, les lieux, les gestes ; `echos/figure.gd` : le squelette
  et les gestes ; `echos/corps.gdshader` : le corps, dessiné par lancer de rayon. Le quatorzième vient quand on a
  entendu les treize autres.
- `arrivee` : la première partie commence en planeur au-dessus de l’embouchure, titre et trois phrases, vol libre.
- `suites` : deux chapitres de plus par habitant (`ERRANDS`, même forme que `Village.ERRANDS`, avec `after`) et leurs
  remarques sur ce que le chasseur vient de vivre (`REMARKS`). `game.errands()` : toutes les requêtes ;
  `game.errand_for(qui)` : celle du moment.
- `hameaux` : ce qui borde les routes entre deux lieux. `hameaux/bords.gd` est une couche du monde (`world.hamlets`, prévue
  avant les plantes, bâtie après `remains`) : dix hameaux de maisons en ruine (modèles de la ville, prêtés par `ruins.gd`),
  poteaux télégraphiques et leurs fils, épaves (`plus/epaves.gd` : quatre modèles, `place`, `overgrow`, `flush` ; la ville s'en
  sert aussi), et le viaduc coupé au-dessus de la rivière (z = 620).
  Tout lierre s'y grimpe. `hameaux.gd` y ajoute « La tournée » : une boîte aux lettres et une lettre par hameau, à porter
  au suivant (`kept.seen`, `taken`, `given`) ; la tournée complète donne le bienfait `tournee` (course +6 %).
  Contrôle : `loop_check.gd -- hameaux`. Captures : `lettre=<hameau> [ouverte]`.
- `pistes` : la piste de la bête chassée. À moins de 330 m d'elle, jusqu'à quatre traces se posent le long du chemin qui y
  mène (`nav.route`) : empreintes, tronc blessé, pièce tombée de son corps (ses propres maillages, `SHED`), gîte. « Lire la
  trace » apprend un secret vrai sur l'espèce (`FACTS`), rapporte 15 éclats la première fois et lève un pollen doré jusqu'à la
  trace suivante, puis jusqu'à la bête. Quatre secrets connus (griffes du carnet, onglet « Bêtes ») : elle a 10 % de vie en
  moins. Textures : `outputs/Blender/friches/pistes.py`. L'herbe s'efface sous la trace la plus proche (`hollow` dans
  `cover.gdshaderinc`). Contrôle : `loop_check.gd -- pistes`.
- `peche` : F au bord de l'eau (arme rangée), L pour les poissons pris (menu `plus_peche`). Cinq eaux, quatorze poissons
  (`peche/table.gd` : eau, heure, temps, taille, ce qu'ils donnent), un très rare par eau. Si un poisson change, repeindre sa
  planche avec `outputs/Blender/friches/peche_planches.gd`. `viewmodel.gd: guest` prête les mains à un ajout.
  Contrôle : `peche_check.gd -- eaux|regles|luttes|cout`.
- `colosse` : le Berce-Colline, une colline de quarante mètres qui fait le tour de la vallée en deux jours avec une petite
  gare sur le dos. Ce n'est pas une proie. Sa place ne dépend que du jour et de l'heure (`colosse/marche.gd` et
  `parcours.json`, un point par pas) ; ses humeurs s'y ajoutent (`moods`). On y monte par le lierre des pattes, le grappin,
  le planeur, puis par sa tête une fois qu'elle vous connaît (`monture.gd` porte le joueur sur un dos qui bouge). En haut :
  banc, cloche, plaque. Doit rester après `vent` dans `LIST`. Si l'on bâtit sur sa route : `colosse/releve.gd`, puis
  `outputs/Blender/friches/colosse_parcours.py`, puis `colosse_check.gd -- boucle|lierre|grappin|air|tete|dos|retour|haut`.
- `chouette` : Vêpre, qui suit le chasseur (`chouette.gd` : ce qu'elle veut ; `chouette/oiseau.gd` : son corps et son vol ;
  `chouette/plumage.gdshader`). Elle se pose sur les branches (`models/beasts/chouette_perches.json`), les murs et les pierres,
  regarde vers un secret proche encore inconnu, plonge sur les grandes bêtes, lâche une graine au chasseur blessé et vient au
  poing (B). Si un arbre change de forme : `chouette_check.gd -- arbres <dossier>`, puis
  `outputs/Blender/friches/beast_chouette_perches.py`. Contrôle : `chouette_check.gd -- suit|parle|chasse|poing`.
- `logis` : la péniche du chasseur, amarrée au Refuge (`logis/peniche.gd`). Lit, poêle, râtelier, fenêtre ; elle se meuble des
  trophées, des aquarelles, des portraits et des cadeaux des voisins.
- `colporteur` : Ulysse, sa charrette et son âne (`colporteur/etape.gd`), chaque jour à un autre des douze endroits de `SPOTS` ; un
  cerf-volant le signale de loin. Trois marchandises (`GOODS`), dont une rare, et un cornet de marrons.
- `essor` : le Refuge s'embellit en huit étapes (`STEPS` : grandes chasses, services, vêpres), bâties pendant l'absence du chasseur
  (`essor/fete.gd`). Capture : `essor=8`.
  Contrôle des trois : `ajouts_check.gd -- shot faire=logis,colporteur,essor,gestes` (`gestes` : ce que l'on fait dans chacun des
  cinq lieux des chemins ; pour en retirer un, l'ôter de `GESTURES` dans `sites/chemins/lieu.gd`).

## Joueur — `player.gd` (CharacterBody3D) + `classes.gd`

```
setup(game)                         # après add_child ; la caméra du joueur devient game.cam
spawn_at(p, yaw)  refill()  set_class(index)
hurt(amount, source, knock) -> bool # false si invulnérable (esquive). knock : 0 sursaut, 1 projeté, 2 renversé, 3 rugissement
hurt_capsule() -> [bas, haut, rayon]
play_action(name, seconds)          # "carve", "gather", "rest" : arme baissée, joueur immobile
add_trauma(x)                       # secousse caméra
var hp, max_hp, ammo, magazine, cooldowns: Array[float] (A, E), cooldown_max: Array, ultimate (0..100)
var class_index, busy, invulnerable, sensitivity, camera: Camera3D
var quick_item: String              # consommable sélectionné (molette) ; utilisé avec la touche correspondante
var reload_progress: float          # 0..1 pendant un rechargement, -1 sinon
var dash_charges: int, dash_max: int, grapple_cooldown: float (0 = prêt)
var aiming, climbing, gliding, swimming: bool    var last_hurt_from: Vector3
signal fainted
```
`max_hp = CLASSES[i].hp + game.stats.max_hp`, recalculé par `set_class()` et `refill()`.
`classes.gd` : `const CLASSES = [{name, role, weapon, model: "FieldN", portrait, color, text, hp,
abilities: [{name, text, cooldown}, {name, text, cooldown}], ultimate: {name, text}}, ...]`, une entrée par classe jouable reprise des héros de Vesper
(nom, rôle, arme, modèle `FieldN`, portrait = index dans `cast.png` via `Rect2(491+126*(i%6)+(63 if i>=6 else 0), 69+275*(i/6), 118, 260)`,
description, techniques A/E, ultime F, statistiques).
Frappe : armes et techniques touchent les monstres via `game.ray_beasts` / `game.beasts_near` puis
`beast.take_hit(part, damage, point, info)` avec `info = {kind: "shot"/"blast"/"ability"/"melee", weapon, weak_mult}`.

Commandes : déplacement, souris, clic gauche tir, clic droit visée, R recharger, A/E techniques (Q/E physiques),
F ultime **ou interaction quand une invite est affichée**, Espace saut, Maj esquive, C glissade, G grappin,
V coup de crosse, X parade, molette choix d’objet, 1–4 utiliser un objet rapide, Tab carte, Échap pause.

## Bêtes paisibles — `fauna.gd` (Node3D), `game.fauna`

`setup(game)`, `update(delta)`. Cerfs, moutons, sangliers, renards, hérons, goélands et sternes naissent hors de vue autour du
chasseur selon la contrée (`HERDS`), broutent, dorment et fuient ; ils ne se chassent pas. `sitters(de, portée)` : ce que le mode
photo peut prendre (mêmes entrées que `photo.gd: models()`) ; `PORTRAITS` : leurs cases au carnet. Un bruit les effraie par
`get_tree().call_group("fauna", "scare", où, rayon)`. Contrôle : `fauna_check.gd -- herd`.

## Monstres — `beast.gd` (Node3D) + `species.gd`

```
setup(game, species_id, spawn)      # grands monstres et petites créatures (species.small = true)
var species, hp, max_hp, state, enraged, limping
# state : roam, alert, combat, attack, flinch, topple, flee, sleep, dead
hitboxes() -> [{part, center, radius}]
take_hit(part, damage, point, info) -> {damage: int, weak: bool, broken: String, severed: bool}
body_circles() -> [Vector3(x, z, rayon)]   focus_point() -> Vector3
parts_status() -> [{name, label, broken}]  carve_points() -> [{id, at, left}]   carve(id) -> Array
signal died  signal part_broken(label)  signal enraged_changed(on)
```
Le monstre frappe avec `game.player.hurt(...)` après un test sur `game.player.hurt_capsule()`.
`species.gd` : `const SPECIES` (Array ou Dictionary) d’entrées `{id, name, title, zone, small, materials: [{id, ...}], breaks: {partie: matériau}}` ;
friches.gd retrouve une espèce par son `id`. Une petite créature morte est dépecée automatiquement par friches.gd (`carve()` sur chacun
de ses `carve_points()`), puis libérée.

| id | Espèce | Matériaux |
|---|---|---|
| 0 | Broussard, bête de mousse | `broussard_cuir` Cuir moussu · `broussard_defense` Défense de Broussard · `seve_vive` Sève vive (rare) |
| 1 | Verrelame, fauve de verre | `verrelame_ecaille` Écaille prismatique · `verrelame_eclat` Éclat de verre · `verrelame_queue` Queue tranchante · `prisme_pur` Prisme pur (rare) |
| 2 | Couronne-Ronce, cerf ancestral | `ronce_ecorce` Écorce ancienne · `ronce_bois` Bois fleuri · `coeur_ronce` Cœur de Ronce (rare) |
| 3 | Vouivre des toits, volante | `vouivre_membrane` Membrane irisée · `vouivre_croc` Croc de vouivre · `oeil_orage` Œil d’orage (rare) |
| 4 | Mange-Pierre, fouisseur cuirassé | `carapace_pierre` Carapace de pierre · `mandibule` Mandibule · `ambre_fossile` Ambre fossile (rare) |
| 5 | Porte-Épave, bernard-l’ermite géant (Grève) | `species.gd` |
| 6 | Braisard, salamandre des fourneaux (Gazomètre, au crépuscule) | `species.gd` |
| 10 à 13 | Petites créatures (meutes) | `fibre_lierre` Fibre de lierre · `os_leger` Os léger |

Querelles : `beast_duel.gd`. Deux grandes bêtes qui se croisent se battent avec leurs vraies attaques (`beast.duel` : leur proie est
alors l’autre) jusqu’à ce que l’une fuie ; un tir ou un coup du chasseur l’interrompt. `ON := false` les retire. Contrôle :
`beast_check.gd -- duel <id> <id>`.

Cueillette (monde) : `herbe_soin` Herbe de soin · `champignon_bleu` Champignon bleu · `cuivre_rouille` Cuivre rouillé · `cristal_eau` Cristal d’eau · `miel_sauvage` Miel sauvage.

## Son — `audio.gd` (Node)

```
setup(game)  play(name, at := Vector3.INF, volume_db := 0.0, pitch := 1.0)  music(mood)  update(listener, delta)  set_volume(linear)
```

| Source | Noms |
|---|---|
| Joueur | `step_grass` `step_stone` `step_water` `jump` `land` `dash` `slide` `climb` `grapple_fire` `grapple_hit` `glide` `reload` `dry_fire` `melee` `parry` `hurt` `faint` `ability_a` `ability_e` `ultimate` `ultimate_ready` `potion` |
| Armes | `shot_shotgun` `shot_carbine` `shot_rifle` `shot_bow` `shot_cannon` `shot_frost` `shot_revolver` `hit_flesh` `hit_weak` `hit_hard` `explosion` |
| Monstres | `beast_step` `beast_roar` `beast_bite` `beast_swipe` `beast_charge` `beast_slam` `shockwave` `roots` `pollen` `crystal_shot` `crystal_shatter` `part_break` `tail_sever` `beast_flinch` `beast_topple` `beast_die` `beast_snore` `splash` `wing_flap` `dive_screech` `burrow` `erupt` `critter_chirp` `critter_die` |
| Jeu | `ui_move` `ui_select` `ui_back` `quest_start` `quest_clear` `quest_fail` `carve` `gather` `relic` `vista` `forge` `rest` `chest` `notify` |
| Pays | `talk` `thunder` `evening_chime` `grande_cloche` `cloche_loin` `bell_hum` `fauna_deer` `fauna_heron` `fauna_sheep` `fauna_gull` `fauna_fox` `fauna_boar` `fauna_flock` |

Un nom inconnu est ignoré sans erreur. Musiques : `camp`, `explore`, `combat`, `victory`.

Les fonds suivent seuls la région, l'heure, la pluie, le toit au-dessus de la tête et la brume ; la musique choisit son thème
selon le lieu et laisse au moins 65 s de silence entre deux morceaux d'exploration. Contrôle : `audio_check.gd` (15 s).

## Contrôles

À lancer depuis `outputs/VesperGodot` ; tous écrivent `PASS` ou `FAIL`.

| Commande (`--headless --path . …`) | Vérifie |
|---|---|
| `--fixed-fps 60 -s res://friches/loop_check.gd -- hunt \| land \| village shot=x after=99999` | La partie entière : chasse, dépeçage, forge ; carte, voyages, évanouissement ; requêtes, repas, repos |
| `--fixed-fps 120 -s res://friches/player_check.gd -- move \| city \| rules \| "fight 0 1 2"` | Déplacements, parcours, règles, techniques des classes |
| `-s res://friches/beast_check.gd -- rules <id>` | Contrat des monstres, états, parades |
| `-s res://friches/world_check.gd -- part=nav \| city \| village` | Chemins, objets et panoramas accessibles |
| `-s res://friches/stream_check.gd -- case=ground \| nav \| roads` | Sol sans trou, navigation, routes praticables |

Jeu réel en image : `res://friches/friches.tscn -- play [at=x,z,cap] [quest=q0 near=16] [talk=mira] [menu=map] [hour=17]
[weather=pluie] [bare] shot=image.jpg after=5`.
