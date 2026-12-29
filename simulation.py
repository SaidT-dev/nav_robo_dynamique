"""Décisions pures du robot dynamique : aucun import tkinter.

Le module ne modifie jamais la grille : il répond à des questions sur son
état, ce qui rend la logique testable sans interface.
"""

import math
import time
from collections import deque

from config import (
    EMPTY,
    MAX_RETRY_LIMIT_MS,
    MIN_RETRY_LIMIT_MS,
    OBSTACLE,
    PATH,
    REPAIR_MARGIN,
    REPAIR_MAX_EXPANSIONS,
    TIME_LIMIT_MS,
    cell_center,
)
from pathfinding import run_astar


def block_cells(cell, size, rows, cols):
    """Cases d'un obstacle carré size x size centré sur `cell` (F-035).

  Pour une taille paire, le carré déborde d'une case vers le bas et la droite.
  Les cases hors de la grille sont écartées ; size <= 1 donne la case seule.
    """
    size = max(1, int(size))
    r, c = cell
    low = (size - 1) // 2
    return [
            (r + dr, c + dc)
            for dr in range(-low, size - low)
            for dc in range(-low, size - low)
            if 0 <= r + dr < rows and 0 <= c + dc < cols
    ]


def _expand_blocks(grid, anchors, size, protected):
    """Agrandit chaque case tirée en carré, sans doublon ni case protégée."""
    rows, cols = len(grid), len(grid[0])
    cells = []
    seen = set()
    for anchor in anchors:
        for cell in block_cells(anchor, size, rows, cols):
            if cell not in seen and cell not in protected:
                seen.add(cell)
                cells.append(cell)
    return cells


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


def random_obstacle_changes(grid, robot_pos, end, rng, rate, size=1):
    """Changements d'un tick d'obstacles aléatoires (F-006), sans Tk.

   `rate` est le nombre de cases tirées par catégorie et par tick. Retourne
   `(cases à bloquer, cases à libérer)` : `rate` cases libres deviennent des
   obstacles et `rate` obstacles redeviennent libres. Le tirage porte sur la
   liste complète (robot et arrivée compris) ; ces deux cases sont ensuite
   écartées du résultat, donc le tirage ne dépend pas de la position du robot.
   Tous les tirages passent par `rng`, donc une même graine
   (`random.Random(graine)`) produit la même suite de changements.

   F-035 : avec `size` > 1, chaque case tirée devient un carré size x size
   (posé ou effacé d'un coup). size = 1 garde exactement l'ancien tirage.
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
    if size > 1:
        to_block = [
                cell
                for cell in _expand_blocks(grid, to_block, size, protected)
                if grid[cell[0]][cell[1]] != OBSTACLE
        ]
        to_free = [
                cell
                for cell in _expand_blocks(grid, to_free, size, protected)
                if grid[cell[0]][cell[1]] == OBSTACLE
        ]
    return to_block, to_free


def random_obstacle_field(grid, robot_pos, end, rng, density, size=1):
    """Cases à bloquer pour un champ d'obstacles aléatoire (F-006).

  Chaque case libre est bloquée avec la probabilité `density`, sauf le robot et
  l'arrivée. Une même graine produit exactement le même champ.

  F-035 : avec `size` > 1, chaque case tirée devient le centre d'un carré
  size x size ; la probabilité est divisée par size² pour garder à peu près la
  même proportion de cases bloquées, regroupées en blocs.
    """
    cells = []
    if density <= 0:
        return cells
    if size > 1:
        anchors = random_obstacle_field(grid, robot_pos, end, rng, density / (size * size))
        protected = {tuple(robot_pos), tuple(end)}
        return [
                cell
                for cell in _expand_blocks(grid, anchors, size, protected)
                if grid[cell[0]][cell[1]] in (EMPTY, PATH)
        ]
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            if (r, c) == tuple(robot_pos) or (r, c) == tuple(end):
                continue
            if value in (EMPTY, PATH) and rng.random() < density:
                cells.append((r, c))
    return cells


def freed_cells_need_replan(current_path, freed_cells):
    """True si une libération impose un recalcul du chemin (F-033).

  Toute case libérée peut percer un mur et raccourcir un détour que l'ancien
  test de voisinage direct ne voyait pas. La décision est volontairement
  simple : au moins une case libérée ET un chemin courant à améliorer.
    """
    return bool(current_path) and bool(freed_cells)


def next_retry_limit(time_limit_ms):
    """Limite suivante après un timeout sans chemin (F-034).

  Doublement, plancher MIN_RETRY_LIMIT_MS (une limite de 0 ms doit progresser)
  et plafond MAX_RETRY_LIMIT_MS. Déjà au plafond : la limite ne bouge plus.
    """
    if time_limit_ms >= MAX_RETRY_LIMIT_MS:
        return time_limit_ms
    return min(MAX_RETRY_LIMIT_MS, max(2 * time_limit_ms, MIN_RETRY_LIMIT_MS))


def search_with_retry(
        grid,
        start,
        end,
        time_limit_ms=TIME_LIMIT_MS,
        search=run_astar,
):
    """Recherche bornée, relancée sur timeout SANS aucun chemin (F-034).

  Un timeout qui laisse un chemin partiel est utilisable : pas de relance.
  Un timeout qui ne retourne rien peut venir d'une poche (mur en U) : la
  limite double jusqu'au plafond MAX_RETRY_LIMIT_MS.

  Retourne (chemin, durée cumulée, nœuds cumulés, timeout du dernier essai,
  dernière limite utilisée) ; `explored` compte le travail total de tous les
  essais, ce qui reste borné par le plafond.
    """
    limit = time_limit_ms
    elapsed_total = 0.0
    explored_total = 0
    while True:
        path, elapsed, explored, timed_out = search(grid, start, end, limit)
        elapsed_total += elapsed
        explored_total += explored
        if path or not timed_out:
            return (
                    list(path or []),
                    elapsed_total,
                    explored_total,
                    timed_out,
                    limit,
            )
        following = next_retry_limit(limit)
        if following <= limit:
            return [], elapsed_total, explored_total, timed_out, limit
        limit = following


def limit_status(time_limit_ms, used_limit, path, timed_out):
    """Message d'état des relances (F-034), sinon chaîne vide.

  Plafond atteint sans chemin : « Temps de calcul insuffisant ». Sinon, si la
  limite a été élargie, on l'annonce pour que la démonstration reste lisible.
    """
    if timed_out and not path and used_limit >= MAX_RETRY_LIMIT_MS:
        return "Temps de calcul insuffisant"
    if used_limit > time_limit_ms:
        return f"Limite élargie à {used_limit} ms"
    return ""


def repair_status_message(stats):
    """Message d'état lisible de la dernière replanification (LOT 17).

  « Chemin réparé localement (N nœuds) » pour une réparation locale,
  « Recalcul global (N nœuds) » pour un repli global, chaîne vide sinon.
  Pour un recalcul global, N est le nombre de nœuds explorés s'il est fourni,
  sinon les expansions enregistrées dans `stats`.
    """
    if not isinstance(stats, dict):
        return ""
    method = stats.get("method")
    if method == "local":
        nodes = stats.get("expansions", 0)
        return f"Chemin réparé localement ({nodes} nœuds)"
    if method == "global":
        nodes = stats.get("explored", stats.get("expansions", 0))
        return f"Recalcul global ({nodes} nœuds)"
    return ""


def repair_path(
        grid,
        robot_pos,
        end,
        path,
        margin=REPAIR_MARGIN,
        max_expansions=REPAIR_MAX_EXPANSIONS,
):
    """Détour local vers le reste du chemin après un obstacle (LOT 16).

  Ne répare qu'un chemin complet vers `end` contenant au moins une case
  bloquée. Le point d'ancrage `a` est la dernière case libre avant la
  première case bloquée (ou `robot_pos` si la première case bloquée est la
  suivante) ; `k` est l'indice de la dernière case bloquée. Un BFS à coût
  unitaire, 4 directions et multi-cibles cherche depuis `a` les cases libres
  du chemin situées après `k`, dans la limite de `max_expansions` nœuds
  développés. Le préfixe déjà parcouru et la case du robot sont interdits
  (sauf l'ancre) ; l'arrêt anticipe les distances qui ne peuvent plus
  améliorer ni accepter le détour. On retient la cible qui minimise préfixe +
  détour + suffixe.
  Le chemin n'est accepté que si sa longueur reste <= (1 + margin) x
  l'ancienne longueur.

  Retourne (chemin réparé ou None, nombre d'expansions). Un chemin complet
  déjà praticable est renvoyé tel quel avec 0 expansion.
    """
    if not path:
        return None, 0
    cells = [tuple(cell) for cell in path]
    if cells[-1] != tuple(end) or not is_free(grid, end):
        return None, 0

    blocked = [index for index, cell in enumerate(cells)
               if not is_free(grid, cell)]
    if not blocked:
        return list(path), 0

    first_blocked = blocked[0]
    last_blocked = blocked[-1]
    anchor = cells[first_blocked - 1] if first_blocked > 0 else tuple(robot_pos)
    if not is_free(grid, anchor):
        return None, 0

    targets = {}
    for index in range(last_blocked + 1, len(cells)):
        cell = cells[index]
        if is_free(grid, cell):
            targets[cell] = index
    if not targets:
        return None, 0

    rows, cols = len(grid), len(grid[0])
    forbidden = set(cells[:first_blocked])
    forbidden.add(tuple(robot_pos))
    forbidden.discard(anchor)
    parent = {anchor: None}
    distance = {anchor: 0}
    queue = deque([anchor])
    expansions = 0
    best_cell = None
    best_index = None
    best_total = None

    limit_total = (1 + margin) * len(cells) + 1e-9
    while queue and expansions < max_expansions:
        current = queue.popleft()
        steps = distance[current]
        if best_total is not None and first_blocked + steps >= best_total:
            break
        if first_blocked + steps > limit_total:
            break
        expansions += 1
        index = targets.get(current)
        if index is not None:
            total = first_blocked + steps + (len(cells) - 1 - index)
            if best_total is None or total < best_total:
                best_total = total
                best_cell = current
                best_index = index
        if expansions >= max_expansions:
            break
        r, c = current
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            neighbor = (nr, nc)
            if (
                neighbor in parent
                or neighbor in forbidden
                or not is_free(grid, neighbor)
            ):
                continue
            parent[neighbor] = current
            distance[neighbor] = steps + 1
            queue.append(neighbor)

    if best_cell is None:
        return None, expansions
    if best_total > limit_total:
        return None, expansions

    detour = []
    node = best_cell
    while node != anchor:
        detour.append(node)
        node = parent[node]
    detour.reverse()
    prefix = cells[:first_blocked] if first_blocked > 0 else []
    repaired = prefix + detour + cells[best_index + 1:]
    return repaired, expansions


def refreshed_path(
        grid,
        robot_pos,
        end,
        path,
        time_limit_ms=TIME_LIMIT_MS,
        search=run_astar,
        repair=True,
        stats=None,
):
    """Chemin utilisable maintenant, et faut-il le remettre à jour ?

  Si `path` est encore praticable, il est renvoyé tel quel (replanned=False).
  Sinon, avec `repair=True`, une réparation locale est tentée avant le repli
  sur `search` (LOT 16) ; en cas d'échec le chemin périmé est invalidé et la
  liste vide est renvoyée (replanned=True). `search` a la signature de
  `run_astar` (F-015 : A*, BFS, Dijkstra, Greedy) et la relance de F-034
  s'applique à chaque calcul global. `stats` optionnel reçoit la méthode
  ("local", "global" ou "aucune"), les expansions de la réparation et la
  longueur finale.

  Retourne (chemin, durée_ms, nœuds_explorés, temps_dépassé, replanned,
  dernière limite utilisée). Départ = arrivée : retour immédiat, sans
  recherche (F-014).
    """
    if stats is not None:
        stats.clear()
        stats.update(
                method="aucune",
                expansions=0,
                length=len(path) if path else 0,
        )
    if at_destination(robot_pos, end):
        if stats is not None:
            stats["length"] = 0
        return [], 0.0, 0, False, False, time_limit_ms
    if path and path_is_clear(grid, path):
        return list(path), 0.0, 0, False, False, time_limit_ms

    repair_expansions = 0
    if repair:
        started = time.perf_counter()
        repaired, repair_expansions = repair_path(
                grid,
                robot_pos,
                end,
                path,
                REPAIR_MARGIN,
                REPAIR_MAX_EXPANSIONS,
        )
        elapsed_repair = (time.perf_counter() - started) * 1000
        if repaired is not None:
            if stats is not None:
                stats.update(
                        method="local",
                        expansions=repair_expansions,
                        length=len(repaired),
                )
            return (
                    list(repaired),
                    elapsed_repair,
                    repair_expansions,
                    False,
                    True,
                    time_limit_ms,
            )

    fresh, elapsed, explored, timed_out, used_limit = search_with_retry(
            grid, robot_pos, end, time_limit_ms, search
    )
    if stats is not None:
        stats.update(
                method="global",
                expansions=repair_expansions,
                explored=explored,
                length=len(fresh) if fresh else 0,
        )
    if fresh:
        return list(fresh), elapsed, explored, timed_out, True, used_limit
    return [], elapsed, explored, timed_out, True, used_limit
