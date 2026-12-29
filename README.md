# Navigation d'un robot dans un environnement dynamique

Projet Master 1 — algorithmique avancée (thème 2). Grille 100×100, robot,
destination, obstacles fixes ou aléatoires, chemin tracé par une ligne et
recalculé quand un obstacle le bloque. Anytime (recherche anytime à poids
décroissants) est l'algorithme par défaut de la stratégie hybride B+A ; A*
reste au menu comme référence, avec BFS, Dijkstra et Greedy. Un obstacle
apparu sur le chemin tente d'abord une réparation locale bornée avant le
repli sur un calcul global.

## Prérequis

- Python 3 (testé avec Python 3.14).
- Tkinter, inclus dans Python mais parfois séparé sous Linux.

Fedora :

```fish
sudo dnf install python3-tkinter
```

Debian/Ubuntu : `sudo apt install python3-tk`.

Aucune dépendance externe (pas de pip).

## Lancement

```fish
python3 main.py
```

## Tests

```fish
python3 tests/run_all.py
```

Tous les fichiers `tests/test_*.py` sont exécutés dans un sous-processus ; le
script affiche les tests passés par fichier, le total, et retourne 1 en cas
d'échec. Le total attendu est d'au moins 142 tests.

## Fenêtre

La fenêtre est redimensionnable et maximisable (minimum 640×480). La zone de
grille occupe tout l'espace disponible, garde des cases carrées, centrées et de
taille entière (plancher 4 px). La barre latérale fait 220 px de large et
défile verticalement si les contrôles ne tiennent pas en hauteur. Sous 14 px par
case, les symboles sont masqués ; les couleurs du robot, du départ et de
l'arrivée restent visibles.

## Benchmark

```fish
python3 benchmark.py
```

Sans Tk : tailles, densités, graine et nombre de grilles sont paramétrables
(`python3 benchmark.py --help`). Écrit `benchmark.csv` (ignoré par git) et
`audit/RESULTATS.md`. Durée typique : environ 75 s.

Pour comparer A* et Anytime à des budgets donnés (100×100 et 200×200, densités
10, 20, 30 %, 20 grilles, graine 20261115) :

```fish
python3 benchmark.py --limits 1,2,5,20,100
```

Écrit `audit/RESULTATS_ANYTIME.md` (part de chemins complets, ratio
longueur/optimale, temps moyen, passes terminées) sans toucher à
`audit/RESULTATS.md`. Sans `--limits`, le benchmark classique reste inchangé.

Pour comparer la réparation locale et le repli A* global (100×100 et 200×200,
densités 10/20/30 %, 20 grilles par cas, tailles d'obstacle 1 à 5, graine
20261115) :

```fish
python3 benchmark_replan.py
```

Écrit `audit/RESULTATS_REPARATION.md` (part des cas réparés localement,
replis globaux, expansions locales contre A* global, temps moyen, ratio de
longueur à l'optimal en moyenne et au maximum) sans toucher aux autres
fichiers de résultats.

Pour comparer la stratégie hybride B+A en simulation complète (100×100,
densités 10 et 20 %, 20 grilles par cas, obstacles carrés de taille 2, 2 cases
par tick, 800 pas maximum, budgets 2 et 100 ms, configurations A* sans
réparation, A* avec réparation locale, Anytime avec réparation locale) :

```fish
python3 benchmark_strategie.py
```

Écrit `audit/RESULTATS_STRATEGIE.md` (arrivées, pas, replanifications, part
réparée localement, temps de calcul cumulé, arrêts sans chemin ou temps
insuffisant, ratio longueur parcourue / optimale initiale).

## Structure

- `main.py` : point d'entrée, crée la fenêtre Tk et lance la boucle.
- `config.py` : constantes de grille, états de case, palette, géométrie redimensionnable (`fit_cells`, conversions pixel/case).
- `model.py` : grille et voisins, sans Tk.
- `pathfinding.py` : heuristique de Manhattan et A* borné dans le temps (inchangé).
- `anytime.py` : recherche initiale anytime (passes d'A* pondéré, échéance partagée, détail des passes).
- `algorithms.py` : BFS, Dijkstra, Greedy, A*, Anytime et registre `RUNNERS` (défaut Anytime, A* référence).
- `simulation.py` : décisions pures du robot (chemins, obstacles, messages, `repair_path` de réparation locale, `repair_status_message`).
- `strategy.py` : boucle de simulation complète sans Tk (`simulate_loop`), partagée par le test de robustesse et `benchmark_strategie.py`.
- `scenario.py` : lecture et validation du format JSON de scénario.
- `ui.py` : fenêtre redimensionnable, barre latérale défilante, canvas, boutons, case « Réparation locale » cochée par défaut, métrique « Méthode » (réparation locale / recalcul global / `-`), dessin, animation, replanification.
- `benchmark.py` : mesures comparatives en ligne de commande (`--limits` pour A* / Anytime).
- `benchmark_replan.py` : mesures de la réparation locale et du repli A* global.
- `benchmark_strategie.py` : simulation complète de la stratégie B+A (trois configurations A*/Anytime avec ou sans réparation).
- `scenarios/` : quatre scénarios de soutenance (`*.json`), dont `n4_hybride.json` pour la stratégie B+A.
- `docs/STRATEGIE.md` : explication de la stratégie hybride B+A, résultats mesurés, limites, questions d'oral.
- `tests/` : tests sans Tk et lanceur `tests/run_all.py`.
- `audit/` : audit des constats, journal des lots, résultats des benchmarks (`RESULTATS*.md`).
- `DEMO.md` : déroulé de démonstration de 10 minutes.
- `ORAL.md` : explications, questions probables, décisions à justifier.

## Scénarios

Boutons « Charger… » et « Sauvegarder… » dans le panneau de droite. Quatre
fichiers prêts :

- `scenarios/n1_mur_fixe.json` : N1, mur fixe.
- `scenarios/n2_aleatoire_graine.json` : N2, obstacles aléatoires reproductibles (graine).
- `scenarios/n3_dense_limite_courte.json` : N3, grille dense et limite de calcul courte.
- `scenarios/n4_hybride.json` : N4, stratégie B+A (100×100, 15,25 % d'obstacles initiaux, graine 20261203, aléatoire actif, Anytime, limite 1 ms).

Les dimensions du scénario doivent correspondre à la grille affichée (100×100).

## Recalcul dynamique

Un obstacle posé sur le chemin l'invalide à l'arrêt et déclenche un recalcul
pendant l'animation. Depuis F-033, **chaque tick qui libère au moins une case
recalcule** dès qu'un chemin courant existe : un mur percé peut raccourcir un
détour sans toucher les voisins du chemin. Un seul recalcul a lieu par tick,
même si plusieurs cases changent. Mesure sur 100×100, 200 ticks, graine
20261114 : 2 recalculs (1,93–2,19 ms) avant, 100 recalculs (47,54–52,64 ms)
après, soit environ 0,5 ms par recalcul.

## Réparation locale (stratégie hybride B+A, partie A)

Quand un obstacle apparaît sur le chemin, `repair_path` prend la dernière
case libre avant le premier blocage (ou le robot si la case suivante est
bloquée), puis cherche par BFS multi-cibles 4 directions, limité à
`REPAIR_MAX_EXPANSIONS = 400` nœuds, le plus court détour vers une case libre
du chemin situé après le dernier blocage. Le détour retenu minimise préfixe
+ détour + suffixe. Il est accepté si sa longueur totale reste
`<= (1 + REPAIR_MARGIN) ×` l'ancien chemin restant, avec
`REPAIR_MARGIN = 0.10` ; sinon `refreshed_path` retombe sur la recherche
globale avec la relance F-034 inchangée. Un chemin partiel, vide, une arrivée
bloquée ou l'absence de recollement ne tentent pas de réparation. Les
disparitions d'obstacles restent en recalcul global (F-033), et les obstacles
qui apparaissent sur un chemin encore praticable ne changent rien.

Garantie : quand un obstacle apparaît, l'ancien chemin optimal est une borne
basse du nouvel optimal (on retire des cases libres). Accepter à 1,10 ×
l'ancien borne donc le chemin réparé à 1,10 × le nouvel optimal. Si l'ancien
chemin venait de l'anytime avec une borne `w`, la garantie devient
`1,10 × w ×` optimal. La marge de 10 % accepte les petits détours locaux
(quelques pas de plus) tout en rejetant les détours beaucoup plus longs, que
le repli A* résout de façon optimale.

Dans l'interface, la case « Réparation locale » est cochée par défaut (et
remise à coché par « Réinitialiser tout ») ; elle est transmise à tous les
appels à `refreshed_path`. La métrique « Méthode » affiche « réparation
locale », « recalcul global » ou « - », et le message d'état reprend
`repair_status_message` (nombre de nœuds) sans popup. Voir
`docs/STRATEGIE.md` pour l'explication complète et `audit/RESULTATS_STRATEGIE.md`
pour les mesures de la simulation complète.

## Recherche anytime

`Anytime` enchaîne des passes d'A* pondéré `f = g + w*h` avec les poids
décroissants `ANYTIME_WEIGHTS = (3.0, 2.0, 1.5, 1.0)` jusqu'à l'A* exact
(`w = 1`). Une passe de poids `w` garantit une longueur au plus `w ×` la
longueur optimale ; le détail renvoie la borne du chemin retenu et chaque
passe (poids, longueur, nœuds, durée). Une seule échéance est partagée par
toutes les passes : si une passe ultérieure est coupée, le meilleur chemin
complet déjà obtenu est retourné avec `temps_dépassé = False`. Si la première
passe est coupée avant tout chemin complet, le comportement reste celui d'A*
(chemin partiel, `temps_dépassé = True`) pour que la relance F-034 continue de
fonctionner. L'arrêt est immédiat si `w = 1` termine ou si la longueur égale
la distance de Manhattan. Les nœuds explorés sont la somme des passes.

## Limite de temps

Le calcul est borné, 100 ms par défaut, réglable de 0 à 1000 ms par le
curseur « Limite de calcul ». La borne est vérifiée tous les 256 nœuds : elle
n'est donc pas stricte à la milliseconde, et un dépassement peut coûter
quelques expansions supplémentaires. En cas de dépassement, l'interface
affiche « Temps de calcul dépassé » et trace le meilleur chemin partiel connu ;
le robot replanifie au pas suivant. Le benchmark utilise volontairement une
limite beaucoup plus haute pour mesurer les temps réels.

Depuis F-034, un dépassement qui ne laisse **aucun** chemin (poche d'un mur en
U) relance la recherche avec une limite doublée : plancher 10 ms pour qu'une
limite de 0 ms progresse, plafond 2000 ms pour borner la boucle. L'interface
affiche « Limite élargie à X ms » ; si le plafond est atteint sans chemin,
« Temps de calcul insuffisant ». Un chemin partiel non vide n'est jamais
relancé. L'indicateur « temps dépassé » décrit le dernier essai.
