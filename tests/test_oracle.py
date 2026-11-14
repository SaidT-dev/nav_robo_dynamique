"""Test oracle (F-010/F-011) : A* doit être aussi court qu'un BFS.

300 grilles aléatoires de tailles variées (dont 100x100), graine fixe.
La longueur du chemin A* (nombre de pas) est comparée à celle d'un BFS
4 directions, référence exacte sur un graphe à coût unitaire.
"""

import random
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, OBSTACLE
from pathfinding import run_astar

SEED = 20261114
GRID_COUNT = 300
SIZES = [(5, 5), (8, 12), (15, 15), (20, 25), (30, 25), (50, 50), (100, 100)]
DENSITIES = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def random_grid(rng, rows, cols, density):
    grid = [
        [OBSTACLE if rng.random() < density else EMPTY for _ in range(cols)]
        for _ in range(rows)
    ]
    grid[0][0] = EMPTY
    grid[rows - 1][cols - 1] = EMPTY
    return grid


def bfs_length(grid, start, end):
    """Nombre de pas du plus court chemin 4 directions, None si absent."""
    rows, cols = len(grid), len(grid[0])
    if start == end:
        return 0
    seen = {start}
    queue = deque([(start, 0)])
    while queue:
        (r, c), distance = queue.popleft()
        for dr, dc in STEPS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            if (nr, nc) in seen or grid[nr][nc] == OBSTACLE:
                continue
            if (nr, nc) == end:
                return distance + 1
            seen.add((nr, nc))
            queue.append(((nr, nc), distance + 1))
    return None


def astar_length(grid, start, end):
    """Longueur A*, avec une limite large pour ne pas fausser l'oracle."""
    try:
        result = run_astar(grid, start, end, time_limit_ms=60000)
    except TypeError:  # ancienne signature, avant F-003
        result = run_astar(grid, start, end)
    path = result[0]
    return None if path is None else len(path)


def test_oracle_astar_egale_bfs():
    rng = random.Random(SEED)
    start = (0, 0)
    failures = []
    for index in range(GRID_COUNT):
        rows, cols = SIZES[index % len(SIZES)]
        density = DENSITIES[index % len(DENSITIES)]
        grid = random_grid(rng, rows, cols, density)
        end = (rows - 1, cols - 1)

        expected = bfs_length(grid, start, end)
        got = astar_length(grid, start, end)
        if got != expected:
            failures.append(
                f"grille {index} ({rows}x{cols}, densité {density}) : "
                f"BFS={expected}, A*={got}"
            )

    assert not failures, "\n".join(failures[:10])


if __name__ == "__main__":
    failures = 0
    for name, func in sorted(globals().items()):
        if name.startswith("test_") and callable(func):
            try:
                func()
                print(f"OK   {name}")
            except Exception as exc:  # noqa: BLE001 - rapport lisible
                failures += 1
                print(f"FAIL {name} : {type(exc).__name__}: {exc}")
    sys.exit(1 if failures else 0)
