"""Heuristique et A* (aucun import Tk).

`run_astar` reçoit la grille en paramètre et retourne
(chemin, durée en ms, nœuds explorés, temps_dépassé).
Le calcul est borné par `time_limit_ms` ; à l'expiration, le chemin partiel
mène au nœud exploré le plus proche de l'arrivée et le quatrième élément vaut
True.
"""

import heapq
import time

from config import OBSTACLE, TIME_LIMIT_MS
from model import in_bounds, neighbors

TIMEOUT_CHECK_EVERY = 256


def heuristic(a, b):
    """Distance de Manhattan : admissible car les pas sont orthogonaux."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _reconstruct(came_from, node):
    """Chemin du départ au nœud, extrémité exclue."""
    path = []
    while node in came_from:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def run_astar(grid, start_node, end_node, time_limit_ms=TIME_LIMIT_MS, explored_out=None):
    """A* 4 directions borné dans le temps.

    Retourne (chemin, durée_ms, nœuds explorés, temps_dépassé). Le chemin
    exclut le départ, inclut l'arrivée ; en cas de dépassement, il mène au
    nœud exploré le plus proche de l'arrivée et le drapeau vaut True.

    F-037 : si `explored_out` est une liste, chaque nœud développé y est
    ajouté dans l'ordre (affichage des cases explorées) ; sinon rien ne change.
    """
    rows, cols = len(grid), len(grid[0])
    start_time = time.perf_counter()
    explored_count = 0

    # Le tas contient (f, -g, case) : à f égal, le plus grand g passe d'abord
    # (F-030). Une amélioration pousse une nouvelle entrée ; l'ancienne est
    # ignorée au dépilement (clé g obsolète).
    open_set = [(heuristic(start_node, end_node), 0, start_node)]
    came_from = {}
    g_score = {start_node: 0}
    closed = set()

    # Nœud exploré le plus proche de l'arrivée : sert de secours au timeout.
    best_node = start_node
    best_h = heuristic(start_node, end_node)

    while open_set:
        _f, neg_g, current = heapq.heappop(open_set)
        g = -neg_g
        if current in closed:
            continue  # déjà développé une fois
        if g > g_score.get(current, float("inf")):
            continue  # doublon obsolète : une meilleure clé est dans le tas
        closed.add(current)
        explored_count += 1
        if explored_out is not None:
            explored_out.append(current)  # F-037 : coloriage

        distance = heuristic(current, end_node)
        if distance < best_h:
            best_h = distance
            best_node = current

        if current == end_node:
            elapsed_time = (time.perf_counter() - start_time) * 1000
            return (
                _reconstruct(came_from, current),
                elapsed_time,
                explored_count,
                False,
            )

        if explored_count % TIMEOUT_CHECK_EVERY == 0:
            elapsed_time = (time.perf_counter() - start_time) * 1000
            if elapsed_time >= time_limit_ms:
                return (
                    _reconstruct(came_from, best_node),
                    elapsed_time,
                    explored_count,
                    True,
                )

        for neighbor in neighbors(*current):
            nr, nc = neighbor
            if not in_bounds(nr, nc, rows, cols):
                continue
            if grid[nr][nc] == OBSTACLE:
                continue
            if neighbor in closed:
                continue
            tentative_g = g + 1
            if tentative_g < g_score.get(neighbor, float("inf")):
                came_from[neighbor] = current
                g_score[neighbor] = tentative_g
                heapq.heappush(
                    open_set,
                    (
                        tentative_g + heuristic(neighbor, end_node),
                        -tentative_g,
                        neighbor,
                    ),
                )

    elapsed_time = (time.perf_counter() - start_time) * 1000
    return None, elapsed_time, explored_count, False
