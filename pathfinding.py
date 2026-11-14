"""Heuristique et A* (aucun import Tk).

`run_astar` reçoit la grille en paramètre et retourne
(chemin, durée en ms, nœuds explorés).
"""

import heapq
import time

from config import OBSTACLE
from model import in_bounds, neighbors


def heuristic(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _reconstruct(came_from, node):
    """Chemin du départ au nœud, extrémité exclue."""
    path = []
    while node in came_from:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def run_astar(grid, start_node, end_node):
    rows, cols = len(grid), len(grid[0])
    start_time = time.perf_counter()
    explored_count = 0

    # Le tas contient (f, g, case). Une amélioration pousse une nouvelle
    # entrée ; l'ancienne est ignorée au dépilement (clé g obsolète).
    open_set = [(heuristic(start_node, end_node), 0, start_node)]
    came_from = {}
    g_score = {start_node: 0}
    closed = set()

    while open_set:
        _f, g, current = heapq.heappop(open_set)
        if current in closed:
            continue  # déjà développé une fois
        if g > g_score.get(current, float("inf")):
            continue  # doublon obsolète : une meilleure clé est dans le tas
        closed.add(current)
        explored_count += 1

        if current == end_node:
            elapsed_time = (time.perf_counter() - start_time) * 1000
            return _reconstruct(came_from, current), elapsed_time, explored_count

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
                        tentative_g,
                        neighbor,
                    ),
                )

    elapsed_time = (time.perf_counter() - start_time) * 1000
    return None, elapsed_time, explored_count
