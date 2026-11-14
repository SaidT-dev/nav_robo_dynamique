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


def run_astar(grid, start_node, end_node):
    rows, cols = len(grid), len(grid[0])
    start_time = time.perf_counter()
    explored_count = 0

    open_set = []
    heapq.heappush(open_set, (0, start_node))
    came_from = {}
    g_score = {start_node: 0}
    f_score = {start_node: heuristic(start_node, end_node)}

    while open_set:
        current = heapq.heappop(open_set)[1]
        explored_count += 1

        if current == end_node:
            path = []
            while current in came_from:
                path.append(current)
                current = came_from[current]
            path.reverse()
            elapsed_time = (time.perf_counter() - start_time) * 1000
            return path, elapsed_time, explored_count

        r, c = current
        for nr, nc in neighbors(r, c):
            if in_bounds(nr, nc, rows, cols):
                if grid[nr][nc] == OBSTACLE:
                    continue
                tentative_g = g_score[current] + 1
                if tentative_g < g_score.get((nr, nc), float("inf")):
                    came_from[(nr, nc)] = current
                    g_score[(nr, nc)] = tentative_g
                    f_score[(nr, nc)] = tentative_g + heuristic(
                        (nr, nc), end_node
                    )
                    if (nr, nc) not in [i[1] for i in open_set]:
                        heapq.heappush(open_set, (f_score[(nr, nc)], (nr, nc)))

    elapsed_time = (time.perf_counter() - start_time) * 1000
    return None, elapsed_time, explored_count
