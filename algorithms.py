"""Algorithmes de recherche de chemin (aucun import Tk).

Tous partagent la signature de `pathfinding.run_astar` :

    (grid, start_node, end_node, time_limit_ms=TIME_LIMIT_MS, explored_out=None)
        -> (chemin, durée_ms, nœuds_explorés, temps_dépassé)

`explored_out` (F-037), si c'est une liste, reçoit chaque nœud développé :
l'interface s'en sert pour colorier les cases explorées.

Le chemin exclut le départ et inclut l'arrivée ; `None` signifie qu'aucun
chemin n'a été trouvé. `nœuds_explorés` compte les nœuds uniques développés
(une seule fois par case). A* délègue à `run_astar` (référence) ; Anytime
est l'algorithme par défaut (stratégie hybride B+A, LOT 17).
"""

import heapq
import time
from collections import deque

from anytime import run_anytime
from config import OBSTACLE, TIME_LIMIT_MS
from model import in_bounds, neighbors
from pathfinding import TIMEOUT_CHECK_EVERY, heuristic, run_astar

ALGORITHMS = ("A*", "BFS", "Dijkstra", "Greedy", "Anytime")
DEFAULT_ALGORITHM = "Anytime"


def _reconstruct(came_from, node):
    """Chemin du départ au nœud, extrémité exclue."""
    path = []
    while node in came_from:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def _elapsed_ms(start_time):
    return (time.perf_counter() - start_time) * 1000


def _free_neighbors(grid, rows, cols, current):
    """Voisins orthogonaux dans la grille et hors obstacle."""
    for neighbor in neighbors(*current):
        nr, nc = neighbor
        if not in_bounds(nr, nc, rows, cols):
            continue
        if grid[nr][nc] == OBSTACLE:
            continue
        yield neighbor


def run_bfs(grid, start_node, end_node, time_limit_ms=TIME_LIMIT_MS, explored_out=None):
    """Parcours en largeur : plus court chemin sur un graphe à coût unitaire."""
    rows, cols = len(grid), len(grid[0])
    start_time = time.perf_counter()

    came_from = {}
    visited = {start_node}
    queue = deque([start_node])
    explored_count = 0

    best_node = start_node
    best_h = heuristic(start_node, end_node)

    while queue:
        current = queue.popleft()
        explored_count += 1
        if explored_out is not None:
            explored_out.append(current)  # F-037 : coloriage

        distance = heuristic(current, end_node)
        if distance < best_h:
            best_h = distance
            best_node = current

        if current == end_node:
            return (
                _reconstruct(came_from, current),
                _elapsed_ms(start_time),
                explored_count,
                False,
            )

        if explored_count % TIMEOUT_CHECK_EVERY == 0:
            elapsed_time = _elapsed_ms(start_time)
            if elapsed_time >= time_limit_ms:
                return (
                    _reconstruct(came_from, best_node),
                    elapsed_time,
                    explored_count,
                    True,
                )

        for neighbor in _free_neighbors(grid, rows, cols, current):
            if neighbor in visited:
                continue
            visited.add(neighbor)
            came_from[neighbor] = current
            queue.append(neighbor)

    return None, _elapsed_ms(start_time), explored_count, False


def run_dijkstra(grid, start_node, end_node, time_limit_ms=TIME_LIMIT_MS, explored_out=None):
    """Dijkstra : tas par coût `g`, sans heuristique (optimal)."""
    rows, cols = len(grid), len(grid[0])
    start_time = time.perf_counter()

    open_set = [(0, start_node)]
    came_from = {}
    g_score = {start_node: 0}
    closed = set()
    explored_count = 0

    best_node = start_node
    best_h = heuristic(start_node, end_node)

    while open_set:
        g, current = heapq.heappop(open_set)
        if current in closed:
            continue
        if g > g_score.get(current, float("inf")):
            continue
        closed.add(current)
        explored_count += 1
        if explored_out is not None:
            explored_out.append(current)  # F-037 : coloriage

        distance = heuristic(current, end_node)
        if distance < best_h:
            best_h = distance
            best_node = current

        if current == end_node:
            return (
                _reconstruct(came_from, current),
                _elapsed_ms(start_time),
                explored_count,
                False,
            )

        if explored_count % TIMEOUT_CHECK_EVERY == 0:
            elapsed_time = _elapsed_ms(start_time)
            if elapsed_time >= time_limit_ms:
                return (
                    _reconstruct(came_from, best_node),
                    elapsed_time,
                    explored_count,
                    True,
                )

        for neighbor in _free_neighbors(grid, rows, cols, current):
            if neighbor in closed:
                continue
            tentative_g = g + 1
            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                heapq.heappush(open_set, (tentative_g, neighbor))

    return None, _elapsed_ms(start_time), explored_count, False


def run_greedy(grid, start_node, end_node, time_limit_ms=TIME_LIMIT_MS, explored_out=None):
    """Greedy best-first : tas par heuristique seule (rapide, non optimal)."""
    rows, cols = len(grid), len(grid[0])
    start_time = time.perf_counter()

    open_set = [(heuristic(start_node, end_node), start_node)]
    came_from = {}
    visited = {start_node}
    explored_count = 0
    best_node = start_node

    while open_set:
        _h, current = heapq.heappop(open_set)
        explored_count += 1
        if explored_out is not None:
            explored_out.append(current)  # F-037 : coloriage
        best_node = current

        if current == end_node:
            return (
                _reconstruct(came_from, current),
                _elapsed_ms(start_time),
                explored_count,
                False,
            )

        if explored_count % TIMEOUT_CHECK_EVERY == 0:
            elapsed_time = _elapsed_ms(start_time)
            if elapsed_time >= time_limit_ms:
                return (
                    _reconstruct(came_from, best_node),
                    elapsed_time,
                    explored_count,
                    True,
                )

        for neighbor in _free_neighbors(grid, rows, cols, current):
            if neighbor in visited:
                continue
            visited.add(neighbor)
            came_from[neighbor] = current
            heapq.heappush(
                open_set, (heuristic(neighbor, end_node), neighbor)
            )

    return None, _elapsed_ms(start_time), explored_count, False


RUNNERS = {
    "A*": run_astar,
    "BFS": run_bfs,
    "Dijkstra": run_dijkstra,
    "Greedy": run_greedy,
    "Anytime": run_anytime,
}


def runner_for(name):
    """Fonction de recherche associée à un nom d'algorithme."""
    try:
        return RUNNERS[name]
    except KeyError:
        raise ValueError(f"algorithme inconnu : {name!r}") from None
