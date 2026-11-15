"""Décisions pures du robot dynamique : aucun import tkinter.

Le module ne modifie jamais la grille : il répond à des questions sur son
état, ce qui rend la logique testable sans interface.
"""

import math

from config import EMPTY, OBSTACLE, PATH, TIME_LIMIT_MS, cell_center
from pathfinding import run_astar

# Voisins orthogonaux : mêmes directions que model.neighbors, sans import
# circulaire (model ne dépend pas de simulation).
_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def is_free(grid, cell):
    """True si la case n'est pas un obstacle."""
    r, c = cell
    return grid[r][c] != OBSTACLE


def path_is_clear(grid, path):
    """True si toutes les cases du chemin sont encore libres."""
    return all(is_free(grid, cell) for cell in path)


def path_distance(path, origin):
    """Longueur géométrique du chemin en cases (F-020).

  Somme des distances euclidiennes entre le robot (`origin`) et chaque case
  du chemin. Sur les 4 directions actuelles chaque pas vaut 1, mais la
  formule reste correcte si des diagonales sont ajoutées (√2 par pas).
    """
    if not path:
        return 0.0
    points = [tuple(origin)] + [tuple(cell) for cell in path]
    return sum(
            math.hypot(b[0] - a[0], b[1] - a[1])
            for a, b in zip(points, points[1:])
    )


def next_free_step(grid, path):
    """Case suivante si elle est libre, sinon None (chemin inutilisable)."""
    if not path:
        return None
    return path[0] if is_free(grid, path[0]) else None


def path_pixels(path, robot_pos, cell_size, offset_x=0, offset_y=0):
    """Points pixels de la ligne : centre du robot puis centres des cases.

  Retourne une liste vide si le chemin est vide, ce qui permet de masquer
  la ligne sans la recréer. Le décalage (F-029) suit le centrage de la grille.
    """
    if not path:
        return []
    cells = [robot_pos]
    for cell in path:
        if cell != cells[-1]:
            cells.append(cell)
    return [
            cell_center(r, c, cell_size, offset_x, offset_y) for r, c in cells
    ]


def path_matches(path, robot_pos, end):
    """True si le chemin part d'une case voisine du robot et finit sur l'arrivée."""
    if not path:
        return False
    dr = abs(path[0][0] - robot_pos[0])
    dc = abs(path[0][1] - robot_pos[1])
    return dr + dc == 1 and path[-1] == end


def path_cells_in(grid):
    """Cases encore marquées PATH : doit toujours rester vide (F-017)."""
    return {
            (r, c)
            for r, row in enumerate(grid)
            for c, value in enumerate(row)
            if value == PATH
    }


def path_state_consistent(grid, path, robot_pos, end):
    """Un seul état de chemin : `current_path`, aucune case PATH (F-017).

  Après invalidation, recalcul, déplacement d'une extrémité ou obstacle
  aléatoire : la grille ne contient aucune case PATH, et un chemin non vide
  relie le robot à l'arrivée en restant libre.
    """
    if path_cells_in(grid):
        return False
    if not path:
        return True
    return path_matches(path, robot_pos, end) and path_is_clear(grid, path)


def no_path_message(path):
    """Message affiché quand A* n'a trouvé aucun chemin, sinon chaîne vide."""
    if path:
        return ""
    return "Aucun chemin : destination inaccessible"


def timeout_message(timed_out):
    """Indicateur affiché quand la limite de calcul est dépassée."""
    if timed_out:
        return "Temps de calcul dépassé"
    return ""


def at_destination(robot_pos, end):
    """True si le robot est déjà sur l'arrivée : aucun calcul n'est nécessaire."""
    return tuple(robot_pos) == tuple(end)


def destination_message(robot_pos, end, path):
    """Message d'état : arrivée immédiate, sinon absence de chemin (F-014)."""
    if at_destination(robot_pos, end):
        return "Robot déjà à destination"
    return no_path_message(path)


def random_obstacle_changes(grid, robot_pos, end, rng, rate):
    """Changements d'un tick d'obstacles aléatoires (F-006), sans Tk.

   `rate` est le nombre de cases tirées par catégorie et par tick. Retourne
   `(cases à bloquer, cases à libérer)` : `rate` cases libres deviennent des
   obstacles et `rate` obstacles redeviennent libres. Le tirage porte sur la
   liste complète (robot et arrivée compris) ; ces deux cases sont ensuite
   écartées du résultat, donc le tirage ne dépend pas de la position du robot.
   Tous les tirages passent par `rng`, donc une même graine
   (`random.Random(graine)`) produit la même suite de changements.
    """
    count = int(rate)
    if count <= 0:
        return [], []

    free_cells = []
    blocked_cells = []
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            if value == OBSTACLE:
                blocked_cells.append((r, c))
            else:
                free_cells.append((r, c))

    protected = {tuple(robot_pos), tuple(end)}
    to_block = [
            cell
            for cell in rng.sample(free_cells, min(count, len(free_cells)))
            if cell not in protected
    ]
    to_free = [
            cell
            for cell in rng.sample(blocked_cells, min(count, len(blocked_cells)))
            if cell not in protected
    ]
    return to_block, to_free


def random_obstacle_field(grid, robot_pos, end, rng, density):
    """Cases à bloquer pour un champ d'obstacles aléatoire (F-006).

  Chaque case libre est bloquée avec la probabilité `density`, sauf le robot et
  l'arrivée. Une même graine produit exactement le même champ.
    """
    cells = []
    if density <= 0:
        return cells
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            if (r, c) == tuple(robot_pos) or (r, c) == tuple(end):
                continue
            if value in (EMPTY, PATH) and rng.random() < density:
                cells.append((r, c))
    return cells


def disappearance_needs_replan(current_path, robot_pos, freed_cells):
    """True si libérer ces cases peut raccourcir le chemin courant (F-007).

  Une case libérée ne sert de raccourci que si elle touche deux cases du
  chemin (robot compris), séparées par au moins 3 pas : passer par elle coûte
  2 pas, donc le gain est positif seulement si le détour actuel est plus long.
  Coût : O(nombre de cases libérées), sans A*. Si False, le chemin reste
  valide et optimal : inutile de le recalculer.
    """
    if not current_path or not freed_cells:
        return False

    positions = [tuple(robot_pos)] + [tuple(cell) for cell in current_path]
    index = {cell: i for i, cell in enumerate(positions)}

    for cell in freed_cells:
        r, c = cell
        hits = [
                index[(r + dr, c + dc)]
                for dr, dc in _STEPS
                if (r + dr, c + dc) in index
        ]
        if len(hits) >= 2 and max(hits) - min(hits) >= 3:
            return True
    return False


def refreshed_path(
        grid,
        robot_pos,
        end,
        path,
        time_limit_ms=TIME_LIMIT_MS,
        search=run_astar,
):
    """Chemin utilisable maintenant, et faut-il le remettre à jour ?

  Si `path` est encore praticable, il est renvoyé tel quel (replanned=False).
  Sinon `search` recalcule depuis `robot_pos` ; en cas d'échec le chemin
  périmé est invalidé et la liste vide est renvoyée (replanned=True).
  `search` a la signature de `run_astar` (F-015 : A*, BFS, Dijkstra, Greedy).

  Retourne (chemin, durée_ms, nœuds_explorés, temps_dépassé, replanned).
  Départ = arrivée : retour immédiat, sans recherche (F-014).
    """
    if at_destination(robot_pos, end):
        return [], 0.0, 0, False, False
    if path and path_is_clear(grid, path):
        return list(path), 0.0, 0, False, False

    fresh, elapsed, explored, timed_out = search(
            grid, robot_pos, end, time_limit_ms
    )
    if fresh:
        return list(fresh), elapsed, explored, timed_out, True
    return [], elapsed, explored, timed_out, True
