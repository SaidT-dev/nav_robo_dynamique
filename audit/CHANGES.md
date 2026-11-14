# CHANGES — journal des lots

## LOT 0 — découpage en modules sans changement de comportement (14 novembre 2026)

Commande de lancement : `python3 main.py`

| Module | Rôle | Ce que l'équipe doit savoir expliquer |
|---|---|---|
| `config.py` | Constantes de grille (`ROWS`, `COLS`, `CELL_SIZE`), états de case (`EMPTY`…`ROBOT`), palette du thème sombre. | Pourquoi 20×20 et 32 px sont des constantes centralisées ; où changer la taille de grille. |
| `model.py` | Structure de grille sans Tk : `create_grid`, `in_bounds`, `neighbors` (4 voisins orthogonaux). | Que le modèle ne dépend pas de Tk et que les voisins sont filtrés par `in_bounds` dans A*. |
| `pathfinding.py` | `heuristic` (Manhattan) et `run_astar(grid, start, end)` ; retourne `(chemin, durée_ms, nœuds_explorés)`. Aucun import tkinter. | Que l'algorithme est identique à l'original (tas, `came_from`, `g_score`, pas de closed set) ; que le chemin exclut le départ et inclut l'arrivée. |
| `ui.py` | Classe `ModernPathfindingUI` : fenêtre, canvas, boutons, modes d'édition, dessin, animation, recalcul dynamique, métriques. | Que la classe est déplacée sans modification : mêmes callbacks, mêmes dessins, mêmes défauts. |
| `main.py` | Point d'entrée : `tk.Tk()`, `ModernPathfindingUI(root)`, `mainloop()`. | Que c'est l'équivalent de l'ancien bloc `if __name__ == "__main__"`. |
| `tests/test_caracterisation.py` | Compare l'A* courant à `tests/reference.json` sur 10 grilles fixes (chemin, longueur, nœuds explorés). | Que la référence est produite depuis `git fbed0c6:robot_pathfinding.py`, que le temps n'est pas comparé, et que `--regen` régénère la référence. |

### Vérifications

- `python3 tests/test_caracterisation.py` : **10/10 cas identiques** à `git fbed0c6:robot_pathfinding.py`.
- `python3 -c "import ui"` : OK.
- `python3 -c "import main"` : OK.
- `timeout 4 python3 main.py` : fenêtre Tk lancée, code de sortie 124 (processus encore actif, donc `mainloop` en cours).
- Ancien `robot_pathfinding.py` supprimé après ces vérifications.

### Constat ajouté (non corrigé)

- **F-028** dans `audit/AUDIT.md` : `run_astar` reçoit la grille mais borne avec `ROWS`/`COLS` globaux.

## LOT 1 — fiabilité du chemin dynamique (14 novembre 2026)

| ID | Fichiers | Changement | Pourquoi | Test | À savoir expliquer à l'oral |
|---|---|---|---|---|---|
| F-004 | `simulation.py`, `ui.py` | `refreshed_path` valide tout le chemin restant et recalcule sinon ; si A* échoue, `_invalidate_path` vide `current_path`, efface les cases `PATH`, arrête l'animation. Chaque pas vérifie `next_free_step` avant de bouger. | Un recalcul raté laissait l'ancien chemin et `move_robot_step` traversait l'obstacle. | `tests/test_dynamique.py` : recalcul impossible, le robot s'arrête avant l'obstacle. | Pourquoi un chemin doit être revalidé à chaque pas, et ce que contient exactement un chemin invalidé. |
| F-005 | `simulation.py`, `ui.py` | `modify_cell` invalide le chemin dès qu'un obstacle tombe dessus même à l'arrêt ; `toggle_robot_movement` revalide/recalcule avant de démarrer. | L'animation repartait sur un chemin périmé après un obstacle posé à l'arrêt. | `tests/test_dynamique.py` : obstacle à l'arrêt, chemin périmé invalidé, aucun départ dessus ; cas limites case suivante, destination, hors chemin. | Que démarrer l'animation ne fait plus confiance à `current_path` sans vérification. |
| Tests | `tests/test_dynamique.py` | 6 tests sans tkinter : F-004, F-005 et 3 cas limites + `is_free`. | Prouver la logique de décision hors interface. | `python3 tests/test_dynamique.py` : 6/6 OK ; `tests/test_caracterisation.py` : 10/10 inchangés. | Que les tests utilisent des grilles 20×20 à cause de F-028 (`run_astar` borné par `ROWS`/`COLS`). |

## LOT 2 — grille paramétrable et rendu incrémental (14 novembre 2026)

| ID | Fichiers | Changement | Pourquoi | Test | À savoir expliquer à l'oral |
|---|---|---|---|---|---|
| F-028 | `model.py`, `pathfinding.py`, `tests/test_taille.py` | `in_bounds(r, c, rows, cols)` reçoit désormais les bornes ; `run_astar` calcule `rows, cols = len(grid), len(grid[0])` et les passe à `in_bounds`. | L'A* bornait avec les globales `ROWS`/`COLS` : grille plus grande tronquée, plus petite → `IndexError`. | `tests/test_taille.py` : 4/4 OK (30x25 chemin jusqu'au bord, 15x12, obstacle, dimensions) ; `test_caracterisation.py` 10/10 inchangé. | Que la grille reçue est la seule source de dimensions ; que `in_bounds` ne lit plus aucune globale. |
| F-002 | `config.py`, `ui.py`, `tests/test_taille.py` | `ROWS, COLS = 100, 100`, `START_CELL`/`END_CELL` dérivés des dimensions, `MIN_CELL_SIZE = 4` et `cell_size(rows, cols, max_width, max_height)` ; `ui.py` calcule la taille de case depuis l'écran (8 px sur 1920x1080) et dimensionne canvas et fenêtre. `CELL_SIZE` figé supprimé. | La grille 20×20 et les 32 px étaient codés en dur ; impossible de viser 100×100 sans dépasser l'écran. | `tests/test_taille.py` : 7/7 (dont A* 100×100 avec mur et trou, dimensions par défaut, `cell_size`) ; caractérisation 10/10 ; `test_dynamique.py` OK ; `import ui` OK ; `timeout 4 python3 main.py` → 124 (mainloop actif). | Pourquoi 100×100 tient dans 800×800 px, d'où viennent `START_CELL`/`END_CELL`, et pourquoi `cell_size` a un plancher. |
| F-013 | `ui.py` | `build_canvas` crée une fois 100×100 rectangles + 100×100 textes ; `update_cell(r, c)` compare `self.view` à `self.grid` et fait `itemconfig` seulement si la case change. `_clear_path_cells`/`_show_path` ne touchent que les cases `PATH` mémorisées (`self.path_cells`). Plus de `delete("all")` ni de boucle sur 10 000 cases dans `move_robot_step`, `modify_cell`, `calculate_path`, `recalculate_dynamic_path`. `draw_grid` ne sert plus qu'au démarrage et au reset. | Chaque pas recréait 10 002 items et bloquait Tk ; à 100×100 l'animation était saccadée. | `/tmp/measure_pas.py` sur 100×100, 191 pas, appels canvas chronométrés : **avant 36,128 ms/pas (médiane 36,222, max 44,957)** ; **après 0,019 ms/pas (médiane 0,014, max 0,483)**, soit ~1900× moins de travail par pas. Le rendu effectif reste à l'idle Tk, méthode identique avant/après. Vérification d'écart affichage/grille sur 6 scénarios (`/tmp/check_rendu.py`) : OK. Caractérisation 10/10, `test_dynamique.py` OK, `test_taille.py` 7/7, `timeout 4 python3 main.py` → 124. | Que les items sont créés une fois et réutilisés ; que `self.view` évite les `itemconfig` inutiles ; pourquoi seules les cases du chemin mémorisées sont effacées. |

## LOT 3 — tracé en ligne, extrémités et absence de chemin (14 novembre 2026)

| ID | Fichiers | Changement | Pourquoi | Test | À savoir expliquer à l'oral |
|---|---|---|---|---|---|
| F-001 | `simulation.py`, `ui.py`, `tests/test_dynamique.py` | `path_pixels` convertit cases + position du robot en coordonnées pixels. `ui.py` crée **une seule** ligne canvas dans `build_canvas`, puis `_update_path_line` met à jour ses coordonnées avec `coords()` et la masque si le chemin est vide. La ligne part du centre du robot, traverse les centres des cases et finit sur la destination. Les cases `PATH` restent dans la grille mais ne sont plus colorées à l'écran. | L'énoncé exige une ligne reliant le robot à la destination ; la coloration des cases ne montrait pas le trajet continu et une ligne recréée à chaque pas aurait été coûteuse. | `tests/test_dynamique.py::test_f001_chemin_en_coordonnees_pixels` (départ au centre du robot, fin sur la destination, raccourcissement, chemin vide) ; vérification Tk : ligne `normal` après calcul, `hidden` après invalidation, 190 puis 189 points pendant l'animation. | Pourquoi `create_line` une fois + `coords()` plutôt qu'un `delete`/`create_line` par pas ; où se trouve l'origine de la ligne ; que l'état `PATH` reste dans la grille pour le lot de déduplication. |
| F-008 | `simulation.py`, `ui.py`, `tests/test_dynamique.py` | `path_matches` vérifie que le chemin part d'une case voisine du robot et finit sur l'arrivée. `modify_cell` invalide `current_path`, efface les cases `PATH` et masque la ligne après déplacement du départ ou de l'arrivée. | Le chemin restait affiché alors qu'il ne reliait plus le robot à la destination. | `tests/test_dynamique.py::test_f008_deplacement_depart_ou_arrivee_invalide_le_chemin` ; vérification Tk : ligne `hidden` et `current_path` vide après déplacement de l'arrivée. | Pourquoi un chemin est lié à ses deux extrémités ; pourquoi l'invalidation passe par `path_matches` et non un simple test « chemin vide ». |
| F-009 | `simulation.py`, `ui.py`, `AGENTS.md`, `tests/test_dynamique.py` | `no_path_message` retourne le message « ⚠️ Aucun chemin : destination inaccessible » si le chemin est vide. `ui.py` ajoute un label `lbl_status` dans le panneau (pas de popup), l'affiche après un calcul initial ou un recalcul sans résultat, et le vide dès qu'un chemin valide revient ou que le chemin est invalidé. `calculate_path` vide désormais l'état courant en cas d'échec. | A* pouvait renvoyer `None` en laissant les anciennes cases `PATH`, la ligne et les métriques sans explication visible. | `tests/test_dynamique.py::test_f009_message_aucun_chemin` ; vérification Tk avec arrivée encercée : label affiché, ligne `hidden`, `path_length = 0`. `test_dynamique.py` 9/9, caractérisation 10/10, `test_taille.py` 7/7. | Pourquoi le message appartient à l'interface mais la décision à `simulation.py` ; pourquoi il n'y a pas de popup bloquant ; quand le message est effacé. |

## LOT 4 — A* optimal et temps de calcul borné (14 novembre 2026)

| ID | Fichiers | Changement | Pourquoi | Test | À savoir expliquer à l'oral |
|---|---|---|---|---|---|
| F-010 | `pathfinding.py`, `tests/test_oracle.py` | Le tas contient `(f, g, case)` ; toute amélioration de `g` pousse une nouvelle entrée, et au dépilement une entrée est ignorée si `g > g_score[case]`. Plus de parcours linéaire de la liste ouverte pour tester l'appartenance ; `f_score` supprimé. | L'ancienne appartenance était en O(n) et une clé f améliorée n'était jamais réinsérée, d'où un ordre d'exploration dégradé et un risque d'optimalité. | `tests/test_oracle.py` : 300 grilles aléatoires (graine 20261114, tailles 5×5 à 100×100, densités 0 à 50 %) comparent la longueur A* à un BFS 4 directions ; OK avant et après la correction. Caractérisation 10/10, `test_taille.py` 7/7, `test_dynamique.py` 9/9. | Pourquoi un tas avec doublons « paresseux » reste en O(log n) ; pourquoi une clé obsolète est ignorée au pop sans recherche linéaire ; pourquoi la longueur du chemin ne change pas. |
| F-011 | `pathfinding.py` | Ajout d'un `closed` : un nœud déjà développé n'est plus ré-expansé, et ses voisins déjà fermés sont ignorés. `explored_count` compte les nœuds uniques sortis du tas (taille du `closed`). | Sans closed set, un nœud pouvait être réinséré et re-dépilé ; le nombre de nœuds explorés était gonflé et le travail inutile. | `tests/test_oracle.py` : 300/300 OK. `tests/reference.json` régénéré (`--regen`) : **aucune différence** (mêmes chemins, longueurs et nœuds explorés sur les 10 grilles fixes) ; caractérisation 10/10. `test_taille.py` 7/7, `test_dynamique.py` 9/9. | Pourquoi l'heuristique de Manhattan, cohérente sur un coût unitaire, rend le closed set sûr ; la différence entre une entrée obsolète du tas et un nœud fermé ; ce que compte exactement « nœuds explorés ». |
