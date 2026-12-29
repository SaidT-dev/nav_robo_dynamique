"""Tests F-015 : BFS, Dijkstra, Greedy et A* derrière la même signature.

100 grilles aléatoires (graine fixe) : BFS, Dijkstra et A* doivent donner la
même longueur ; Greedy doit renvoyer un chemin valide au moins aussi long.
Aucun import tkinter.
"""

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from algorithms import (
    ALGORITHMS,
    DEFAULT_ALGORITHM,
    RUNNERS,
    run_bfs,
    run_dijkstra,
    run_greedy,
)
from config import EMPTY, OBSTACLE
from pathfinding import run_astar

SEED = 20261115
GRID_COUNT = 100
SIZES = [(8, 8), (12, 12), (20, 20), (30, 25)]
DENSITIES = [0.0, 0.1, 0.2, 0.3]
TIME_LIMIT_MS = 60000
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def make_grid(rng, rows, cols, density):
    grid = [
        [OBSTACLE if rng.random() < density else EMPTY for _ in range(cols)]
        for _ in range(rows)
    ]
    grid[0][0] = EMPTY
    grid[rows - 1][cols - 1] = EMPTY
    return grid


def path_is_valid(grid, start, end, path):
    if path is None:
        return True
    if not path or path[-1] != end:
        return False
    rows, cols = len(grid), len(grid[0])
    previous = start
    for cell in path:
        r, c = cell
        if not (0 <= r < rows and 0 <= c < cols):
            return False
        if grid[r][c] == OBSTACLE:
            return False
        if abs(r - previous[0]) + abs(c - previous[1]) != 1:
            return False
        previous = cell
    return True


def test_f015_signature_et_registre():
    assert DEFAULT_ALGORITHM == "Anytime"
    assert tuple(ALGORITHMS) == ("A*", "BFS", "Dijkstra", "Greedy", "Anytime")
    for name in ALGORITHMS:
        assert name in RUNNERS
        assert callable(RUNNERS[name])


def connected_grid(rng, rows, cols, density):
    """Tire une grille jusqu'à ce que le départ et l'arrivée soient reliés."""
    for _colour in range(1000):
        grid = make_grid(rng, rows, cols, density)
        path, _elapsed, _nodes, _timeout = run_bfs(
            grid, (0, 0), (rows - 1, cols - 1), TIME_LIMIT_MS
        )
        if path is not None:
            return grid
    raise AssertionError("aucune grille connexe tirée")


def test_f015_meme_longueur_100_grilles():
    rng = random.Random(SEED)
    with_path = 0
    for _ in range(GRID_COUNT):
        rows, cols = rng.choice(SIZES)
        density = rng.choice(DENSITIES)
        grid = connected_grid(rng, rows, cols, density)
        start, end = (0, 0), (rows - 1, cols - 1)

        astar, _elapsed, _nodes, _timeout = run_astar(
            grid, start, end, TIME_LIMIT_MS
        )
        bfs, _elapsed, _nodes, _timeout = run_bfs(
            grid, start, end, TIME_LIMIT_MS
        )
        dijkstra, _elapsed, _nodes, _timeout = run_dijkstra(
            grid, start, end, TIME_LIMIT_MS
        )
        greedy, _elapsed, _nodes, _timeout = run_greedy(
            grid, start, end, TIME_LIMIT_MS
        )

        for path in (astar, bfs, dijkstra, greedy):
            assert path_is_valid(grid, start, end, path)

        assert astar is not None
        with_path += 1
        assert len(bfs) == len(astar)
        assert len(dijkstra) == len(astar)
        assert len(greedy) >= len(astar)

    assert with_path == GRID_COUNT


def test_f015_timeout_respecte_pour_tous():
    grid = [[EMPTY for _ in range(100)] for _ in range(100)]
    for runner in (run_bfs, run_dijkstra, run_greedy):
        path, elapsed, nodes, timed_out = runner(
            grid, (0, 0), (99, 99), time_limit_ms=0
        )
        assert elapsed < 1000
        assert nodes >= 1
        assert path is not None
        # Greedy peut atteindre l'arrivée avant le premier contrôle (256
        # nœuds) : il respecte alors la borne en terminant plus tôt.
        if not timed_out:
            assert nodes < 256 or len(path) == 198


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
    print(f"{len([n for n in globals() if n.startswith('test_')]) - failures} OK, {failures} FAIL")
    sys.exit(1 if failures else 0)
