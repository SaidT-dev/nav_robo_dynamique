# AUDIT — Navigation intelligente d'un robot (Thème 2)

- Date : 14 novembre 2026
- Périmètre : `robot_pathfinding.py` (569 lignes, fichier unique)
- Référence : commit `1dda4cf`, arbre de travail propre
- Méthode : lecture intégrale du code par plages, `projet_PA.md` lu une fois, grep ciblés, benchmark sur copie exacte de l'algorithme. Aucun fichier du projet modifié, seul `audit/AUDIT.md` est créé.
- Environnement vérifié : Python 3.14.8, tkinter 9.0, `ast.parse` OK.

Légende :
- **FAIT** : observé dans le code ou mesuré.
- **HYPOTHÈSE** : à vérifier par un test ou une démonstration.
- **EXIGENCE** : imposé par `projet_PA.md` ou les précisions de l'encadrant (grande grille, 8 directions au choix, obstacles aléatoires, limite paramétrable défaut 100 ms).
- Priorités : **P0** = bloquant pour l'énoncé, **P1** = important, **P2** = bonus / finition.
- Coût : **S** < 1 h, **M** = 1 à 3 h, **L** > 3 h (estimation pour une personne).

---

## A. Inventaire

### A.1 Structure du fichier

| Élément | Lignes | Rôle |
|---|---:|---|
| Docstring d'en-tête | 1-7 | Description du projet et de A*. |
| Imports | 9-12 | `heapq`, `time`, `tkinter`, `ttk` (`ttk` importé mais jamais utilisé). |
| Constantes de grille | 17-25 | `ROWS=20`, `COLS=20`, `CELL_SIZE=32`, états `EMPTY/OBSTACLE/START/END/PATH/ROBOT`. |
| Palette | 28-40 | Couleurs du thème sombre. |
| `class ModernPathfindingUI` | 43-563 | Totalité de l'application : état, interface, A*, animation. |
| `if __name__ == "__main__"` | 566-569 | Création de `tk.Tk`, instance, `mainloop`. |

### A.2 Méthodes de la classe

| Méthode | Lignes | Rôle en une ligne |
|---|---:|---|
| `__init__` | 45-75 | Initialise grille 20×20, départ (2,2), arrivée (17,17), métriques, puis construit et dessine. |
| `setup_ui` | 77-271 | Construit header, canvas, panneau de contrôle, boutons, slider et cartes de métriques. |
| `create_styled_button` | 273-288 | Fabrique un bouton Tk au style actif/inactif. |
| `update_speed` | 290-292 | Convertit la valeur du slider en délai `speed_ms` (inversé). |
| `set_mode` | 294-308 | Change le mode d'édition et colore les boutons. |
| `draw_grid` | 310-348 | Efface et redessine toutes les cases, symboles compris. |
| `get_cell_from_coord` | 350-355 | Convertit des coordonnées pixels en `(ligne, colonne)`. |
| `on_click` | 357-360 | Traite un clic simple. |
| `on_drag` | 362-365 | Peint des obstacles au glisser. |
| `modify_cell` | 367-395 | Modifie obstacle/départ/arrivée et déclenche le recalcul dynamique. |
| `heuristic` | 397-398 | Distance de Manhattan. |
| `run_astar` | 400-440 | Recherche A* 4-voisins, retourne chemin, durée, nœuds explorés. |
| `calculate_path` | 442-462 | Efface l'ancien chemin, lance A*, marque `PATH`, met à jour les métriques. |
| `update_metrics_display` | 464-469 | Affiche temps, nœuds, longueur. |
| `toggle_robot_movement` | 471-487 | Démarre ou arrête l'animation ; calcule un chemin si nécessaire. |
| `stop_robot` | 489-494 | Annule l'événement `after` et remet le bouton à l'état initial. |
| `move_robot_step` | 496-527 | Avance le robot d'une case, redessine, replanifie l'étape suivante. |
| `recalculate_dynamic_path` | 529-548 | Recalcule depuis la position courante et remplace le chemin. |
| `reset_grid` | 550-563 | Vide la grille, remet départ/arrivée et les métriques à zéro. |

### A.3 Dépendances et lancement

- **FAIT** : uniquement la bibliothèque standard — `heapq`, `time`, `tkinter` (`ttk` inutilisé).
- **FAIT** : commande de lancement `python3 robot_pathfinding.py` ; tkinter est disponible dans l'environnement testé.
- **FAIT** : aucune dépendance externe, aucun fichier de configuration, aucune ressource.
- **HYPOTHÈSE** : sur une Fedora sans `python3-tkinter`, l'import échoue ; à vérifier sur la machine de démonstration.
- **FAIT** : aucun test, aucun README, aucun `requirements.txt`, aucun script de démonstration.

### A.4 Architecture

- **FAIT** : un seul objet contient le modèle (`self.grid`, `self.current_path`), la vue (`self.canvas`) et le contrôle (boutons, événements). Il n'y a pas de séparation modèle/vue.
- **FAIT** : l'état du chemin est dupliqué entre `self.current_path` (liste de cases) et les cases `PATH` de `self.grid`. Toute désynchronisation produit les bugs des constats F-004, F-005, F-008 et F-009.

---

## B. Conformité à l'énoncé

Sources : `projet_PA.md:41-72` (Thème 2), `projet_PA.md:115-130` (interface et exécution), `projet_PA.md:163-193` (rapport et date), précisions de l'encadrant dans `AGENTS.md:13-14`.

| Exigence | Statut | Preuve (fonction:ligne) | Manque |
|---|---|---|---|
| Interface graphique avec grille | Présent | `setup_ui:106-117`, `draw_grid:310-348` | Grille figée 20×20, non redimensionnable. |
| Robot affiché | Partiel | `draw_grid:321-331`, `move_robot_step:518-524` | Au départ, la case est `START` (🚩) ; le 🤖 n'apparaît qu'après le premier déplacement. |
| Destination affichée | Présent | `__init__:56-61`, `draw_grid:324-326` | Aucun message si destination isolée. |
| Obstacles affichés | Présent | `draw_grid:319-320`, `modify_cell:369-379` | Aucun obstacle aléatoire. |
| Chemin tracé en **ligne** reliant robot et destination | **Absent** | `draw_grid:327-328` colorie des cases `PATH` | Aucun `create_line` dans le fichier (grep : 0 occurrence). C'est une exigence explicite (`projet_PA.md:46-47`). |
| N1 — chemin valide, obstacles fixes | Présent (statique) | `run_astar:400-440`, `calculate_path:442-462` | Valide au moment du calcul seulement ; pas de revalidation pendant le déplacement. |
| N2 — apparition/disparition d'obstacles pendant le déplacement | Partiel | `modify_cell:369-379`, `on_drag:362-365` | Uniquement manuel au clic ; aucune apparition temporisée ; la disparition ne déclenche pas de recalcul (F-007). |
| N2 — recalcul si chemin bloqué et mise à jour de la ligne | Partiel | `modify_cell:377-379`, `recalculate_dynamic_path:529-548` | Recalcul seulement si la case cliquée est dans `current_path` ; échec de recalcul = chemin périmé (F-004) ; ligne absente. |
| N3 — plus court chemin | Présent (4 directions) | `heuristic:397-398`, `run_astar:400-440` | Manhattan admissible avec 4 voisins ; optimalité empirique, garantie formelle fragilisée par F-010. 8 directions non implémentées mais optionnelles. |
| N3 — temps de calcul borné | **Absent** | `run_astar:400-440` | Aucune deadline, aucun paramètre, aucun comportement à l'expiration (F-003). |
| N3 — recalcul optimal si nécessaire | Partiel | `modify_cell:375-379` | Une disparition d'obstacle ne déclenche jamais de recalcul (F-007) ; clé f non mise à jour (F-010). |
| N3 — affichage actualisé | Partiel | `recalculate_dynamic_path:537-544`, `draw_grid:310-348` | Mise à jour par redessin complet, pas de ligne, et état périmé en cas d'échec. |
| Comparer les méthodes (temps, longueur, cases explorées) | Absent | `update_metrics_display:464-469` | Une seule méthode (A*) et une seule exécution ; aucune comparaison BFS/Dijkstra/Greedy (F-015). |
| Code exécutable et démontrable en direct | Partiel | `main:566-569`, syntaxe OK | Lance, mais grille 20×20, pas de scénario reproductible, pas de tests, dépendance à l'affichage Tk. |
| Grande grille 100×100 minimum (encadrant) | **Absent** | `ROWS, COLS = 20, 20` (`:17`), canvas 640×640 (`:110-117`) | Dimensions codées en dur, `CELL_SIZE=32`, fenêtre non redimensionnable (`:50-52`) (F-002). |
| Obstacles aléatoires (encadrant) | **Absent** | `modify_cell:367-395` | Aucun `random`, aucune graine, aucun générateur de carte (F-006). |
| Limite de temps paramétrable, défaut 100 ms (encadrant) | **Absent** | `run_astar:400-440`, `setup_ui:217-257` | Aucun champ, aucun slider, aucune constante de temps (F-003). |
| 8 directions au choix (encadrant) | Non implémenté, choix licite | `run_astar:423-424` | 4 voisins seulement ; acceptable car « au choix », à justifier dans le rapport (F-024). |

**Synthèse conformité** : N1 est atteignable sauf pour le tracé en ligne ; N2 est partiel et fragile ; N3 est impossible en l'état faute de borne de temps et de recalcul systématiquement optimal. La grande grille et les obstacles aléatoires manquent.

---

## C. Justesse algorithmique

- **FAIT — algorithme** : A* sur grille, 4 voisins (`run_astar:423-424`), coût unitaire (`tentative_g = g_score[current] + 1`, `:429`).
- **FAIT — heuristique** : distance de Manhattan (`:397-398`). Avec 4 directions et coût 1, elle est admissible et cohérente. Aucun problème de coins ni de coupe de diagonale puisque les diagonales ne sont pas utilisées.
- **FAIT — diagonales** : absentes. Si on les ajoute, Manhattan devient inadmissible ; il faudra une octile (`max(dr,dc) + (√2−1)·min(dr,dc)`) et un coût √2 (F-024).
- **FAIT — liste ouverte** : `heapq` pour le tas (`:404-405`, `:437`), mais le test d'appartenance est une liste en compréhension (`:436`), donc O(n) par voisin. Il n'y a pas de `decrease-key` : quand un nœud déjà présent est amélioré, `g_score`/`f_score` sont mis à jour (`:430-435`) mais **la clé dans le tas reste l'ancienne**. `f_score` n'est utilisé que pour l'insertion.
- **FAIT — pas de closed set** : aucun ensemble de nœuds fermés (`:404-437`). Un nœud peut être réinséré après avoir été dépilé si son `g` s'améliore, et `explored_count` compte des dépilements, pas des nœuds uniques.
- **FAIT — test d'optimalité empirique** : copie exacte de `run_astar` exécutée sur 3 000 grilles 20×20 aléatoires (25 % d'obstacles, départ (0,0), arrivée (19,19)), comparaison à un BFS : **0 divergence de longueur**. Résultat rassurant, mais il ne prouve pas l'optimalité avec des clés de tas périmées.
- **HYPOTHÈSE — optimalité formelle** : une clé f obsolète peut retarder un nœud et faire dépiler l'arrivée avant lui. Aucun contre-exemple trouvé en 3 000 tirages ; à couvrir par un test exhaustif sur petites grilles ou par la correction F-010.
- **FAIT — aucun chemin** : `run_astar` retourne `None` après épuisement du tas (`:439-440`). `calculate_path` met seulement `path_length = 0` (`:458-459`) et **ne vide pas** `current_path` ni les cases `PATH`.
- **FAIT — départ = arrivée** : A* dépile immédiatement le départ (`:414-421`) et retourne un chemin vide `[]`. `calculate_path` teste `if path:` (`:452`), donc un chemin vide est traité comme un échec, avec longueur 0 et chemin périmé possible. Pas de crash.
- **FAIT — destination bloquée** : impossible de poser un obstacle sur `self.end` via l'interface (`modify_cell:370-373`), mais on peut l'encercler. A* retourne alors `None`, sans message ni nettoyage (F-009).
- **FAIT — validité du chemin dans le temps** : A* ne traverse que les cases différentes de `OBSTACLE` (`:427-429`). En revanche, `move_robot_step` ne vérifie jamais que `next_step` est libre (`:516-524`) ; un chemin périmé fait traverser l'obstacle et écrase la case (F-004/F-005).
- **FAIT — départ du calcul** : `calculate_path` part de `self.robot_pos` (`:448`), ce qui est correct après un déplacement partiel.
- **FAIT — marqueurs** : `START`, `END`, `PATH`, `ROBOT` sont traversables ; seul `OBSTACLE` bloque. Cohérent.

---

## D. Dynamique

- **FAIT — détection** : le seul déclencheur est `modify_cell` (`:377-379`) : si `self.is_moving` et si la case cliquée est dans `self.current_path`, appel de `recalculate_dynamic_path`.
- **FAIT — recalcul depuis la position courante** : `recalculate_dynamic_path` appelle `run_astar(self.robot_pos, self.end)` (`:530`). Correct.
- **FAIT — obstacle sur la case suivante** : la case est dans `current_path`, donc le recalcul est déclenché avant le pas suivant. Cas nominal couvert.
- **FAIT — obstacle sur la destination** : interdit par l'interface (`:370-373`) ; aucun test de « destination atteignable » n'est affiché.
- **FAIT — disparition** : une case `OBSTACLE` retirée ne peut pas être dans `current_path` (le chemin évite les obstacles au moment du calcul), donc `(r,c) in self.current_path` est faux et **aucun recalcul** n'a lieu (F-007). Le chemin reste valide mais non optimal, ce qui contredit N3.
- **FAIT — obstacle posé à l'arrêt** : `is_moving` est faux, donc aucun recalcul (F-005). `toggle_robot_movement` ne recalcule que si `current_path` est vide (`:473-481`) ; l'animation suivra l'ancien chemin à travers le nouvel obstacle.
- **FAIT — échec de recalcul** : `recalculate_dynamic_path` ne vide `current_path` que si un chemin est trouvé (`:534-546`). En cas d'échec, le robot continue sur l'ancien chemin, traverse l'obstacle et `move_robot_step` ne contrôle pas la case (`:516-524`) (F-004).
- **FAIT — oscillations** : aucune détection ni hystérésis. En marche nominale, `current_path.pop(0)` empêche les boucles, mais un chemin périmé ou des recalculs répétés peuvent produire des allers-retours. Aucun test.
- **FAIT — aléatoire reproductible** : aucun module `random`, aucune graine, aucun scénario (F-006).
- **FAIT — thread d'interface** : tous les A* sont exécutés synchroniquement dans le thread Tk — `calculate_path:448`, `toggle_robot_movement:474`, `move_robot_step:505`, `recalculate_dynamic_path:530` (F-012). Sur 100×100, l'interface gèle pendant le calcul.
- **FAIT — déplacement du départ/arrivée** : `modify_cell:381-393` met à jour `start`/`end`/`robot_pos` mais ne vide ni `current_path` ni les cases `PATH` (F-008).
- **FAIT — arrivée atteinte** : `move_robot_step:500-502` arrête l'animation ; la case d'arrivée reste `END`. Correct.

---

## E. Temps borné (N3)

- **FAIT — aucune borne** : `run_astar` boucle tant que `open_set` n'est pas vide (`:410`) ou jusqu'à l'arrivée (`:414`). Aucun paramètre de temps, aucun compteur d'itérations, aucune constante `TIMEOUT`.
- **FAIT — comportement à l'expiration** : inexistant, puisqu'il n'y a pas d'expiration. Le pire cas est l'exploration complète de la grille (`:439`).
- **FAIT — valeur en dur** : aucune valeur de temps nulle part ; le seul réglage temporel est la vitesse d'animation (`speed_ms`, `:67`, `:290-292`, slider `:201-215`), qui n'a rien à voir avec la borne de calcul.
- **HYPOTHÈSE — risque à 100×100** : sur une copie exacte de l'algorithme, avec 10 % d'obstacles, départ (0,0), arrivée (99,99), la recherche prend **95,7 ms** et explore 8 090 nœuds ; à 20 % d'obstacles sans chemin, **91,1 ms** ; à 30 %, **40,6 ms**. Une grille plus dense ou un matériel plus lent dépassera 100 ms. Mesure hors application et hors dessin.
- **FAIT — mesure affichée** : `elapsed_time` couvre uniquement `run_astar` (`:401`, `:420`, `:439`), pas le nettoyage des `PATH` (`:443-446`) ni `draw_grid` (`:462`) (F-025).
- **Correction attendue** : paramètre `deadline_ms` (défaut 100), vérification périodique (toutes les 256 expansions), retour d'un chemin partiel ou d'un statut « délai dépassé », calcul dans un thread séparé avec mise à jour Tk via `queue` (F-003, F-012).

---

## F. Performance sur grande grille (100×100 et plus)

| Goulot | Preuve | Effet attendu | Constat |
|---|---|---|---|
| Test d'appartenance O(n) à la liste ouverte | `run_astar:436` | Chaque voisin parcourt toute la liste ; quadratique sur 10 000 cases | F-010 |
| Absence de `closed set` | `run_astar:404-437` | Ré-expansions, nœuds explorés gonflés | F-011 |
| Nettoyage du chemin par double boucle | `calculate_path:443-446`, `recalculate_dynamic_path:537-540` | 10 000 lectures par recalcul, négligeable devant A* mais inutile | F-013/F-017 |
| Redessin complet du canvas | `draw_grid:310-348`, appelé à chaque pas (`:526`) et recalcul (`:544`) | 10 000 rectangles + symboles recréés par pas ; Tk devient lent | F-013 |
| Grille et canvas figés | `:17-18`, `:50-52`, `:110-117` | Impossible de passer à 100×100 sans changer la taille de cellule et la fenêtre | F-002 |
| Calcul sur le thread Tk | `:448`, `:474`, `:505`, `:530` | Gel de l'interface pendant 40 à 100 ms et plus | F-012 |
| Tas avec clés périmées | `:430-437` | Ordre d'exploration dégradé | F-010 |

Mesures réalisées sur copie exacte de `run_astar` (pas sur l'application), Python 3.14.8, grille 100×100, départ (0,0), arrivée (99,99), obstacles uniformes :

| Densité d'obstacles | Temps | Nœuds explorés | Chemin |
|---:|---:|---:|---:|
| 10 % | 95,7 ms | 8 090 | 198 |
| 20 % | 91,1 ms | 7 985 | aucun |
| 30 % | 40,6 ms | 3 436 | 204 |

- **FAIT** : à 10 % d'obstacles, la borne de 100 ms est déjà presque atteinte sur cette machine.
- **HYPOTHÈSE** : avec le redessin et l'interface, la latence perçue sera supérieure ; à mesurer dans l'application (F-025).
- **HYPOTHÈSE** : un tas avec `decrease-key` (ou un `dict` de positions + `heapq` avec entrées obsolètes ignorées) et un `closed set` diviseront typiquement le temps par 2 à 5 sur 100×100 ; à mesurer.

---

## G. Qualité

- **FAIT — cause racine des bugs dynamiques** : `self.current_path` et les cases `PATH` sont deux sources de vérité. Aucune fonction unique ne garantit « chemin vide ⇒ aucune case PATH, robot immobile ». Les échecs laissent les deux incohérents (F-004, F-005, F-008, F-009).
- **FAIT — code mort / inutilisé** : `ttk` importé (`:12`) jamais utilisé ; `f_score` (`:408`, `:433`) n'est lu que pour l'insertion dans le tas ; `explored_count` n'est pas un compteur de nœuds uniques.
- **FAIT — duplication** : le nettoyage des `PATH` et le marquage du chemin sont recopiés entre `calculate_path:443-457` et `recalculate_dynamic_path:537-543` (F-017).
- **FAIT — absence de tests** : aucun fichier de test, aucun script de vérification, aucun scénario. Les cas départ=arrivée, destination isolée, recalcul impossible ne sont pas couverts (F-016).
- **FAIT — ambiguïté `if path:`** : un chemin vide (départ=arrivée) et un échec sont confondus (`calculate_path:452`, `recalculate_dynamic_path:534`) (F-014).
- **FAIT — aucune gestion d'erreur** : pas de `try/except` autour de Tk, du canvas ou de A*. Une exception dans `after` peut arrêter l'animation sans message.
- **HYPOTHÈSE — polices/emojis** : `Segoe UI` (`:87`, `:96`) et les emojis 🚩🎯🤖 (`:323`, `:326`, `:331`) ne sont pas garantis sous Fedora/Tk ; risque de carrés vides en démonstration (F-019).
- **FAIT — style** : indentation de 2 espaces au lieu de 4, lignes parfois longues, pas de typage ni de docstring sur les méthodes publiques ; lisible pour l'équipe mais non conforme PEP 8 (F-023).
- **FAIT — pas de README** : la commande de lancement et la dépendance tkinter ne sont documentées nulle part (F-016).
- **FAIT — `if cell:`** (`on_click:359`) : un tuple `(0,0)` est vrai, donc pas de bug ; à ne pas compter comme défaut.
- **FAIT — `reset_grid`** : ne réinitialise ni le mode d'édition ni la vitesse ; le slider et les boutons restent dans leur état précédent (F-022).

---

## H. Mesures pour le rapport

| Mesure | Existe | Preuve | Manque |
|---|---|---|---|
| Temps de calcul | Oui, une exécution | `run_astar:401`, `:420`, `:439` ; affiché `:465` | Moyenne sur N tirages, écart-type, exclusion du dessin, latence totale. |
| Cases explorées | Oui, dépilements | `:412`, `:450`, `:466` | Nœuds uniques, comparaison entre algorithmes. |
| Longueur du chemin | Oui, nombre de cases | `:454`, `:468` | Longueur géométrique, chemin optimal de référence, taux de succès. |
| Comparaison de méthodes | Non | `update_metrics_display:464-469` | BFS, Dijkstra, Greedy, A* avec/sans closed set, tableau de résultats. |
| Recalculs dynamiques | Non | — | Nombre de recalculs, temps par recalcul, cas d'échec. |
| Reproductibilité | Non | — | Graine, densité, dimensions, script de benchmark. |
| Export | Non | — | CSV/JSON ; attention, `.gitignore` ignore `*.csv` (`.gitignore:4`). |
| Tests | Non | — | Jeu de scénarios et résultats attendus. |

**Pour le rapport (3 pages)** : produire un tableau A* / BFS / Dijkstra / Greedy sur 3 densités × 100×100, avec temps moyen, longueur, nœuds explorés, taux de succès, et une courbe temps vs taille. Les métriques actuelles ne suffisent pas.

---

## Constats détaillés

### P0 — bloquants pour l'énoncé (5)

**F-001 — Le chemin n'est pas tracé en ligne** · P0 · `draw_grid:327-348`, `calculate_path:455-457` · **FAIT**
- Preuve : les cases `PATH` sont remplies en orange (`:327-328`) ; aucun `create_line` dans le fichier.
- Correction : ajouter un `canvas.create_line` passant par les centres des cases du chemin, avec `smooth=False`, épaisseur et couleur dédiées, redessiné après chaque recalcul.
- Coût : **M**.

**F-002 — Grille 20×20 codée en dur, pas de 100×100** · P0 · `:17-18`, `:50-52`, `:110-117` · **FAIT**
- Preuve : `ROWS, COLS = 20, 20`, `CELL_SIZE = 32`, fenêtre `1020x700` non redimensionnable.
- Correction : passer `ROWS/COLS` en paramètres, calculer `CELL_SIZE = min(largeur, hauteur) // max(ROWS, COLS)`, adapter la géométrie et rendre la fenêtre redimensionnable.
- Coût : **M**.

**F-003 — Aucun temps de calcul borné** · P0 · `run_astar:400-440`, `calculate_path:448` · **FAIT**
- Preuve : la boucle ne s'arrête qu'à l'arrivée ou quand le tas est vide ; aucun paramètre de deadline.
- Correction : ajouter `deadline_ms` (défaut 100) vérifié toutes les 256 expansions, retourner un statut `timeout` et un chemin partiel ou le meilleur nœud courant, afficher ce statut.
- Coût : **M**.

**F-004 — Recalcul échoué : chemin périmé et robot qui traverse l'obstacle** · P0 · `recalculate_dynamic_path:534-546`, `move_robot_step:516-524` · **FAIT**
- Preuve : `current_path` n'est remplacé que si `path` est non nul ; `move_robot_step` ne teste jamais `self.grid[next_step]`.
- Correction : sur échec, vider `current_path`, effacer les `PATH`, arrêter l'animation et afficher « destination inaccessible » ; avant chaque pas, refuser toute case `OBSTACLE` et recalculer.
- Coût : **M**.

**F-005 — Chemin périmé si l'obstacle est posé à l'arrêt ou après « Calculer »** · P0 · `modify_cell:369-379`, `toggle_robot_movement:471-485` · **FAIT**
- Preuve : le recalcul n'a lieu que si `is_moving` ; le démarrage ne recalcule que si `current_path` est vide, sans vérifier sa validité.
- Correction : invalider `current_path` à toute modification de la grille et revalider le chemin (ou recalculer) avant de démarrer l'animation.
- Coût : **S**.

### P1 — importants (9)

**F-006 — Aucun obstacle aléatoire, aucune graine** · P1 · `__init__:55-61`, `modify_cell:367-395` · **FAIT**
- Preuve : aucun `random`, aucun générateur de carte, aucune graine ; seuls les clics créent des obstacles.
- Correction : ajouter un bouton « grille aléatoire » avec densité et graine affichée, et un mode « obstacles dynamiques » tirés périodiquement.
- Coût : **M**.

**F-007 — La disparition d'un obstacle ne déclenche aucun recalcul** · P1 · `modify_cell:375-379` · **FAIT**
- Preuve : un obstacle retiré ne peut pas être dans `current_path`, donc la condition `(r,c) in self.current_path` est fausse.
- Correction : après toute modification, si le chemin courant existe et que la case modifiée est un obstacle retiré, recalculer pour restaurer l'optimalité (N3).
- Coût : **S**.

**F-008 — Déplacer départ ou arrivée laisse un chemin périmé** · P1 · `modify_cell:381-393` · **FAIT**
- Preuve : `start`/`end`/`robot_pos` changent, mais `current_path` et les cases `PATH` restent.
- Correction : invalider `current_path`, effacer les `PATH` et recalculer (ou exiger « Calculer ») après déplacement du départ ou de l'arrivée.
- Coût : **S**.

**F-009 — Aucun chemin : pas de message, état non nettoyé** · P1 · `calculate_path:452-459` · **FAIT**
- Preuve : seul `path_length = 0` est mis à jour ; `current_path` et les cases `PATH` restent, aucune alerte utilisateur.
- Correction : vider `current_path`, effacer les `PATH`, afficher « Aucun chemin » et désactiver le bouton d'animation tant qu'aucun chemin valide n'existe.
- Coût : **S**.

**F-010 — Liste ouverte : appartenance O(n) et clés f périmées** · P1 · `run_astar:430-437` · **FAIT** (impact optimalité : **HYPOTHÈSE**)
- Preuve : `(nr, nc) not in [i[1] for i in open_set]` parcourt toute la liste ; une amélioration d'un nœud déjà présent ne réinsère pas la nouvelle clé.
- Correction : utiliser un `dict` `open_pos` ou pousser une nouvelle entrée à chaque amélioration et ignorer les entrées obsolètes au dépilement ; garantir ainsi une clé f à jour.
- Coût : **M**.

**F-011 — Absence de closed set, ré-expansions** · P1 · `run_astar:404-437` · **FAIT**
- Preuve : aucun ensemble de nœuds fermés ; un nœud dépilé peut être réinséré et re-dépilé.
- Correction : ajouter un `closed` (ou ignorer une entrée si `g` dépilé > `g_score` courant) et compter les nœuds uniques explorés.
- Coût : **M**.

**F-012 — A* exécuté sur le thread Tk** · P1 · `calculate_path:448`, `toggle_robot_movement:474`, `move_robot_step:505`, `recalculate_dynamic_path:530` · **FAIT**
- Preuve : tous les appels à `run_astar` sont synchrones dans les callbacks Tk ; aucun `threading`, aucune `queue`.
- Correction : déplacer le calcul dans un `threading.Thread` ou un `concurrent.futures.ThreadPoolExecutor`, publier le résultat via `queue.Queue` et ne toucher au canvas que dans le thread principal.
- Coût : **L**.

**F-013 — Redessin complet du canvas à chaque pas** · P1 · `draw_grid:310-348`, `move_robot_step:526-527` · **FAIT** (impact 100×100 : **HYPOTHÈSE**)
- Preuve : `delete("all")` puis recréation de toutes les cases et symboles à chaque étape.
- Correction : conserver les identifiants d'items et ne mettre à jour que les cases modifiées (robot, case quittée, chemin), ou dessiner la grille une fois et déplacer un item robot.
- Coût : **M**.

**F-014 — Départ = arrivée traité comme un échec** · P1 · `run_astar:414-421`, `calculate_path:452` · **FAIT**
- Preuve : A* retourne `[]` ; `if path:` est faux, donc l'application affiche 0 case et peut conserver un ancien chemin.
- Correction : distinguer `path is None` (échec) de `path == []` (déjà arrivé) ; afficher « Robot déjà à destination » et arrêter proprement.
- Coût : **S**.

### P2 — bonus et finition (13)

**F-015 — Aucune comparaison de méthodes ni agrégation** · P2 · `update_metrics_display:464-469` · **FAIT**
- Preuve : une seule mesure A*, une seule exécution, pas de BFS/Dijkstra/Greedy.
- Correction : ajouter un mode benchmark qui exécute A*, BFS, Dijkstra et Greedy sur la même grille et affiche temps, longueur et nœuds explorés.
- Coût : **L**.

**F-016 — Aucun test, aucun README** · P2 · racine du projet · **FAIT**
- Preuve : seuls `robot_pathfinding.py`, `projet_PA.md`, `AGENTS.md`, `.gitignore` ; aucun `tests/`, aucun `README`.
- Correction : créer `tests/` avec des tests de `run_astar` (chemin valide, aucun chemin, départ=arrivée, densités) et un README de lancement.
- Coût : **M**.

**F-017 — Duplication du nettoyage et du marquage du chemin** · P2 · `calculate_path:443-457`, `recalculate_dynamic_path:537-543` · **FAIT**
- Preuve : les deux blocs parcourent la grille et marquent les `PATH` presque à l'identique.
- Correction : extraire `clear_path_cells()` et `apply_path(path)` utilisées par les deux méthodes.
- Coût : **S**.

**F-018 — Robot invisible au départ** · P2 · `__init__:58-61`, `draw_grid:321-331` · **FAIT**
- Preuve : la case de départ vaut `START` (🚩) ; `ROBOT` n'est écrit qu'après le premier pas (`:522-524`).
- Correction : dessiner le robot sur la case de départ (superposition 🤖/drapeau) ou utiliser un marqueur `ROBOT` dès l'initialisation.
- Coût : **S**.

**F-019 — Polices et emojis non garantis sous Fedora/Tk** · P2 · `setup_ui:87`, `:96`, `draw_grid:323-331` · **HYPOTHÈSE**
- Preuve : `Segoe UI` est une police Windows ; les emojis dépendent des fontes installées.
- Correction : tester le rendu sur la machine de démonstration, prévoir une police de repli (`DejaVu Sans`) et des symboles ASCII si nécessaire.
- Coût : **S**.

**F-020 — Longueur en cases, pas en distance, pas d'export** · P2 · `calculate_path:454`, `update_metrics_display:467-469` · **FAIT**
- Preuve : `path_length = len(path)` ; aucune somme de distances, aucun export.
- Correction : calculer la longueur géométrique (1 par pas orthogonal, √2 si diagonales) et ajouter un export CSV/JSON des mesures.
- Coût : **S**.

**F-021 — `f_score` et nœuds explorés non représentatifs** · P2 · `run_astar:408`, `:412`, `:433`, `:436` · **FAIT**
- Preuve : `f_score` n'est jamais relu ; `explored_count` compte les dépilements, doublons compris.
- Correction : supprimer `f_score` ou l'utiliser réellement, et compter les nœuds uniques via le closed set.
- Coût : **S**.

**F-022 — `reset_grid` ne réinitialise pas mode et vitesse** · P2 · `reset_grid:550-563` · **FAIT**
- Preuve : seuls grille, positions, chemin et métriques sont remis à zéro.
- Correction : remettre `mode = "obstacle"`, `speed_slider.set(200)` et `speed_ms = 350`, puis rafraîchir les boutons.
- Coût : **S**.

**F-023 — Style non PEP 8, documentation partielle** · P2 · `robot_pathfinding.py:45-563` · **FAIT**
- Preuve : indentation de 2 espaces, lignes longues, pas de typage, docstrings rares.
- Correction : passer à 4 espaces et ajouter des docstrings courtes sur les méthodes publiques, sans changer le comportement.
- Coût : **S**.

**F-024 — Heuristique Manhattan liée aux 4 directions** · P2 · `heuristic:397-398`, `run_astar:423-424` · **FAIT**
- Preuve : Manhattan est admissible pour 4 voisins ; elle ne le serait plus avec des diagonales.
- Correction : documenter le choix 4 directions dans le rapport ; si les diagonales sont ajoutées, passer à l'octile et à un coût √2.
- Coût : **S**.

**F-025 — Le temps affiché exclut le nettoyage et le dessin** · P2 · `calculate_path:443-462`, `update_metrics_display:465` · **FAIT** (latence réelle : **HYPOTHÈSE**)
- Preuve : les chronomètres sont dans `run_astar` uniquement ; `draw_grid` est appelé après.
- Correction : mesurer aussi la durée totale du callback et afficher « calcul » et « latence » séparément.
- Coût : **S**.

**F-026 — Aucun scénario de démonstration sauvegardé** · P2 · racine du projet · **FAIT**
- Preuve : aucune sauvegarde/chargement de grille ni script de démo.
- Correction : ajouter un format JSON de scénario (dimensions, obstacles, départ, arrivée, graine) et 3 scénarios prêts pour la soutenance.
- Coût : **M**.

**F-027 — Rapport et support de démonstration absents** · P2 · racine du projet · **FAIT**
- Preuve : aucun fichier de rapport ni de script de présentation.
- Correction : rédiger le rapport de 3 pages (algorithmes, structures, optimisations, tests, limites) et une fiche de démonstration de 10 minutes.
- Coût : **M**.

**F-028 — `run_astar` reçoit la grille mais borne avec `ROWS`/`COLS` globaux** · P1 · `pathfinding.py` (`run_astar`), `config.py:3` · **FAIT** (constat LOT 0, non corrigé)
- Preuve : après extraction, `run_astar(grid, start_node, end_node)` itère sur la grille reçue mais teste les bornes avec les constantes globales `ROWS`/`COLS`. Un appel avec une grille d'une autre taille lirait des index hors de la grille ou ignorerait des cases valides.
- Origine : comportement déjà présent dans `run_astar:423-427` (`self.grid` + `ROWS/COLS`) ; l'extraction ne l'a pas modifié.
- Correction : déduire les bornes de `len(grid)` et `len(grid[0])`, ou passer les dimensions en paramètre.
- Coût : **S**.

**F-029 — Fenêtre figée, grille non redimensionnable** · P1 · `ui.py:117-129,198-208` · **FAIT**
- Preuve : `root.resizable(False, False)` et une taille de case calculée une seule fois au démarrage dans `ui.py` via `cell_size()`. Agrandir la fenêtre n'agrandit pas la grille ; la barre latérale de 340 px ne défile pas et ses contrôles ne tiennent pas en hauteur sur un petit écran.
- Correction : fenêtre redimensionnable et maximisable ; `fit_cells` recalcule une taille de case entière, jamais sous `MIN_CELL_SIZE`, avec des marges de centrage, depuis la zone disponible. Barre latérale fixe d'environ 220 px avec défilement vertical ; taille minimale de fenêtre.
- Coût : **M**.

**F-030 — Tas A* : à f égal, le plus petit g passe d'abord** · P1 · `pathfinding.py:47,101-108` · **FAIT**
- Preuve : le tas trie `(f, g, case)` ; à f égal, le plus PETIT g est dépilé d'abord, ce qui développe les nœuds proches du départ avant ceux proches de l'arrivée.
- Correction : inverser la seconde clé (`-g`) pour dépiler le plus grand g à f égal, sans changer l'optimalité.
- Coût : **S**.

**F-031 — Le tirage aléatoire dépend de la position du robot** · P1 · `simulation.py:140-152` · **FAIT**
- Preuve : `random_obstacle_changes` retire le robot et l'arrivée de la liste AVANT `rng.sample`, donc la case tirée dépend de la position du robot.
- Correction : tirer dans la liste COMPLÈTE des cases libres et des obstacles, robot et arrivée inclus, puis écarter robot et arrivée du résultat.
- Coût : **S**.

**F-032 — Déplacer une extrémité efface le marqueur de l'autre** · P1 · `ui.py:1003-1025` · **FAIT**
- Preuve : `ui.modify_cell`, mode `start`, met à `EMPTY` la case de `old_robot` ; si le robot est à l'arrivée, c'est la case `END`. Symétriquement, le mode `end` efface la case du robot quand il est sur l'ancienne arrivée.
- Correction : restaurer `END` sur l'ancienne case du robot (mode `start`) et `ROBOT` sur la case quittée par l'arrivée (mode `end`).
- Coût : **S**.

**F-033 — Une case libérée hors des voisins directs n'est jamais exploitée** · P1 · `simulation.py:183-207`, `ui.py:829-843` · **FAIT**
- Preuve : `disappearance_needs_replan` ne regarde que les voisins directs d'une case libérée ; un mur percé près du robot avec un long détour en cours n'est pas détecté. Le chemin reste valide mais plus long, contraire à « recalcul optimal si nécessaire » de l'énoncé N3.
- Décision d'équipe : recalculer à chaque tick où au moins une case est libérée, tant qu'un chemin courant existe (voir la mesure avant/après dans `audit/CHANGES.md`).
- Coût : **S**.

**F-034 — Timeout avec chemin partiel vide : le robot s'arrête dans une poche** · P1 · `ui.py:1203-1219`, `simulation.py:210-238` · **HYPOTHÈSE**
- Preuve : au timeout, si le chemin partiel est vide, `refreshed_path` invalide le chemin et `move_robot_step` arrête le robot sans progrès, par exemple dans une poche d'un mur en U.
- Décision d'équipe : relancer la recherche avec une limite plus large, puis s'arrêter avec « Temps de calcul insuffisant » si le plafond est atteint sans chemin.
- Coût : **S**.

---

### Principes

- Un lot = 1 à 3 constats maximum, un commit par lot, tests exécutés avant commit.
- Aucune refactorisation hors périmètre ; le code doit rester explicable en direct.
- Gel des fonctionnalités le **3 décembre 2026** ; après cette date, uniquement corrections de bugs et préparation de la soutenance.
- Remise le **10 décembre 2026**.

### Rôles

| Rôle | Personne | Périmètre |
|---|---|---|
| A — Algorithmes | à désigner | A*, tas, closed set, deadline, comparaison BFS/Dijkstra/Greedy, métriques. |
| I — Interface | à désigner | Canvas, tracé en ligne, grille 100×100, rendu incrémental, ergonomie. |
| S — Simulation et tests | à désigner |État du chemin, dynamique, obstacles aléatoires, scénarios, tests, mesures, rapport. |

### Lots ordonnés

| Lot | Constats | Objectif | Responsable | Support | Dates |
|---:|---|---|---|---|---|
| 1 | F-002, F-004, F-005 | Grille paramétrable 100×100 + état du chemin fiable (invalidation, échec, contrôle de la case suivante) | I / S | A | 14-18 nov. |
| 2 | F-001, F-008, F-009 | Tracé en ligne, invalidation au déplacement départ/arrivée, message « aucun chemin » | I / S | A | 17-21 nov. |
| 3 | F-003, F-010, F-011 | Deadline 100 ms, tas avec clés à jour, closed set | A | S | 19-23 nov. |
| 4 | F-012, F-013, F-014 | Calcul hors thread Tk, rendu incrémental, cas départ=arrivée | A / I | S | 22-26 nov. |
| 5 | F-006, F-007, F-025 | Obstacles aléatoires avec graine, recalcul à la disparition, mesure de latence | S | A | 24-27 nov. |
| 6 | F-015, F-020, F-021 | Benchmark A*/BFS/Dijkstra/Greedy, longueur géométrique, nœuds uniques | A | S | 26-29 nov. |
| 7 | F-016, F-026, F-027 | Tests automatisés, scénarios de démo, rapport 3 pages | S | A / I | 27-30 nov. |
| 8 | F-017, F-018, F-019 | Déduplication du chemin, robot visible au départ, polices/emojis | I | S | 29 nov.-1 déc. |
| 9 | F-022, F-023, F-024 | Reset complet, style/docstrings, justification 4 directions | I | A | 1-3 déc. |

### Jalons

| Date | Jalon |
|---|---|
| 14-16 nov. | Audit validé par l'équipe ; lots 1 et 2 démarrés. |
| 21 nov. | Démo interne : grille 100×100, chemin en ligne, recalcul sur obstacle. |
| 26 nov. | Démo interne : deadline, thread, rendu fluide. |
| 30 nov. | Tous les P0 et P1 fermés ; tests et benchmark disponibles. |
| 3 déc. | **Gel des fonctionnalités** ; seuls les P2 de finition sont terminés ou abandonnés. |
| 4-9 déc. | Intégration, répétition de la soutenance, vérification sur machine Fedora, rapport final. |
| 10 déc. | **Remise** du code, du rapport et des éléments d'exécution. |

### Risques et parades

- **Thread Tk** (F-012) : risque de mise à jour du canvas hors thread principal ; parade : file `queue` et un seul point de mise à jour dans `root.after`.
- **Grande grille** (F-002/F-013) : canvas de 10 000 items ; parade : items réutilisés, grille dessinée une fois, chemin en une seule ligne.
- **Optimalité** (F-010) : risque théorique ; parade : tests comparatifs BFS sur petites grilles et sur 100×100.
- **Démonstration Fedora** (F-019) : polices/emojis ; parade : test sur la machine cible avant le 3 décembre.
- **Temps** : si le lot 3 déborde, conserver la deadline et reporter la comparaison de méthodes (lot 6, P2) ; ne jamais reporter F-001, F-002, F-003, F-004, F-005.