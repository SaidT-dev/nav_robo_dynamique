# Contexte du projet
Projet universitaire (Master 1, TP algorithmique avancée), Thème 2 : navigation intelligente d'un robot dans un environnement dynamique. Énoncé : projet_PA.md (lire une seule fois).
Langage : Python. Code découpé en modules (voir Structure). Équipe de 3. Remise : 10 décembre 2026, gel des fonctionnalités le 3 décembre.

# Exigences de l'énoncé (ne rien ajouter d'autre)
- Interface graphique obligatoire : grille, robot, destination, obstacles, chemin tracé en LIGNE reliant le robot à la destination.
- N1 (13 pts) : chemin valide, obstacles fixes.
- N2 (+3) : obstacles qui apparaissent/disparaissent PENDANT le déplacement ; si le chemin est bloqué, recalcul et mise à jour de la ligne.
- N3 (+4) : plus court chemin, temps de calcul BORNÉ, recalcul optimal si nécessaire, affichage actualisé.
- Si possible : comparer les méthodes (temps, longueur, cases explorées).
- Code exécutable et démontrable en direct ; rapport de 3 pages max ; modifications possibles en démonstration.

# Précisions de l'encadrant
Grande grille (viser 100x100 minimum), 8 directions au choix, obstacles aléatoires, limite de temps non chiffrée (paramétrable, défaut 100 ms).

# Décisions
- Stratégie hybride B+A : B = recherche initiale anytime (A* pondéré avec poids décroissants jusqu'à A* exact), A = replanification par réparation locale avec repli sur A* global (lot 16). Un chemin réparé est accepté si sa longueur <= (1 + REPAIR_MARGIN) x longueur de l'ancien chemin restant (REPAIR_MARGIN = 0.10), sinon repli sur la recherche globale (relance F-034 inchangée) ; les obstacles qui disparaissent restent traités par recalcul global (F-033).
- Garantie de réparation : quand un obstacle apparaît, l'ancien chemin optimal est une borne basse du nouvel optimal (on retire des cases libres) ; accepter à 1,10 x l'ancien borne donc le chemin réparé à 1,10 x le nouvel optimal. Si l'ancien chemin venait de l'anytime avec une borne w, la borne devient 1,10 x w x optimal. La marge de 10 % accepte les petits détours locaux et rejette les détours trop longs, laissés à A* global.
- Stratégie hybride B+A : B = recherche initiale Anytime (`anytime.py`) ; A = replanification par réparation locale avec repli global (`simulation.repair_path`, LOT 16 et 16 bis).
- DÉCISION D'ÉQUIPE (LOT 17) : `DEFAULT_ALGORITHM` devient `"Anytime"` ; A* reste au menu comme référence. `pathfinding.run_astar`, `anytime.py` et `repair_path` restent inchangés.
- Réparation LOT 16 bis : le BFS local interdit les cases du préfixe `cells[:first_blocked]` et `robot_pos`, sauf l'ancre, pour éviter toute case répétée ; arrêt anticipé dès que `first_blocked + steps >= best_total` ou `first_blocked + steps > (1 + margin) x len(cells)`, la borne `REPAIR_MAX_EXPANSIONS` restant. Un détour qui exige un retour en arrière retombe sur la recherche globale.
- `docs/STRATEGIE.md` explique la stratégie B+A (problème, schéma, anytime, réparation, résultats des quatre fichiers `audit/RESULTATS*.md`, limites, 15 questions d'oral, 3 modifications en direct).

# Structure
- `main.py` : point d'entrée (`python3 main.py`) ; crée `tk.Tk`, l'application, lance `mainloop`.
- `benchmark.py` : benchmark CLI sans Tk (tailles, densités, graine, 20 grilles par cas) ; exporte un CSV ignoré par git et `audit/RESULTATS.md` ; option `--limits` (budgets en ms) comparant A* et Anytime et écrivant `audit/RESULTATS_ANYTIME.md` sans toucher à `audit/RESULTATS.md`.
- `benchmark_replan.py` : benchmark CLI sans Tk de la réparation locale (100x100 et 200x200, densités 10/20/30 %, 20 grilles par cas, tailles d'obstacle 1 à 5, graine 20261115) ; compare `repair=True` et `repair=False` et écrit `audit/RESULTATS_REPARATION.md` sans toucher aux autres résultats.
- `strategy.py` : boucle de simulation complète sans Tk (`simulate_loop` : changements aléatoires, `refreshed_path`, déplacement, compteurs méthode/replanification/temps/arrêt) extraite du test de robustesse ; utilisée par `benchmark_strategie.py` et `tests/test_reparation.py`.
- `benchmark_strategie.py` : benchmark CLI sans Tk de la stratégie B+A (100x100, densités 10 et 20 %, 20 grilles par cas, obstacles carrés taille 2, 2 cases par tick, 800 pas max, budgets 2 et 100 ms, graine 20261115) ; configurations A* `repair=False`, A* `repair=True`, Anytime `repair=True` ; écrit `audit/RESULTATS_STRATEGIE.md`.
- `audit/RESULTATS.md` : tableau des mesures (moyenne, écart-type) par taille, densité et algorithme.
- `audit/RESULTATS_ANYTIME.md` : comparaison A* / Anytime aux budgets 1, 2, 5, 20, 100 ms (part de chemins complets, ratio longueur/optimale, temps moyen, passes terminées).
- `audit/RESULTATS_REPARATION.md` : comparaison réparation locale / repli A* global (part locales, expansions dont ratio après/avant 400, temps, ratio longueur/optimale, replis).
- `audit/RESULTATS_STRATEGIE.md` : simulations complètes B+A (taux d'arrivée, pas, replanifications, part locale, temps cumulé, arrêts sans chemin ou temps insuffisant, ratio longueur parcourue / optimale initiale).
- `ui.py` : tout Tk — fenêtre redimensionnable et maximisable, barre latérale fixe de 220 px avec défilement vertical, canvas de grille extensible, boutons, événements, dessin, animation, replanification. `<Configure>` temporisé 150 ms ; reconstruction seulement si la taille de case ou les marges changent ; conversions avec taille et décalage courants. LOT 17 : case « Réparation locale » cochée par défaut (remise à coché par Réinitialiser), `repair=self.repair_enabled.get()` et `stats=stats` aux deux appels `refreshed_path`, métrique « Méthode » (réparation locale / recalcul global / `-`), message d'état `repair_status_message` sans popup.
- `config.py` : constantes de grille, états de case, palette. Géométrie redimensionnable : `fit_cells` (taille entière + marges de centrage), `cell_center`, `pixel_to_cell`, `symbols_visible`, `MIN_CELL_SIZE`, `SYMBOL_MIN_CELL_SIZE`, `SIDEBAR_WIDTH`, `MIN_WINDOW_WIDTH`, `MIN_WINDOW_HEIGHT` ; relance F-034 : `MIN_RETRY_LIMIT_MS` (10), `MAX_RETRY_LIMIT_MS` (2000) ; obstacles carrés F-035 : `DEFAULT_OBSTACLE_SIZE` (2), `MAX_OBSTACLE_SIZE` (5) ; anytime F-038 : `ANYTIME_WEIGHTS = (3.0, 2.0, 1.5, 1.0)` ; réparation LOT 16 : `REPAIR_MARGIN = 0.10`, `REPAIR_MAX_EXPANSIONS = 400`.
- `model.py` : structure de grille et opérations sans Tk (`create_grid`, `in_bounds`, `neighbors`).
- `pathfinding.py` : heuristique et A* sans import tkinter ; le tas trie `(f, -g, case)` ; `run_astar(..., time_limit_ms)` retourne chemin, durée, nœuds explorés, temps dépassé (`TIMEOUT_CHECK_EVERY = 256`) ; `explored_out` optionnel reçoit les nœuds développés (F-037).
- `algorithms.py` : BFS, Dijkstra, Greedy, A* et Anytime derrière la même signature que `run_astar` ; registre `RUNNERS`, `DEFAULT_ALGORITHM = "Anytime"` (LOT 17), A* reste au menu comme référence.
- `anytime.py` : recherche initiale anytime sans import Tk ; `run_anytime(grid, start_node, end_node, time_limit_ms=TIME_LIMIT_MS, clock=time.perf_counter)` même retour que `run_astar` ; `run_anytime_detailed(...)` ajoute `AnytimeDetails(weight, passes)` (borne du chemin retourné, `Pass(weight, length, nodes, duration_ms)`). Passes d'A* pondéré `f = g + w*h`, poids de `config.ANYTIME_WEIGHTS`, échéance unique partagée, contrôle tous les `TIMEOUT_CHECK_EVERY` nœuds. Passe 1 interrompue : chemin partiel et `temps_dépassé=True` ; passe ultérieure interrompue : meilleur chemin complet conservé avec `temps_dépassé=False` ; passe sans chemin : `(None, ..., False)` ; arrêt si `w=1` terminé ou longueur = Manhattan ; nœuds = somme des passes ; `explored_out` optionnel.
- `simulation.py` : décisions pures sans tkinter (`is_free`, `path_is_clear`, `next_free_step`, `repair_path(grid, robot_pos, end, path, margin, max_expansions)` -> `(chemin réparé ou None, expansions)` (LOT 16), `refreshed_path` sur 6 valeurs avec options `repair=True` et `stats=None` (méthode `local` | `global` | `aucune`, expansions, `explored` pour le repli global, longueur), `repair_status_message(stats)` -> message lisible (LOT 17), `path_pixels` avec décalage optionnel, `path_matches`, `path_distance`, `random_obstacle_changes`, `random_obstacle_field`, `freed_cells_need_replan` (F-033), `next_retry_limit`, `search_with_retry`, `limit_status` (F-034), `at_destination`, `destination_message`, `no_path_message`, `timeout_message`) ; appelé par `ui.py`.
- `tests/test_reparation.py` : tests LOT 16, 16 bis et 17 sans tkinter (détour simple, blocs 3x3 à 5x5, obstacle sur la case suivante, détour trop long et repli global, chemin partiel/vide/sans recollement, budget d'expansions, marges 0 et 0,10, garantie 300 grilles aléatoires dont 100x100 avec seuil R3 `accepted >= tested // 3`, déterminisme, `repair=False` identique, robustesse 200 ticks sur 100x100 via `strategy.simulate_loop`, équivalence avec référence BFS complète, petit détour <= 80 expansions, aucune case répétée ni robot, retour arrière dans le préfixe -> repli global, `repair_status_message` par méthode et dict vide/incomplet).
- `tests/test_integration_hybride.py` : tests LOT 17 sans Tk (métrique « Méthode » pour local/global/aucune, case « Réparation locale », `repair=` et `stats=` présents aux deux appels `refreshed_path`, `repair_status_message` dans `ui.py`).
- `scenario.py` : lecture, écriture et validation du format JSON de scénario (dimensions, obstacles, départ, arrivée, graine, algorithme, limite de temps, obstacles aléatoires) ; aucune dépendance Tk.
- `scenarios/` : quatre scénarios prêts pour la soutenance (N1 mur fixe, N2 aléatoire avec graine, N3 dense avec limite courte, N4 hybride B+A : 100x100, 15,25 % d'obstacles initiaux, graine 20261203, aléatoire actif, Anytime, 1 ms).
- `tests/test_caracterisation.py` : 10 grilles fixes comparées à `tests/reference.json` (produit depuis `git fbed0c6` ; `--regen` enregistre l'implémentation courante).
- `tests/test_oracle.py` : 300 grilles aléatoires (graine fixe) où la longueur A* doit égaler un BFS 4 directions.
- `tests/test_anytime.py` : tests F-038 sans tkinter (300 grilles même graine qu'oracle : longueur de chaque passe <= w x BFS et finale = BFS au budget large ; horloge factice 1 ms/lecture expirant en 2e passe ; chemin partiel en 1re passe ; aucun chemin, départ = arrivée ; chemin droit une passe ; validité, déterminisme, compatibilité `refreshed_path`/scénario/menu).
- `tests/test_algorithmes.py` : 100 grilles aléatoires connexes (graine fixe) ; BFS, Dijkstra et A* même longueur, Greedy valide et >= optimal ; registre à cinq noms.
- `tests/test_noeuds.py` : vérifie F-021, `explored` = closed set de référence pour A* (même ordre de tas `(f, -g, case)`), borné par les cases libres pour les quatre algorithmes classiques et par `len(ANYTIME_WEIGHTS)` fois les cases libres pour Anytime (somme des passes).
- `tests/test_metriques.py` : F-020 (longueur géométrique) et F-025 (séparation calcul / latence) sans tkinter.
- `tests/test_temps.py` : tests F-003 sans tkinter (limite 0 ms sur 200x200, chemin partiel contigu, défaut 100 ms, message de dépassement).
- `tests/test_dynamique.py` : tests F-001/F-004/F-005/F-008/F-009 sans tkinter (ligne du chemin, recalcul échoué, obstacle à l'arrêt, extrémités déplacées, message d'absence de chemin).
- `tests/test_taille.py` : tests F-028/F-002 sans tkinter (grilles 30x25, 15x12, 5x5 et 100x100).
- `tests/test_aleatoire.py` : tests F-006/F-014/F-031/F-033 sans tkinter (reproductibilité de la graine, jamais robot/arrivée, tirage indépendant de la position du robot, recalcul à chaque disparition, départ = arrivée, 200 ticks sur 100x100).
- `tests/test_disparition.py` : tests F-033 sans tkinter (mur percé près du robot, décision pure, un seul recalcul par tick, règles obstacle sur le chemin conservées, `_after_obstacle_change` réel sur objet factice).
- `tests/test_gros_obstacles.py` : tests F-035 sans tkinter (carré `block_cells`, taille 1 = ancien tirage, champ et ticks en blocs protégeant robot/arrivée, clic et glisser réels sur objet factice).
- `tests/test_coloriage.py` : tests F-037 (`explored_out` = nœuds comptés pour les 4 algorithmes classiques et pour Anytime en somme des passes, résultat inchangé, A* < Dijkstra, coloriage/effacement sur objet factice).
- `tests/test_relance.py` : tests F-034 sans tkinter (doublement 0→10→20, plafond 2000 ms, pas de relance sans timeout ni avec chemin partiel, messages, mur en U avec limite 0 ms via `refreshed_path`).
- `tests/test_chemin_unique.py` : tests F-017 sans fenêtre Tk (aucune case PATH après recalcul, invalidation, déplacement du départ, obstacles aléatoires).
- `tests/test_rendu.py` : tests F-019 sans fenêtre (police de repli `DejaVu Sans`, symboles non emoji, aucune police Windows dans `ui.py`).
- `tests/run_all.py` : lance tous les `tests/test_*.py`, affiche les passés par fichier et le total, code retour 1 si échec.
- `tests/test_run_all.py` : tests F-016 du lanceur (comptage, découverte, propagation d'échec) sans tkinter.
- `tests/test_reset.py` : tests F-022 sans fenêtre Tk (méthode réelle appelée sur un objet factice : mode, vitesse, aléatoire, messages, métriques).
- `tests/test_extremites.py` : tests F-032 sans fenêtre Tk (`modify_cell` réel sur objet factice : départ déplacé depuis l'arrivée, arrivée déplacée sous le robot).
- `tests/test_scenarios.py` : tests F-026 sans tkinter (aller-retour JSON, fichier invalide, dimensions, les 3 scénarios historiques, chargement/validation de N4, boutons reliés).
- `tests/test_redimensionnement.py` : tests F-029 sans tkinter (`fit_cells` fenêtre carrée/large/haute/très petite, grilles 100x100 et 500x500, marges jamais négatives, `pixel_to_cell` avec décalage, aller-retour case/pixel, décalage de `path_pixels`, seuil des symboles).
- `docs/STRATEGIE.md` : explication simple de la stratégie B+A pour l'équipe et l'oral.
- `DEMO.md` : déroulé de démonstration de 10 minutes (N1, N2, N3, N4 stratégie B+A, comparaison), plan B par étape.
- `README.md` : prérequis, lancement, tests, benchmark, structure, scénarios, limite de temps.
- `ORAL.md` : explication des modules, questions probables, modifications en direct et décisions à justifier.
- Ancien fichier `robot_pathfinding.py` supprimé au LOT 0.

# Règles de travail pour l'agent
- Économie de tokens : ne relis pas un fichier déjà lu sauf s'il a changé. Utilise grep avant de lire. Lis par plages de lignes.
- Les détails vont dans audit/AUDIT.md et audit/CHANGES.md, pas dans le chat. Réponses de chat : 10 lignes maximum.
- Ne colle jamais de gros blocs de code dans le chat. Modifie les fichiers directement.
- Distingue toujours FAIT (observé dans le code), HYPOTHÈSE (à vérifier), EXIGENCE (énoncé). N'invente aucune exigence.
- Une modification à la fois, petite, testée, avec un commit. Pas de refactorisation hors périmètre.
- Garde le code lisible : l'équipe doit pouvoir l'expliquer et le modifier en direct.
- Avant d'écrire du code : annonce les fichiers concernés. Après : lance les tests et note le résultat.
