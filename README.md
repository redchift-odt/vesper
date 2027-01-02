# Vesper · Titans

## les friches TESST

Ouvrez **les friches TESST.cmd**. À l’écran titre, appuyez sur **Entrée** pour choisir parmi les six personnages des Friches. Sélectionnez un portrait à la souris ou avec les flèches, puis cliquez sur **Jouer avec** ou appuyez sur **Entrée**. **Échap** revient au titre sans modifier votre choix enregistré. Le râtelier reste disponible au village.

En chasse, les grandes bêtes visibles à moins de 100 mètres affichent leur nom, une jauge de vie et le pourcentage de PV restants. La jauge devient rouge en cas de rage ou sous le seuil de 25 % de vie.


![Vêpres au Refuge](outputs/Friches-Refuge.jpg)

| | | |
|---|---|---|
| ![Le Berce-Colline](outputs/Friches-Berce-Colline.jpg) | ![L’Arbre-mère](outputs/Friches-Arbre-mere.jpg) | ![La Couronne-Ronce](outputs/Friches-Couronne-Ronce.jpg) |
| ![Le Refuge à l’aube](outputs/Friches-Aube.jpg) | ![La Grande Cloche](outputs/Friches-Grande-Cloche.jpg) | ![Vêpre, la chouette](outputs/Friches-Vepre.jpg) |

Une chasse aux grands monstres en vue subjective, dans une vallée de deux kilomètres sur deux que la végétation a reprise. Ouvrez **Les Friches.cmd** à la racine : le script installe Godot au premier lancement si nécessaire. Le jeu commence au **Refuge**, village de chouettes sur un canal, et n’a pas besoin des autres modes. À l’écran titre, **N** recommence une partie sans effacer l’ancienne ; **F7** change la qualité graphique.

Le tout premier lancement prépare les images pour la carte graphique (une demi-minute à deux minutes, une seule fois, environ 300 Mo gardés dans le dossier de données du jeu), puis le jeu choisit seul la qualité qui convient à la machine. En 1080p : **Haute** occupe environ 3 Go de mémoire vidéo et peut demander jusqu’à 9 Go de mémoire vive, **Équilibrée** 2 et 4 Go, **Rapide** un peu moins de 2 et 4 Go. **Échap** donne aussi la netteté de l’image, à baisser si le jeu peine.

- **Chasser** : le tableau du village propose les grandes chasses, puis des contrats qui changent chaque matin. Chaque bête se blesse, s’énerve, fuit et dort ; ses parties cassées donnent les matières des talismans et des armes.
- **Observer** : cerfs, moutons, sangliers, renards, hérons et goélands vivent leur vie ; deux grandes bêtes qui se croisent se disputent le terrain.
- **Explorer** : 38 lieux, du haut fourneau à l’Arbre-mère. Tout se grimpe ou s’accroche au grappin, le planeur traverse la vallée, l’heure et le temps changent.
- **Vivre au Refuge** : services à rendre, cuisine, forge, herbiers, bibliothèque, nuits à l’auberge.

| Commande (AZERTY) | |
|---|---|
| ZQSD, souris, Espace, Maj, C | Marcher, regarder, sauter et planer (Espace maintenu), esquiver, glisser |
| Clic gauche, clic droit, R | Tirer, viser, recharger |
| A, E, F | Techniques, puis ultime ou interaction |
| G, V, X | Grappin, coup de crosse, parade |
| Molette, 1 à 4 | Objets |
| Tab, N, L, P, Échap | Carte, carnet, poissons, mode photo, pause |
| B | Siffler la chouette, puis la caresser |

### Les ajouts

Chaque activité de la vallée est indépendante. Pour en retirer une, ôter son nom de la liste `LIST` dans [plus.gd](outputs/VesperGodot/friches/plus.gd).

| Nom | Ce que c’est |
|---|---|
| `photo` | Mode photo (P) : œil libre, heure, ciel, flou, cadres ; les bêtes photographiées entrent au carnet |
| `carnet` | Le carnet de Colombe (N) : douze aquarelles dont il faut retrouver le point de vue, et tout ce qui reste à trouver |
| `vent` | Dix-huit airs montants pour le planeur et sept courses d’anneaux |
| `rencontres` | Étoiles tombées, follets et colis en parachute, au hasard des chemins |
| `echos` | La nuit, quatorze moments du dernier dimanche des gens d’avant |
| `arrivee` | La première partie commence en planeur, au-dessus de l’embouchure |
| `suites` | Deux services de plus par habitant du Refuge, et des remarques sur ce que vous venez de vivre |
| `hameaux` | Dix hameaux en ruine au bord des routes, un viaduc, des épaves, et dix lettres à porter |
| `pistes` | La piste de la bête chassée : empreintes, troncs blessés, mues, gîtes, pollen doré, et ses secrets à apprendre |
| `peche` | La pêche : cinq eaux, quatorze poissons, un carnet de planches peintes |
| `colosse` | Le Berce-Colline : une colline qui marche avec une gare sur le dos, fait le tour de la vallée en deux jours, et qu’on peut gravir |
| `chouette` | Vêpre, une chouette qui vous suit, regarde vers les secrets, harcèle les grandes bêtes et vient au poing (B) |
| `logis` | Votre péniche au Refuge, qui se remplit de vos trophées, de vos images et des cadeaux des voisins |
| `colporteur` | Ulysse, sa charrette et son âne, chaque jour sur une autre route |
| `essor` | Le Refuge s’embellit en huit étapes, à mesure que vous chassez et rendez service |

### Modifier Les Friches

Le code est dans [outputs/VesperGodot/friches](outputs/VesperGodot/friches), les générateurs Blender et sonores dans [outputs/Blender/friches](outputs/Blender/friches). [DIRECTION.md](outputs/VesperGodot/friches/DIRECTION.md) dit ce que le jeu doit être, [CARTE.md](outputs/VesperGodot/friches/CARTE.md) décrit la vallée et [CONTRAT.md](outputs/VesperGodot/friches/CONTRAT.md) les liens entre les scripts. Les textures et les enregistrements réutilisés sont sous licence CC0 : voir [CREDITS.md](outputs/VesperGodot/friches/CREDITS.md) et [CREDITS_SON.md](outputs/VesperGodot/friches/sfx/CREDITS_SON.md).

## Lancer la campagne sous Windows

Ouvrez **Campagne.cmd** à la racine du projet. Au premier lancement, le script installe Godot si nécessaire. La campagne commence dans **Les Serres** et traverse cinq quartiers avec quinze boss.

## Le Refuge et le carnet de chasse

![Les quais du Refuge](refuge-quais.jpg)

À l’écran titre, choisissez **Shop · Le Refuge** pour visiter le village. La touche **M** affiche le [plan des quais](refuge-plan.jpg). Cliquez sur une adresse pour la suivre, utilisez **E** pour parler aux passants et **F** pour interagir. Dans le canal, maintenez **Espace** en avançant vers une berge pour sortir de l’eau.

**N** ouvre le [carnet de chasse](chasse-inspection.jpg). **I** révèle les parties fragiles des 15 colosses. Deux composants d’une même espèce permettent de forger son talisman avec **F**.

### Modifier le jeu

Téléchargez et décompressez [la branche principale](https://github.com/redchift-odt/vesper/archive/refs/heads/main.zip) ou créez un fork pour proposer vos changements. Importez [project.godot](outputs/VesperGodot/project.godot) dans Godot 4.8. Les sources du village se trouvent dans [haven.gd](outputs/VesperGodot/haven.gd), [refuge.gd](outputs/VesperGodot/refuge.gd) et [river.gd](outputs/VesperGodot/river.gd).

## The Company

![Sélection des dix héros](outputs/Company.jpg)

Sélectionner un portrait ou utiliser les touches 1 à 0. Sur AZERTY, A et E déclenchent les techniques. F active l’ultime une fois la jauge pleine. B ouvre la boutique et les spécialisations.

| Héros | Arme | Techniques | Ultime |
|---|---|---|---|
| Rook | Breakwater | Onde de choc, absorption | Attirer les adversaires, charger puis faire détoner la zone avec F |
| Wisp | Carabine | Éclairs en chaîne, siphon de marques | Tir accéléré et trois traversées avec F |
| Vicar | Fusil de précision | Marquage, sanctuaire | Désigner trois frappes avec F |
| Rivet | Riveteuse | Tourelle autonome, mine magnétique | Déployer une batterie mobile autour d’un point |
| Veil | Pistolet silencieux | Leurre, retour de trois secondes | Suspendre les combattants et les tirs adverses dans un dôme |
| Briar | Arbalète | Ronces, ponction des cibles prises | Faire pousser un bosquet qui immobilise et soigne |
| Cinder | Canon à fusées | Bombe incendiaire, saut à impact | Propager un front de flammes |
| Rime | Fusil polaire | Mur pare-balles, esquive glacée | Geler une zone et briser la glace au tir |
| Tempo | Revolver | Satellites, accélération | Faire graviter trois lunes qui bombardent les ennemis |
| Sable | Fusil de service | Éclaireur, étendard de soin | Faire avancer quatre soldats lourds sous une aura de soutien |

Les scripts Blender Armory.py et Patrol.py emploient Workshop.py pour générer les armes et les patrouilles. Les modèles livrés intègrent aussi une passe d’occlusion calculée avec BakeAO.py. Les portraits sont dans cast.png.

## Verdant Hollow

![Le lac et les ruines](outputs/Grove-Lake.jpg)

Ouvrir **Verdant Hollow.cmd** pour démarrer sur la carte végétale, ou **Jouer.cmd** pour la ville. Dans la sélection de héros, Tab change de carte. En partie, Échap puis M permet de revenir à la sélection. Les records sont séparés par carte, héros et difficulté.

- G lance un grappin sur une surface solide à moins de 36 m. Maj permet de rompre la traction par une esquive.
- X pare les projectiles pendant 0,38 s. Viser un adversaire pour lui renvoyer les dégâts. Une parade réussie donne deux tirs chargés.
- R recharge. Appuyer à nouveau sur R dans la zone verte donne trois obus explosifs à Rook, six tirs en chaîne à Wisp ou deux tirs perforants à Vicar.
- Deux éliminations en moins de quatre secondes rendent l’esquive disponible et donnent au moins un tir chargé.
- Dans Verdant Hollow, traverser les anneaux dorés pour rejoindre les quartiers éloignés. Au sud-ouest, rester sept secondes dans le cercle du lac et esquiver les projectiles. La bénédiction octroie 85 PV, soigne, remplit l’ultime et charge la première balle de chaque rechargement normal jusqu’à la fin de la partie. Le lac est traversable à pied.
- Les reflets planaires et la brume volumétrique nécessitent le mode Détail. Échap puis F7 change de mode.

Le modèle des arbres et son générateur Elder.py se trouvent dans outputs/Blender.

## After Rain

![Broadway après la pluie](outputs/Broadway.jpg)

Lancer **Jouer.cmd** pour cette version locale. Le lien de téléchargement 6.0 ci-dessous correspond à la version précédente.

Chaque ennemi que vous éliminez personnellement donne +2 % de dégâts pour la partie, jusqu’à +30 %. Le bonus se cumule avec le rang et survit à la mort. Les bâtiments et les éliminations alliées ne comptent pas. La cinquième élimination rapporte 250 pièces supplémentaires.

Suivez la flèche vers Crucible, battez Kiln et tenez le cercle deux secondes pour désactiver le blindage pendant 52 secondes. Capturer aussi Meridian rapporte 500 pièces supplémentaires une fois par partie, dans les deux ordres. Vous pouvez également escorter vos sentinelles. Brisez la flèche ennemie puis détruisez le cœur à moins de 18 m.

Le mode Détail active les reflets et le halo lumineux. Échap puis F7 permet de basculer en mode rapide.

## Version d’origine · Gouache 6.0

FPS solo en vue subjective sous Godot 4.8. Trois héros, deux quartiers à capturer, une voie centrale, une boutique et des vagues d’adversaires.

![Combat sur Lantern Row](outputs/Chain-Arc.jpg)

## Jouer sur Windows x64

**Version prête à jouer** — [Télécharger Vesper-Windows.zip](https://github.com/redchift-odt/vesper/releases/download/v6.0.0/Vesper-Windows.zip) depuis le compte autorisé, extraire toute l’archive et ouvrir **Play Vesper.cmd**.

**Depuis un clone** — ouvrir **Jouer.cmd** à la racine. Le moteur est inclus dans [work/gd.zip](work/gd.zip). Si PowerShell bloque le script de préparation, extraire manuellement les deux exécutables de cette archive dans le dossier `outputs/Godot`, puis lancer [Play Vesper.cmd](outputs/Play%20Vesper.cmd). Le jeu fonctionne hors ligne.

Sur AZERTY, utiliser ZQSD pour se déplacer, le clic gauche pour tirer, le clic droit pour viser, Espace pour sauter ou franchir, Maj pour esquiver et C pour glisser. A, E et F activent les capacités. B ouvre la boutique. Échap ouvre les réglages.

- [Guide de jeu en français](outputs/Guide%20FR.txt)
- [Index des assets, du code et des outils](ASSETS.md)
- [Version Windows et empreintes de contrôle](https://github.com/redchift-odt/vesper/releases/tag/v6.0.0)

## Éditer

Après l’extraction de Godot, lancer [Edit Vesper.cmd](outputs/Edit%20Vesper.cmd) ou importer [project.godot](outputs/VesperGodot/project.godot) dans Godot 4.8. Lancer F5 pour construire la scène complète à l’exécution.

| Répertoire | Contenu |
|---|---|
| [outputs/VesperGodot](outputs/VesperGodot) | Scène, code, tests, shaders, images, sons et décors |
| [outputs/Blender](outputs/Blender) | 22 sources Blender, utilitaire de précalcul des ombres |
| [outputs/VesperGodot/models](outputs/VesperGodot/models) | 22 modèles GLB prêts pour le moteur |
| [outputs/VesperGodot/surfaces](outputs/VesperGodot/surfaces) | Textures et [crédits](outputs/VesperGodot/surfaces/Credits.txt) |
| [work](work) | Scripts historiques, modèles avant occlusion, prototypes et captures de contrôle |

Les scripts historiques peuvent réécrire les versions actuelles. Utiliser une branche de travail ou une copie pour les essais. Les fichiers de profil, caches et installations locales de développement restent hors dépôt.

## Outils et crédits

- [Godot 4.8 pour Windows](https://github.com/godotengine/godot/releases/download/4.8-stable/Godot_v4.8-stable_win64.exe.zip) · [Licence MIT](outputs/Godot/LICENSE.txt)
- [Blender 4.5 LTS](https://www.blender.org/) pour les fichiers source.
- Python 3.11 avec `numpy==2.4.6` et `embreex==4.4.0.post1` pour recalculer les ombres, opération facultative.
- [Poly Haven](https://polyhaven.com/license) pour les surfaces CC0 et [Three.js](work/license.txt) pour les anciens prototypes web.

![Oracle](outputs/Oracle.jpg)
