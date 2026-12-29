"""Vérification F-021 : nœuds explorés uniques, plus de `f_score` mort.

`explored` doit égaler la taille du closed set d'une référence A* et rester
inférieur ou égal au nombre de cases libres pour les quatre algorithmes.
Aucun import tkinter.
"""

import heapq
import inspect
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from algorithms import ALGORITHMS, RUNNERS
from config import ANYTIME_WEIGHTS, EMPTY, OBSTACLE
from model import in_bounds, neighbors
from pathfinding import heuristic, run_astar

SEED = 20261115
GRID_COUNT = 50
SIZES = [(10, 10), (20, 20), (30, 25)]
DENSITIES = [0.0, 0.1, 0.2, 0.3]


def make_grid(rng, rows, cols, density):
    grid = [
        [OBSTACLE if rng.random() < density else EMPTY for _ in range(cols)]
        for _ in range(rows)
    ]
    grid[0][0] = EMPTY
    grid[rows - 1][cols - 1] = EMPTY
    return grid


def reference_explored(grid, start, end):
    """A* de référence : même ordre, comptage = taille du closed set."""
    rows, cols = len(grid), len(grid[0])
    # F-030 : à f égal, le plus grand g passe d'abord, comme run_astar.
    open_set = [(heuristic(start, end), 0, start)]
    g_score = {start: 0}
    closed = set()
    while open_set:
        _f, neg_g, current = heapq.heappop(open_set)
        g = -neg_g
        if current in closed:
            continue
        if g > g_score.get(current, float("inf")):
            continue
        closed.add(current)
        if current == end:
            return len(closed)
        for neighbor in neighbors(*current):
            nr, nc = neighbor
            if not in_bounds(nr, nc, rows, cols):
                continue
            if grid[nr][nc] == OBSTACLE or neighbor in closed:
                continue
            tentative_g = g + 1
            if tentative_g < g_score.get(neighbor, float("inf")):
                g_score[neighbor] = tentative_g
                heapq.heappush(
                    open_set,
                    (
                        tentative_g + heuristic(neighbor, end),
                        -tentative_g,
                        neighbor,
                    ),
                )
    return len(closed)


def free_cells(grid):
    return sum(
        value != OBSTACLE for row in grid for value in row
    )


def test_f021_explored_egal_closed_set():
    rng = random.Random(SEED)
    for _ in range(GRID_COUNT):
        rows, cols = rng.choice(SIZES)
        grid = make_grid(rng, rows, cols, rng.choice(DENSITIES))
        start, end = (0, 0), (rows - 1, cols - 1)
        _path, _elapsed, explored, _timed_out = run_astar(
            grid, start, end, 60000
        )
        assert explored == reference_explored(grid, start, end)


def test_f021_explored_borne_par_cases_libres():
    rng = random.Random(SEED + 1)
    for _ in range(GRID_COUNT):
        rows, cols = rng.choice(SIZES)
        grid = make_grid(rng, rows, cols, rng.choice(DENSITIES))
        start, end = (0, 0), (rows - 1, cols - 1)
        limit = free_cells(grid)
        for name in ALGORITHMS:
            _path, _elapsed, explored, _timed_out = RUNNERS[name](
                grid, start, end, 60000
            )
            # Anytime additionne les nœuds de toutes ses passes.
            passes = len(ANYTIME_WEIGHTS) if name == "Anytime" else 1
            assert explored <= passes * limit, name


def test_f021_f_score_absent_de_run_astar():
    source = inspect.getsource(run_astar)
    assert "f_score" not in source


if __name__ == "__main__":
    failures = 0
    for name, func in sorted(globals().items()):
        if name.startswith("test_") and callable(func):
            try:
                func()
                print(f"OK   {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL {name} : {exc}")
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"FAIL {name} : {type(exc).__name__}: {exc}")
    total = len([n for n in globals() if n.startswith("test_")])
    print(f"{total - failures} OK, {failures} FAIL")
    sys.exit(1 if failures else 0)
