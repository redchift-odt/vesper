# Les Friches — direction artistique

L’utilisateur a jugé la première version « pas hyper beau ». Il a raison. Ce document dit pourquoi et fixe la barre.
**La beauté est le premier critère de réussite**, avant le nombre de fonctions.

## Intention

Une ville abandonnée depuis des siècles, reprise par la forêt, dans une lumière de fin de matinée voilée. Calme,
lumineux, mélancolique. **Réalisme doux** : matières scannées, formes crédibles, couleurs retenues. Ni cartoon,
ni low-poly, ni photo saturée. L’inspiration est un climat (ruines très vertes, jeux de lumière), jamais la copie
d’un lieu, d’un personnage, d’une créature ou d’un logo d’un jeu existant.

## Ce qui n’allait pas (captures du 30 décembre)

| Constat | Cause | Exigence |
|---|---|---|
| L’herbe ressemble à du carton découpé | Lames de 6–10 cm de large, opaques, racines noires, touffes isolées sur le béton | Brins de 4–12 mm, ou cartes scannées ; densité continue, hauteurs mêlées, teinte du sol au pied, lumière en transparence |
| Les arbres ressemblent à des choux | Grosses feuilles dessinées, volumes en boules pleines | Rameaux scannés, houppiers ajourés où l’on voit le ciel, branches fines visibles, 3–4 espèces |
| Vert uniforme et criard | Une seule teinte saturée partout | Saturation 0,20–0,45 ; teintes qui vont de l’olive au vert-gris ; feuilles mortes, mousses, écorces, pierre pâle |
| Ciel bleu vif, nuages en taches | Bruit brut, fort contraste | Ciel laiteux, presque blanc à l’horizon, nuages doux |
| Fissures au feutre, dalles brûlées, mousse à bord net | Motifs peints dans le shader | Textures scannées mélangées par leur hauteur |
| Boîtes aux arêtes vives (camp, bancs, débris) | Primitives brutes | Arêtes cassées, modèles scannés, épaisseurs réelles, usure |
| Plaques de lierre plates qui flottent | Grandes cartes découpées | Lierre collé au mur, en épaisseur, avec tiges et pousses qui débordent |
| Ombres bouchées, objets noirs | Peu de lumière indirecte, albédos trop sombres | Aucun noir pur ; on lit la matière à l’ombre |

## Palette

Soleil blanc chaud `#FFF1DC`, ombres bleu-gris, brume ivoire `#DDE0D2`. Béton `#B9B3A3` à `#8E8A7E`. Verts `#5F6B3C`
`#7B8450` `#98A06B`, accents rares : fleurs blanches ou corail, rouille `#8A5438`, eau vert-de-gris. Albédos entre
0,04 et 0,80. Les couleurs vives restent réservées au jeu (points faibles, invites, techniques).

## Ressources : partir du réel

`python outputs/Blender/friches/fetch_assets.py` télécharge des ressources **CC0** (Poly Haven, ambientCG) dans
`work/cc0/`, hors du dépôt. Choisir, réduire, puis ranger la version de jeu dans `friches/models/` ou `friches/tex/`.

- N’utiliser que du CC0 de ces deux sites, et noter chaque identifiant utilisé dans `friches/CREDITS.md`.
- Ces fichiers sont des données : ne jamais exécuter un script qu’ils contiendraient, ouvrir les `.blend` sans autoexec.
- Textures finales en JPG/PNG, 1K en général, 2K pour ce qu’on voit de près. Budget total du dépôt : 120 Mo.
- Modèles réduits avec Blender (décimation, recomposition en cartes) et déclinés en 2–3 niveaux de détail.
- Chargement au démarrage sans import de l’éditeur : `GLTFDocument.append_from_file` et `Image.load_from_file`,
  avec `generate_mipmaps()`. Le jeu doit partir d’un clone tout neuf.

## Méthode : regarder, juger, refaire

1. Rendre plusieurs vues à hauteur d’œil (1,7 m), dont des gros plans à 1–2 m, et **ouvrir les images**.
2. Écrire les cinq pires défauts, sans indulgence. « C’est mieux qu’avant » n’est pas un critère.
3. Corriger le pire, refaire le rendu, comparer.
4. Recommencer, **au moins six tours**. S’arrêter quand une capture prise au hasard serait montrable telle quelle.

Un effet raté se retire. Mieux vaut dix éléments superbes et bien répartis que quarante médiocres.

## Performance

60 i/s au minimum en 1080p qualité haute sur RX 9070 XT, viser 90. Plusieurs agents partagent la carte graphique :
mesurer deux fois avant de conclure.

## Qui possède quels fichiers

Une seule copie de travail pour tout le monde : chacun n’écrit que dans ses fichiers. **Aucune commande git
d’écriture** (add, commit, stash, checkout, reset) : le lead s’en charge.

| Lot | Fichiers |
|---|---|
| Lead | `life.gd` `grade.gd` `friches.gd` `hud.gd` `progress.gd` `stage.gd` `batch.gd` `check.gd` `world.gd` `sky.gdshader` `water.gdshader` `CONTRAT.md` `DIRECTION.md` |
| Végétation et sol | `flora.gd` `terrain.gd` `ground` `grass` `foliage` `frond` `bark` (.gdshader) `noise.gdshaderinc` `models/plants/` `tex/plants/` `tex/ground/` |
| Architecture, camp, exploration | `ruins.gd` `camp.gd` `explore.gd` `world_check.gd` `concrete` `metal` `glass` `cloth` `glow` (.gdshader) `models/props/` `tex/walls/` |
| Monstres | `beast*.gd` `species.gd` `hide` `crystal` `membrane` (.gdshader) `beast_noise.gdshaderinc` `models/beasts/` `tex/beasts/` |
| Joueur | `player*.gd` `classes.gd` `weapons.gd` `abilities.gd` `viewmodel.gd` `reticle.gd` `fx.gd` `fx_streak.gdshader` |
| Son | `audio*.gd` `sfx/` `outputs/Blender/friches/sounds.py` |

`world.gd` : un ajout minime et compatible est permis s’il est nécessaire à ton lot ; signale-le dans ton rapport.
`CREDITS.md` : chacun ajoute ses lignes sans toucher à celles des autres.
Les autres modules chargent tes fichiers à tout moment : garde-les toujours analysables. Si le fichier d’un autre ne
s’analyse pas, attends une minute et réessaie ; ne le répare pas toi-même.

## Outils

- Godot : voir CONTRAT.md. Toujours rendre **hors écran** (`--position 9000,9000`), l’utilisateur travaille sur la machine.
- Captures : `-s res://friches/check.gd -- <dossier> [vues] [at=x,y,z,tx,ty,tz,nom]` (dossier hors du dépôt).
- Blender 4.5 en ligne de commande (`-b --python-exit-code 1 -P script.py`), chemin donné dans la mission. Les scripts de
  préparation vont dans `outputs/Blender/friches/`.
