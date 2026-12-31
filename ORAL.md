# Préparation orale — architecture, questions, modifications

Ce document sert à expliquer chaque module en 10 lignes, à répondre aux
questions probables et à exécuter trois modifications demandées en direct.
Les numéros de fonctions sont ceux du code actuel.

## `config.py` — constantes partagées

1. Ne contient aucune logique et n'importe pas tkinter : tout module peut le
   lire.
2. `ROWS, COLS = 100, 100` fixe la grille par défaut ; `START_CELL` et
   `END_CELL` fixent les extrémités initiales.
3. `TIME_LIMIT_MS = 100` est la borne par défaut de la recherche ;
   `REPAIR_MARGIN = 0.10` et `REPAIR_MAX_EXPANSIONS = 400` bornent la
   réparation locale (LOT 16).
4. Les obstacles aléatoires ont une densité initiale de 10 %, deux cases
   modifiées par tick et une graine fixe `20261114`.
5. `RANDOM_TICK_MS = 300` sépare la cadence des obstacles de l'animation.
6. `MIN_CELL_SIZE`, `CANVAS_MAX_WIDTH`, `CANVAS_MAX_HEIGHT` et `cell_size`
   garantissent que la grille tient à l'écran.
7. Les états de case sont des entiers : `EMPTY`, `OBSTACLE`, `START`, `END`,
   `PATH`, `ROBOT`.
8. `PATH` reste défini pour compatibilité, mais l'interface ne l'écrit plus
   (un seul état de chemin, F-017).
9. La palette « Modern Dark » est centralisée ici, donc modifiable sans
   toucher au canvas.
10. Toutes les valeurs sont des constantes de module : une démonstration peut
    les changer avant de relancer l'application.

## `model.py` — structure de grille

1. Module pur : aucune dépendance à Tk ni à la recherche.
2. `create_grid()` construit `ROWS` lignes de `COLS` cases `EMPTY`.
3. `in_bounds(r, c, rows, cols)` reçoit les dimensions en paramètre : une
   grille de test 5×5 n'utilise pas les globales 100×100.
4. `neighbors(r, c)` retourne les quatre voisins orthogonaux, sans filtrage
   des bords.
5. Le filtrage des bords et des obstacles est fait par l'appelant
   (`pathfinding.run_astar`).
6. Les quatre directions sont le choix de base : pas de diagonale, donc pas
   de coin coupé.
7. Le coût d'un pas est implicitement 1 ; il n'y a pas de poids de terrain.
8. La grille est une liste de listes : accès `grid[r][c]` en O(1), parcours
   complet en O(rows × cols).
9. Ce module est volontairement minuscule : il isole la convention
   d'indexation `(ligne, colonne)`.
10. Toute extension de voisinage doit être faite ici, puis répercutée dans
    l'heuristique.

## `pathfinding.py` — A* borné

1. `heuristic(a, b)` calcule la distance de Manhattan, admissible et
   cohérente sur une grille à quatre directions et coût unitaire.
2. `run_astar(grid, start, end, time_limit_ms)` retourne
   `(chemin, durée_ms, nœuds_explorés, temps_dépassé)`.
3. Le tas contient `(f, -g, case)` : `f = g + h` ; à `f` égal, le plus grand
   `g` passe d'abord, donc l'exploration avance vers l'arrivée (F-030).
4. Une amélioration de `g` pousse une nouvelle entrée ; l'ancienne est
   ignorée au dépilement si sa clé `g` est obsolète.
5. `closed` empêche de développer deux fois la même case ; `explored_count`
   compte les nœuds uniques.
6. `came_from` permet de reconstruire le chemin ; le départ est exclu et
   l'arrivée incluse.
7. L'horloge est lue tous les `TIMEOUT_CHECK_EVERY = 256` nœuds, pas à chaque
   expansion, pour amortir le coût de `perf_counter`.
8. À l'expiration, le chemin partiel mène au nœud exploré le plus proche de
   l'arrivée et le booléen `timed_out` vaut `True`.
9. Sans chemin, la fonction retourne `None` avec le booléen à `False` si la
   limite n'a pas été atteinte.
10. Aucun import Tk : le module est testable sur de grandes grilles en CLI.

## `algorithms.py` — méthodes comparables

1. Toutes les fonctions ont la même signature que `run_astar`, donc
   interchangeables dans l'interface et le benchmark.
2. `run_bfs` utilise une file `deque`, marque les cases à l'insertion et
   trouve le plus court chemin en nombre de pas.
3. `run_dijkstra` utilise un tas sur `g` ; sur un coût unitaire, il donne la
   même longueur que BFS et A*.
4. `run_greedy` utilise un tas sur `h` seule : plus rapide mais sans garantie
   d'optimalité.
5. Les quatre implémentations partagent le contrôle de temps tous les 256
   nœuds.
6. `RUNNERS` associe un nom affichable à une fonction ; `A*` délègue à
   `run_astar` et `Anytime` à `run_anytime`.
7. `runner_for(name)` lève `ValueError` pour un nom inconnu au lieu de
   retourner silencieusement un algorithme.
8. Anytime est l'algorithme par défaut (`DEFAULT_ALGORITHM = "Anytime"`,
   LOT 17) ; A* reste au menu comme référence.
9. Sur coût unitaire, BFS, Dijkstra et A* doivent trouver la même longueur ;
   Greedy peut être plus long.
10. Le registre évite de dupliquer le choix d'algorithme dans l'interface.

## `anytime.py` — recherche initiale anytime

1. Module sans import Tk ; l'horloge est injectable (`clock`) pour tester
   l'échéance avec une horloge factice.
2. `run_anytime` a la même signature de retour que `run_astar` :
   `(chemin, durée_ms, nœuds_explorés, temps_dépassé)`.
3. `run_anytime_detailed` ajoute `AnytimeDetails(weight, passes)` : borne de
   sous-optimalité du chemin retourné et liste des
   `Pass(weight, length, nodes, duration_ms)`.
4. Chaque passe est un A* pondéré : `f = g + w*h`, heuristique de Manhattan,
   closed set, tas `(f, -g, case)` comme A*.
5. Poids décroissants `ANYTIME_WEIGHTS = (3.0, 2.0, 1.5, 1.0)` : la première
   passe rapide donne vite un chemin complet, les suivantes raffinent jusqu'à
   l'A* exact (`w = 1`).
6. Borne : une passe de poids `w` renvoie une longueur `<= w ×` longueur
   optimale (heuristique admissible, `w >= 1`). Le chemin retourné est borné
   par le `weight` de sa passe, ou `1.0` s'il est prouvé optimal.
7. Une seule échéance est calculée une fois au début depuis `clock` et
   partagée par toutes les passes : le budget total reste `time_limit_ms`,
   pas `time_limit_ms × nombre de passes`. L'horloge est lue tous les
   `TIMEOUT_CHECK_EVERY = 256` nœuds, comme `run_astar`, ce qui amortit le
   coût de `perf_counter`.
8. Meilleur chemin complet conservé : si une passe ultérieure est coupée par
   l'échéance, on abandonne cette passe et on retourne le meilleur chemin
   complet avec `temps_dépassé = False`. Si la première passe est coupée avant
   tout chemin complet, on retourne un chemin partiel valide avec
   `temps_dépassé = True`, comme `run_astar`, pour que la relance F-034
   continue de fonctionner.
9. Arrêt anticipé dès qu'un chemin est prouvé optimal : passe `w = 1`
   terminée, ou longueur égale à la distance de Manhattan départ-arrivée.
   Passe qui épuise le tas sans chemin : `(None, durée, nœuds, False)`.
10. Les nœuds explorés sont la somme sur toutes les passes ; départ = arrivée
    donne le même résultat que `run_astar` ; `explored_out` optionnel reçoit
    les nœuds développés de toutes les passes (coloriage).

## `simulation.py` — décisions pures du robot

1. Module sans tkinter : il lit la grille mais ne la modifie jamais.
2. `is_free` et `path_is_clear` vérifient qu'une case ou tout un chemin reste
   praticable.
3. `next_free_step` retourne la prochaine case du chemin si elle est libre,
   sinon `None`.
4. `refreshed_path` renvoie le chemin encore valide sans recherche, sinon
   tente `repair_path` (option `repair=True`) puis recalcule avec la fonction
   passée en paramètre, relance F-034 comprise. `stats` optionnel reçoit
   `method` (`local`, `global`, `aucune`), `expansions`, `length`.
5. Son retour est un 6-tuple : chemin, durée, nœuds, timeout du dernier
   essai, `replanned`, dernière limite utilisée.
6. `path_matches` vérifie que le chemin part d'une case voisine du robot et
   finit sur l'arrivée.
7. `path_pixels` convertit cases et position du robot en coordonnées pixels :
   c'est la source de la ligne unique du canvas.
8. `path_distance` somme les distances euclidiennes depuis le robot ; sur
   quatre directions elle égale le nombre de pas.
9. `random_obstacle_changes` et `random_obstacle_field` tirent les obstacles
   via un `random.Random` fourni, donc une graine rejoue la même démo.
10. `freed_cells_need_replan` décide en O(1) : au moins une case libérée ET
    un chemin courant. `next_retry_limit`, `search_with_retry` et
    `limit_status` gèrent la relance après un timeout sans chemin (F-034).
11. `repair_path(grid, robot_pos, end, path, margin, max_expansions)` ne
    répare qu'un chemin complet contenant une case bloquée : ancrage sur la
    dernière case libre avant le premier blocage (ou le robot), BFS
    multi-cibles 4 directions limité à 400 nœuds vers les cases libres après
    le dernier blocage, minimisation préfixe + détour + suffixe. Le préfixe
    déjà parcouru et la case du robot sont interdits (sauf l'ancre), et le
    BFS s'arrête dès qu'aucun recollement ne peut plus être meilleur ou
    acceptable (LOT 16 bis). Retourne `(chemin ou None, expansions)` ; aucun
    état global.
12. Garantie et marge : un obstacle retire des cases libres, donc l'ancien
    chemin optimal est une borne basse du nouvel optimal ; accepter à
    `(1 + 0.10) ×` l'ancien borne le chemin réparé à `1,10 ×` optimal, et à
    `1,10 × w ×` optimal si l'ancien venait de l'anytime (borne `w`). La
    marge de 10 % accepte les petits détours et laisse les longs à A* global.
    Un chemin partiel, vide, une arrivée bloquée ou sans recollement ne sont
    pas réparés ; les disparitions restent en recalcul global (F-033).

## `ui.py` — interface Tk

1. `ModernPathfindingUI` possède toute la partie Tk : fenêtre, canvas,
   boutons, événements, animation.
2. La grille 100×100 est dessinée une fois dans `build_canvas` : un rectangle
   et un texte par case.
3. Le chemin est une seule ligne canvas, mise à jour par `coords()` dans
   `_update_path_line`.
4. `update_cell` ne redessine une case que si son état a changé.
5. Les modes « Obstacle », « Départ » et « Arrivée » passent par
   `modify_cell` ; le glisser ne dessine que des obstacles.
6. `move_robot_step` avance d'une case, restaure le drapeau au départ et
   replanifie si le chemin est devenu invalide.
7. Les métriques distinguent le temps de calcul et la latence du callback
   complet.
8. Les obstacles aléatoires utilisent une cadence `after` indépendante et
   `_after_obstacle_change` pour un seul recalcul par lot ; toute libération
   avec un chemin courant recalcule (F-033).
9. Les boutons « Charger… » et « Sauvegarder… » utilisent `filedialog`, le
   module `scenario.py` et `messagebox` en cas d'erreur.
10. `reset_grid` remet la grille, les positions, les métriques et la graine.
11. La fenêtre est redimensionnable (minimum 640×480) ; la zone de grille est
    extensible et la barre latérale fait 220 px avec un `ttk.Scrollbar`.
12. `<Configure>` est temporisé par un `after` annulable de 150 ms ; le canvas
    n'est reconstruit que si `(cell_size, offset_x, offset_y)` change.
13. `fit_cells` (dans `config.py`) calcule une taille de case entière et des
    marges de centrage ; `pixel_to_cell` et `path_pixels` appliquent le même
    décalage, donc clics, glisser, ligne et cases restent alignés.
14. Sous `SYMBOL_MIN_CELL_SIZE` (14 px), aucun texte n'est créé : le robot, le
    départ et l'arrivée restent identifiables par leur couleur.

## `main.py` — point d'entrée

1. Le fichier fait moins de vingt lignes et ne contient aucune logique
   métier.
2. `main()` crée `tk.Tk()`.
3. Il instancie `ModernPathfindingUI(root)`.
4. Il lance `root.mainloop()`.
5. Le bloc `if __name__ == "__main__"` permet `python3 main.py`.
6. L'import de `main` ne crée pas de fenêtre : les tests peuvent l'importer.
7. Toute la construction de l'interface reste dans `ui.py`.
8. Une erreur de lancement se voit immédiatement dans le terminal.
9. Le point d'entrée est indépendant des algorithmes et des scénarios.
10. Il peut être modifié pour changer le titre ou brancher un mode CLI, mais
    ce n'est pas nécessaire au projet.

## `benchmark.py` — mesures comparatives

1. CLI sans Tk, lançable par `python3 benchmark.py`.
2. `argparse` expose `--sizes`, `--densities`, `--grids`, `--seed`,
   `--time-limit-ms`, `--max-attempts`, `--csv`, `--md`, et depuis le
   LOT 15 `--limits` (budgets en ms) et `--anytime-md`.
3. Les valeurs par défaut sont 100×100, 200×200, 500×500 ; densités 10, 20,
   30 % ; 20 grilles utilisables par cas ; graine `20261115`.
4. `make_grid` dégage un carré 3×3 autour du départ et de l'arrivée.
5. Un BFS préalable vérifie qu'un chemin existe ; les grilles sans chemin
   sont exclues et comptées.
6. `run_case` mesure temps, longueur et nœuds pour les quatre algorithmes.
7. Les timeouts sont comptés séparément et exclus des moyennes de longueur.
8. Le CSV `benchmark.csv` est ignoré par git ; il sert au traitement local.
9. `audit/RESULTATS.md` est versionné et contient machine, processeur,
   Python, graine, moyennes et écarts-types.
10. Le benchmark utilise une limite haute (10 000 ms) pour mesurer, alors que
    l'interface garde 100 ms par défaut.
11. `--limits 1,2,5,20,100` compare A* et Anytime aux mêmes budgets sur
    100×100 et 200×200 (20 grilles, densités 10/20/30 %, graine 20261115) et
    écrit `audit/RESULTATS_ANYTIME.md` sans modifier `audit/RESULTATS.md`.
    Sans `--limits`, le benchmark classique reste inchangé.

## `benchmark_replan.py` — réparation locale contre repli global

1. CLI sans Tk, lançable par `python3 benchmark_replan.py`, graine fixe
   20261115.
2. Pour 100×100 et 200×200, densités 10/20/30 %, 20 grilles utilisables par
   cas et tailles d'obstacle 1 à 5 : calcule le chemin optimal BFS, pose un
   obstacle carré sur ce chemin (sans couvrir départ ni arrivée), puis compare
   `repair=True` et `repair=False` via `refreshed_path`.
3. Mesure la part des cas réparés localement, le nombre de replis globaux,
   les expansions locales contre celles d'A* global, le temps total autour de
   `refreshed_path`, et le ratio de longueur à l'optimal (moyenne et maximum).
4. Écrit `audit/RESULTATS_REPARATION.md` (machine, Python, date, graine,
   grilles exclues) sans toucher à `audit/RESULTATS.md` ni
   `audit/RESULTATS_ANYTIME.md`.
5. Résultats typiques : à faible densité et petit obstacle, la majorité des
   cas est réparée localement avec une moyenne d'expansions sous 400 (colonne
   ratio après/400, `-` sans cas local) contre environ 600–2000 pour A* global,
   avec un ratio maximal sous 1,10 ; en forte densité et gros obstacle, une
   partie retombe en global, notamment quand le détour exigerait de revenir
   dans le préfixe, ce qui borne la longueur.

## Décisions à justifier

### 1. Quatre directions plutôt que huit

Les quatre voisins orthogonaux gardent un coût de pas constant égal à 1, une
heuristique de Manhattan admissible et aucun passage en diagonale entre deux
obstacles. Le chemin est plus long qu'en 8 directions, mais il reste simple à
expliquer, à tester et à animer. Si le jury demande huit directions, il faut
ajouter les diagonales dans `model.neighbors`, passer à un coût √2 et à
l'heuristique octile ; sinon Manhattan surestime et A* peut devenir non
optimal. Il faut aussi décider de la règle des coins : autoriser ou non le
passage en diagonale entre deux cases bloquées (deux obstacles adjacents en
L). L'autoriser laisse le robot « couper » un coin, ce qui est irréaliste sur
un robot physique ; l'interdire exige une condition supplémentaire sur les
deux voisins orthogonaux, et rend le coût du chemin dépendant des obstacles.
Avec huit directions, le chemin emprunte des diagonales et sa longueur
géométrique diminue (au mieux d'un facteur √2 sur un trajet en diagonale
pure), mais la grille reste 4-connectée dans les tests d'oracle et de
caractérisation ; ce choix est donc documenté et non implémenté.

### 2. Heuristique de Manhattan

Sur une grille sans diagonale, `|dr| + |dc|` ne surestime jamais le nombre de
pas restants : elle est admissible, donc A* reste optimal. Elle est aussi
cohérente, ce qui rend le `closed` sûr. Elle coûte O(1). Avec des diagonales,
la bonne heuristique serait octile :
`max(dr, dc) + (√2 − 1) × min(dr, dc)`. Manhattan y resterait admissible si
le coût des diagonales était 2, mais elle serait alors très pessimiste et
explorerait beaucoup plus de nœuds ; avec un coût √2, elle surestime et perd
l'optimalité. C'est le seul point à changer si l'on passait à huit directions.

### 3. Recalcul à chaque disparition d'obstacle (F-033)

L'ancien seuil F-007 ne regardait que les voisins directs de la case libérée :
un mur percé près du robot avec un long détour n'était pas détecté, et le
chemin restait valide mais non optimal, contraire à N3. Décision d'équipe :
recalculer à chaque tick où au moins une case est libérée, tant qu'un chemin
courant existe. Le coût reste faible : sur 100×100, 200 ticks et 100 pas,
2 recalculs (1,93–2,19 ms) avant, 100 recalculs (47,54–52,64 ms) après, soit
environ 0,5 ms par recalcul. Un seul recalcul a lieu par tick, même si
plusieurs cases sont libérées et bloquées ; les règles « obstacle sur le
chemin » ne changent pas (invalidation à l'arrêt, recalcul en marche).

### 4. Limite de 100 ms

N3 exige un temps de calcul borné. 100 ms est la valeur par défaut, lue à
chaque calcul depuis le curseur (0 à 1000 ms). L'horloge est vérifiée tous
les 256 nœuds : la borne est souple, avec au plus 256 expansions de
dépassement. Le benchmark utilise volontairement 10 000 ms pour mesurer les
temps réels sans troncature ; l'interface, elle, privilégie la réactivité.

### 5. Chemin partiel au timeout

À l'expiration, la recherche ne renvoie pas une liste vide : elle renvoie le
chemin reconstruit vers le nœud exploré le plus proche de l'arrivée, avec
`timed_out=True`. L'interface peut ainsi tracer un début de trajet, afficher
« Temps de calcul dépassé » et laisser le robot replanifier au pas suivant,
au lieu de bloquer ou de faire disparaître toute information. Ce chemin
partiel est valide et contigu depuis le départ, mais il n'atteint pas
forcément l'arrivée.

### 6. Relance après un timeout sans chemin (F-034)

Un timeout qui ne laisse aucun chemin peut venir d'une poche, par exemple un
mur en U : le robot s'arrêtait sans progrès. Décision d'équipe : relancer la
recherche avec une limite plus large. La limite double à chaque essai, avec
un plancher de 10 ms (0 ms doublerait à l'infini) et un plafond de 2000 ms
(borne la boucle et la réactivité). Un chemin partiel non vide n'est jamais
relancé : il est utilisable et le robot replanifie au pas suivant. Quand la
limite a été élargie, le statut affiche « Limite élargie à X ms » ; si le
plafond est atteint sans chemin, « Temps de calcul insuffisant » et le robot
s'arrête. L'indicateur « temps dépassé » décrit le dernier essai.

### 7. Réparation locale et marge de 10 % (LOT 16)

Quand un obstacle apparaît sur le chemin, l'ancien chemin optimal est une
borne basse du nouvel optimal : retirer des cases libres ne peut que
raccourcir l'ensemble des chemins possibles. Accepter un détour jusqu'à
`1,10 ×` l'ancien chemin restant garantit donc une longueur `<= 1,10 ×` le
nouvel optimal ; si l'ancien venait de l'anytime avec la borne `w`, la
garantie se multiplie en `1,10 × w ×` optimal. La réparation est un BFS
multi-cibles limité à 400 nœuds, sans état global ; au-delà de la marge ou
du budget, `refreshed_path` retombe sur A* global et sa relance F-034. La
marge de 10 % laisse passer les détours courts (un obstacle d'une case coûte
souvent +2 pas) tout en refusant les grands contours où A* global est plus
sûr. Les obstacles qui disparaissent restent traités par recalcul global
(F-033), car la réparation ne concerne que les apparitions sur le chemin.

### 8. Arrêt anticipé et interdiction du préfixe (LOT 16 bis)

L'arrêt anticipé ne change pas le résultat : le BFS développe les cases par
distance croissante depuis l'ancre. Pour une case à distance `steps`, tout
recollement futur a un coût total au moins égal à `first_blocked + steps`
(le suffixe est positif ou nul). Dès que cette borne atteint `best_total`,
aucun recollement strictement meilleur n'est possible ; dès qu'elle dépasse
`(1 + margin) × len(cells)`, aucun recollement ne peut être accepté. On peut
donc s'arrêter sans perdre le meilleur candidat, et le résultat est identique
à un BFS complet (seul le nombre d'expansions baisse).

On interdit aussi au BFS de repasser par les cases du préfixe
`cells[:first_blocked]` ou par `robot_pos` (sauf l'ancre) : sinon le chemin
réparé peut contenir une case déjà parcourue et faire un demi-tour, ce qui
n'est pas un chemin propre. Si le seul détour court exige ce retour en
arrière, `repair_path` renvoie `None` et `refreshed_path` retombe sur la
recherche globale, qui donne un chemin valide et optimal.

## Questions probables, module par module

### `config.py`

1. Pourquoi centraliser les constantes plutôt que les mettre dans `ui.py` ?
2. Pourquoi 100×100 et pas une taille choisie au démarrage ?
3. Que se passe-t-il si on change `ROWS` sans changer `COLS` ?
4. Pourquoi une densité de 10 % pour les obstacles aléatoires ?
5. Pourquoi une graine fixe par défaut ?
6. Pourquoi `RANDOM_TICK_MS = 300` est-il indépendant de la vitesse du robot ?
7. Pourquoi `PATH` existe encore alors que l'interface ne l'écrit plus ?
8. Comment `cell_size` garantit-il que la grille tient à l'écran ?
9. Les couleurs ont-elles un rôle fonctionnel ?
10. Peut-on changer la limite de temps sans recompiler ?

### `model.py`

1. Pourquoi `neighbors` ne filtre-t-il pas les bords lui-même ?
2. Pourquoi `in_bounds` reçoit-il `rows` et `cols` au lieu de lire `config` ?
3. Pourquoi une liste de listes plutôt qu'un tableau NumPy ?
4. Quel est le coût mémoire d'une grille 100×100 ? 500×500 ?
5. Pourquoi l'indexation est-elle `(ligne, colonne)` et pas `(x, y)` ?
6. Comment ajouterait-on des diagonales sans casser A* ?
7. Pourquoi le coût d'un pas n'est-il pas stocké dans la case ?
8. Que se passe-t-il si une grille n'est pas rectangulaire ?
9. Pourquoi `create_grid` ne place-t-il pas le départ et l'arrivée ?
10. Quels tests couvrent les bornes de la grille ?

### `pathfinding.py`

1. Pourquoi Manhattan est-elle admissible ici ?
2. Pourquoi Manhattan est-elle cohérente, et pourquoi cela autorise-t-il le
   `closed` ?
3. Pourquoi le tas contient-il `(f, -g, case)` et pas seulement `(f, case)` ?
4. Comment les doublons obsolètes sont-ils éliminés ?
5. Pourquoi `f_score` n'existe-t-il plus ?
6. Pourquoi le plus grand `g` passe-t-il d'abord à `f` égal, et pourquoi cela ne
   change-t-il ni l'optimalité ni la longueur du chemin ?
7. Que compte exactement `explored_count` ?
8. Pourquoi vérifier l'horloge tous les 256 nœuds ?
9. La borne de 100 ms est-elle stricte ?
10. Que contient le chemin partiel renvoyé au timeout ?
11. Pourquoi une grille vide 100x100 peut-elle finir sous une limite de 0 ms
    sans déclencher le message de dépassement ?
12. Pourquoi le départ est-il exclu du chemin et l'arrivée incluse ?
13. Que faudrait-il changer pour passer à huit directions (coût √2, octile,
    règle des coins) ?

### `algorithms.py`

1. Pourquoi BFS, Dijkstra et A* donnent-ils la même longueur sur coût
   unitaire ?
2. Quelle est la complexité de BFS, Dijkstra, A* et Greedy ?
3. Pourquoi Greedy peut-il être non optimal ?
4. Pourquoi Greedy reste-t-il utilisable dans l'interface ?
5. Comment le timeout est-il partagé entre les quatre algorithmes ?
6. Pourquoi `A*` délègue-t-il à `run_astar` au lieu d'être réimplémenté ?
7. Que fait `runner_for` sur un nom inconnu ?
8. Pourquoi BFS marque-t-il les cases à l'insertion et pas au dépilement ?
9. Comment ajouter un cinquième algorithme sans toucher à l'interface ?
10. Comment les tests vérifient-ils l'égalité des longueurs ?

### `anytime.py`

1. Pourquoi une échéance unique partagée et pas une échéance par passe ?
   Parce que le temps total de la recherche doit rester borné par
   `time_limit_ms`, et non multiplié par le nombre de passes.
2. Pourquoi des poids décroissants plutôt que croissants ?
   La passe la plus agressive (`w = 3`) donne vite un chemin complet ; les
   passes suivantes raffinent si le budget le permet, jusqu'à l'optimal.
3. Que garantit le poids `w` d'une passe ?
   Une longueur `<= w ×` longueur optimale, car Manhattan est admissible et
   le coût des pas vaut 1.
4. Pourquoi la borne retournée vaut parfois `1.0` alors que la passe était
   `w = 3` ? Si la longueur égale Manhattan, ou si `w = 1` termine, le chemin
   est prouvé optimal ; la borne est alors 1.
5. Que se passe-t-il si la première passe est coupée avant l'arrivée ?
   Chemin partiel vers le nœud exploré le plus proche, `temps_dépassé = True`,
   comme `run_astar`, pour déclencher la relance F-034.
6. Et si une passe ultérieure est coupée ?
   On abandonne cette passe et on rend le meilleur chemin complet déjà trouvé
   avec `temps_dépassé = False` : un chemin existe, pas besoin de relance.
7. Pourquoi injecter `clock` ?
   Pour les tests : une horloge factice qui avance de 1 ms par lecture force
   l'échéance pendant la deuxième passe de façon déterministe.
8. Pourquoi le tas `(f, -g, case)` et le closed set ?
   Même ordre que l'A* de référence (F-030) ; à `f` égal, le plus grand `g`
   approche de l'arrivée, et le closed set évite de développer deux fois une
   case dans une passe.
9. Que contient `AnytimeDetails` ?
   `weight` (borne du chemin retourné) et `passes` (poids, longueur, nœuds,
   durée ; `length = None` si passe interrompue ou sans chemin), pour le
   benchmark et l'explication orale.
10. Comment l'interface et les scénarios l'acceptent-ils sans modification ?
    `ALGORITHMS` et `RUNNERS` contiennent `"Anytime"` ; le menu utilise
    `list(ALGORITHMS)` et `scenario.py` valide contre `ALGORITHMS`. Anytime est
    le défaut depuis le LOT 17 ; A* reste la référence.

### `simulation.py`

1. Pourquoi ce module ne modifie-t-il jamais la grille ?
2. Pourquoi `refreshed_path` renvoie-t-il cinq valeurs ?
3. Quand un recalcul est-il évité ?
4. Pourquoi `path_matches` vérifie-t-il aussi le voisinage du robot ?
5. Comment la ligne du chemin est-elle construite ?
6. Pourquoi la distance géométrique part-elle du robot ?
7. Comment la graine rend-elle les obstacles reproductibles ?
8. Pourquoi bloquer et libérer le même nombre de cases par tick ?
9. Pourquoi toute disparition déclenche-t-elle un recalcul (F-033) ?
10. Que se passe-t-il si le robot est déjà sur l'arrivée ?
11. Pourquoi relancer après un timeout sans chemin, avec quelles bornes
    (F-034) ?
12. Pourquoi une réparation locale plutôt qu'un A* global à chaque obstacle ?
    Le BFS local coûte au plus 400 expansions et évite d'explorer toute la
    grille pour un petit détour ; A* reste le repli si le détour est trop long.
13. Pourquoi la marge de 10 % et quelle garantie ?
    L'ancien chemin est une borne basse après apparition d'un obstacle ;
    accepter jusqu'à 1,10 × l'ancien garantit 1,10 × le nouvel optimal
    (1,10 × w × si l'ancien venait de l'anytime). La marge laisse passer les
    petits détours et rejette les grands.
14. Pourquoi l'arrêt anticipé du BFS ne change-t-il pas le résultat
    (LOT 16 bis) ?
    Les nœuds sont développés par distance croissante ; pour une case à
    distance `steps`, tout recollement coûte au moins
    `first_blocked + steps`. Quand cette borne atteint le meilleur total,
    aucun recollement strictement meilleur n'existe ; quand elle dépasse
    `(1 + margin) × len(cells)`, aucun recollement ne peut être accepté.
    S'arrêter ne perd donc aucun candidat utile, seul le compteur
    d'expansions baisse (16 expansions sur un petit détour).
15. Pourquoi interdire le retour dans le préfixe et sur `robot_pos` ?
    Sinon le détour peut repasser par une case déjà parcourue avant
    l'obstacle ou par la case du robot, produire un chemin avec cases
    répétées ou faire un demi-tour. Le BFS interdit ces cases sauf l'ancre ;
    si revenir en arrière est le seul détour court, `repair_path` renvoie
    `None` et la recherche globale prend le relais.

### `ui.py`

1. Pourquoi dessiner la grille une seule fois plutôt qu'à chaque pas ?
2. Pourquoi une seule ligne canvas pour le chemin ?
3. Pourquoi `update_cell` compare-t-il l'ancien état ?
4. Comment l'animation est-elle planifiée sans bloquer Tk ?
5. Comment un obstacle posé sur le chemin est-il traité à l'arrêt et en
   marche ?
6. Pourquoi les obstacles aléatoires ont-ils leur propre minuterie ?
7. Comment les métriques séparent-elles calcul et latence ?
8. Comment les scénarios sont-ils chargés sans bloquer l'interface ?
9. Que se passe-t-il si un scénario a de mauvaises dimensions ?
10. Pourquoi `reset_grid` remet-il la graine à sa valeur initiale ?
11. Comment la taille de case est-elle recalculée quand on redimensionne ?
12. Pourquoi attendre 150 ms avant de reconstruire le canvas ?
13. Pourquoi reconstruire les items plutôt que les mettre à l'échelle ?
14. Un redimensionnement peut-il déclencher un recalcul de chemin ou perdre le
    robot pendant l'animation ?
15. Que se passe-t-il sous 14 px par case ?

### `main.py`

1. Pourquoi un fichier séparé pour trois lignes ?
2. Pourquoi `mainloop` est-il le seul appel bloquant ?
3. Peut-on lancer l'application depuis un notebook ?
4. Comment tester l'application sans ouvrir de fenêtre ?
5. Où ajouterait-on une option `--scenario` en ligne de commande ?
6. Pourquoi le titre est-il dans `ui.py` et pas dans `main.py` ?
7. Que se passe-t-il si tkinter n'est pas installé ?
8. Pourquoi ne pas créer le `Tk` à l'import ?
9. Comment fermer proprement les minuteries `after` à la fermeture ?
10. Le point d'entrée dépend-il des algorithmes ?

### `benchmark.py`

1. Pourquoi un benchmark séparé de l'interface ?
2. Pourquoi 20 grilles utilisables et pas 20 tirages ?
3. Pourquoi exclure les grilles sans chemin ?
4. Pourquoi une limite de 10 000 ms dans le benchmark ?
5. Pourquoi la graine est-elle fixe ?
6. Pourquoi mesurer temps, longueur et nœuds séparément ?
7. Pourquoi compter les timeouts à part ?
8. Pourquoi le CSV est-il ignoré par git et le Markdown versionné ?
9. Comment les moyennes et écarts-types sont-ils calculés ?
10. Comment reproduire les résultats sur une autre machine ?

## Trois modifications probables en direct

### `config.py`

1. **Limite par défaut** : modifier `TIME_LIMIT_MS` (100 → 250), relancer
   `main.py` ; le curseur garde 0–1000 ms.
2. **Densité aléatoire** : modifier `RANDOM_OBSTACLE_DENSITY` (0.10 → 0.20),
   recharger un scénario ou réinitialiser.
3. **Taille de grille** : modifier `ROWS, COLS` (100 → 60) ; `screen_cell_size`
   recalcule la taille des cases au démarrage.

### `model.py`

1. **Voisinage** : ajouter une fonction `neighbors8(r, c)` avec les quatre
   diagonales, sans la brancher, pour montrer la structure.
2. **Ordre des voisins** : changer l'ordre dans `neighbors` ; A* reste
   optimal, mais l'ordre d'exploration et les nœuds explorés changent.
3. **Bornes** : ajouter un paramètre `margin=0` à `in_bounds` et vérifier
   qu'aucun test ne régresse.

### `pathfinding.py`

1. **Heuristique** : remplacer le corps de `heuristic` par `return 0` :
   A* devient uniforme comme Dijkstra ; la longueur reste optimale, les
   nœuds explorés augmentent.
2. **Fréquence du timeout** : passer `TIMEOUT_CHECK_EVERY` de 256 à 64 ;
   la borne devient plus précise, avec plus d'appels d'horloge.
3. **Chemin** : inclure le départ dans `_reconstruct` ; expliquer que cela
   casse l'affichage et les tests, donc à ne pas faire sans adapter les
   appelants.

### `algorithms.py`

1. **Nouvel algorithme** : ajouter `run_dfs` et l'inscrire dans `RUNNERS`
   sous `"DFS"` ; il n'est pas optimal mais illustre le registre.
2. **Greedy** : ajouter `g` comme second critère du tas dans `run_greedy`
   pour départager les ex æquo ;
3. **BFS** : remplacer `neighbors` par `neighbors8` dans `run_bfs` ; la
   longueur ne sera plus comparable aux autres sans coût √2.

### `simulation.py`

1. **Recalcul F-033** : dans `freed_cells_need_replan`, remplacer le retour
   par une condition qui ignore les libérations lointaines ; on retrouve
   l'ancien comportement non optimal (le test du mur percé échoue).
2. **Distance** : dans `path_distance`, remplacer `math.hypot` par une somme
   de valeurs absolues ; identique en 4 directions, différente en diagonale.
3. **Obstacles** : dans `random_obstacle_changes`, ne bloquer que des cases
   et ne plus en libérer ; la densité augmente à chaque tick.

### `ui.py`

1. **Vitesse** : dans `update_speed`, changer la formule
   `550 - int(val)` pour modifier la plage de vitesse.
2. **Couleur du chemin** : modifier `COLOR_PATH` dans `config.py`, ou
   `_update_path_line` pour changer l'épaisseur de la ligne.
3. **Scénarios** : dans `apply_scenario`, accepter une grille de dimensions
   différentes exigerait de reconstruire le canvas et la géométrie ; montrer
   pourquoi le refus actuel est volontaire.
4. **Fenêtre** : changer `MIN_WINDOW_WIDTH`/`MIN_WINDOW_HEIGHT` ou
   `SIDEBAR_WIDTH` dans `config.py`, puis montrer que la grille se recentre au
   redimensionnement sans recalculer de chemin.

### `main.py`

1. **Titre** : déplacer ou modifier le `root.title(...)` dans `main()` plutôt
   que dans `__init__`.
2. **Fenêtre** : ajouter `root.geometry(...)` avant l'instanciation pour
   forcer une taille.
3. **Erreurs Tk** : brancher `root.report_callback_exception` sur une
   fonction qui écrit l'erreur dans le terminal.

### `benchmark.py`

1. **Nombre de grilles** : changer `DEFAULT_GRIDS` de 20 à 5 pour un essai
   rapide.
2. **Tailles** : changer `DEFAULT_SIZES` pour ajouter `1000x1000`.
3. **Sortie** : changer `--md` ou `--csv` pour écrire ailleurs ; le CSV est
   ignoré par git, le Markdown est versionné.
