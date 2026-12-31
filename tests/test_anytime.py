"""Tests F-038 : recherche initiale anytime (A* pondéré, poids décroissants).

300 grilles aléatoires (même générateur et graine que test_oracle.py, dont
100x100) vérifient la borne w x optimal de chaque passe et l'optimalité finale
avec un budget large. Les autres tests couvrent l'échéance partagée, le chemin
partiel de première passe, l'absence de chemin, le départ = arrivée, le chemin
droit, la validité, le déterminisme et la compatibilité (simulation/scénario).
Aucun import tkinter.
"""

import random
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from algorithms import ALGORITHMS, DEFAULT_ALGORITHM, RUNNERS, runner_for
from config import ANYTIME_WEIGHTS, EMPTY, OBSTACLE
from pathfinding import heuristic, run_astar
from scenario import validate_scenario
from simulation import refreshed_path

SEED = 20261114
GRID_COUNT = 300
SIZES = [(5, 5), (8, 12), (15, 15), (20, 25), (30, 25), (50, 50), (100, 100)]
DENSITIES = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))
WIDE_LIMIT_MS = 60000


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


def path_is_valid(grid, start, end, path):
    """Chemin non vide : cases libres, contiguës, sans départ, finit à l'arrivée."""
    if not path:
        return False
    rows, cols = len(grid), len(grid[0])
    previous = start
    for cell in path:
        if cell == start:
            return False
        r, c = cell
        if not (0 <= r < rows and 0 <= c < cols):
            return False
        if grid[r][c] == OBSTACLE:
            return False
        if abs(r - previous[0]) + abs(c - previous[1]) != 1:
            return False
        previous = cell
    return previous == end


def partial_path_is_valid(grid, start, path):
    """Chemin partiel : cases libres et contiguës depuis le départ."""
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


def test_f038_borne_w_et_optimalite_300_grilles():
    from anytime import run_anytime_detailed

    rng = random.Random(SEED)
    failures = []
    for index in range(GRID_COUNT):
        rows, cols = SIZES[index % len(SIZES)]
        density = DENSITIES[index % len(DENSITIES)]
        grid = random_grid(rng, rows, cols, density)
        start, end = (0, 0), (rows - 1, cols - 1)
        optimal = bfs_length(grid, start, end)
        path, _elapsed, _explored, timed_out, details = run_anytime_detailed(
            grid, start, end, WIDE_LIMIT_MS
        )
        if optimal is None:
            if path is not None or timed_out:
                failures.append(f"grille {index} : sans chemin mais {path!r}")
            continue
        if timed_out:
            failures.append(f"grille {index} : timeout avec budget large")
            continue
        if path is None or len(path) != optimal:
            failures.append(
                f"grille {index} : longueur {None if path is None else len(path)} "
                f"!= BFS {optimal}"
            )
            continue
        if not path_is_valid(grid, start, end, path):
            failures.append(f"grille {index} : chemin final invalide")
        if details.weight != 1.0:
            failures.append(
                f"grille {index} : borne finale {details.weight} != 1.0"
            )
        previous_weight = None
        for item in details.passes:
            if item.length is None:
                continue
            if item.length < optimal:
                failures.append(
                    f"grille {index} : passe {item.weight} plus courte que BFS"
                )
            if item.length > item.weight * optimal + 1e-9:
                failures.append(
                    f"grille {index} : {item.length} > "
                    f"{item.weight} x {optimal}"
                )
            if previous_weight is not None and item.weight > previous_weight:
                failures.append(
                    f"grille {index} : poids non décroissants "
                    f"{previous_weight} -> {item.weight}"
                )
            previous_weight = item.weight
    assert not failures, "\n".join(failures[:10])


def test_f038_echeance_dans_deuxieme_passe_garde_premier_chemin():
    from anytime import run_anytime_detailed

    # Grille 60x60 déterministe (graine 10, densité 30 %, coins 3x3 dégagés) :
    # la passe w=3 finit en 188 nœuds (< 256), la passe w=2 est coupée au
    # 256e nœud avant d'atteindre l'arrivée.
    rows, cols = 60, 60
    rng = random.Random(10)
    grid = [
        [OBSTACLE if rng.random() < 0.3 else EMPTY for _ in range(cols)]
        for _ in range(rows)
    ]
    for r in range(3):
        for c in range(3):
            grid[r][c] = EMPTY
            grid[rows - 1 - r][cols - 1 - c] = EMPTY
    start, end = (0, 0), (rows - 1, cols - 1)
    optimal = bfs_length(grid, start, end)
    assert optimal is not None and optimal > heuristic(start, end)

    class FakeClock:
        def __init__(self):
            self.calls = 0

        def __call__(self):
            self.calls += 1
            return self.calls * 0.001  # 1 ms par lecture

    clock = FakeClock()
    path, _elapsed, _explored, timed_out, details = run_anytime_detailed(
        grid, start, end, time_limit_ms=2, clock=clock
    )
    assert timed_out is False
    assert path is not None and path[-1] == end
    assert details.passes[0].weight == ANYTIME_WEIGHTS[0]
    assert details.passes[0].length == len(path)
    assert len(details.passes) >= 2, "la 2e passe doit avoir commencé"
    assert details.passes[1].weight == ANYTIME_WEIGHTS[1]
    assert details.passes[1].length is None, "2e passe interrompue"
    assert details.weight == ANYTIME_WEIGHTS[0]
    assert len(path) <= details.weight * optimal
    assert path_is_valid(grid, start, end, path)


def test_f038_echeance_premiere_passe_chemin_partiel():
    from anytime import run_anytime

    rows, cols = 200, 200
    grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
    path, _elapsed, explored, timed_out = run_anytime(
        grid, (0, 0), (rows - 1, cols - 1), time_limit_ms=0
    )
    assert timed_out is True
    assert explored >= 256
    assert path is not None
    assert partial_path_is_valid(grid, (0, 0), path)
    assert path and path[-1] != (rows - 1, cols - 1)


def test_f038_aucun_chemin_et_depart_egal_arrivee():
    from anytime import run_anytime, run_anytime_detailed

    grid = [[EMPTY for _ in range(7)] for _ in range(7)]
    for r in range(7):
        grid[r][3] = OBSTACLE
    path, _elapsed, _explored, timed_out = run_anytime(
        grid, (0, 0), (6, 6), time_limit_ms=1000
    )
    assert path is None
    assert timed_out is False

    empty = [[EMPTY for _ in range(5)] for _ in range(5)]
    reference = run_astar(empty, (2, 2), (2, 2), time_limit_ms=1000)
    got = run_anytime(empty, (2, 2), (2, 2), time_limit_ms=1000)
    assert got[0] == reference[0] == []
    assert got[2] == reference[2] == 1
    assert got[3] is False
    _p, _t, _n, _to, details = run_anytime_detailed(
        empty, (2, 2), (2, 2), time_limit_ms=1000
    )
    assert len(details.passes) == 1
    assert details.passes[0].length == 0


def test_f038_chemin_droit_une_seule_passe():
    from anytime import run_anytime_detailed

    grid = [[EMPTY for _ in range(12)] for _ in range(3)]
    start, end = (1, 0), (1, 11)
    path, _elapsed, _explored, timed_out, details = run_anytime_detailed(
        grid, start, end, WIDE_LIMIT_MS
    )
    assert timed_out is False
    assert len(path) == heuristic(start, end) == 11
    assert len(details.passes) == 1
    assert details.passes[0].weight == ANYTIME_WEIGHTS[0]
    assert details.passes[0].length == 11
    assert details.weight == 1.0
    assert path_is_valid(grid, start, end, path)


def test_f038_chemin_retourne_toujours_valide():
    from anytime import run_anytime

    rng = random.Random(SEED + 7)
    checked = 0
    for _ in range(60):
        rows, cols = (15, 20)
        density = rng.choice([0.0, 0.1, 0.2, 0.3])
        grid = random_grid(rng, rows, cols, density)
        start, end = (0, 0), (rows - 1, cols - 1)
        path, _elapsed, _explored, timed_out = run_anytime(
            grid, start, end, WIDE_LIMIT_MS
        )
        if path is None:
            continue
        assert timed_out is False
        assert path_is_valid(grid, start, end, path)
        checked += 1
    assert checked > 0


def test_f038_determinisme():
    from anytime import run_anytime_detailed

    grid = [[EMPTY for _ in range(25)] for _ in range(25)]
    for r in range(25):
        if r != 5:
            grid[r][12] = OBSTACLE
    start, end = (0, 0), (24, 24)
    first = run_anytime_detailed(grid, start, end, WIDE_LIMIT_MS)
    second = run_anytime_detailed(grid, start, end, WIDE_LIMIT_MS)
    assert first[0] == second[0]
    assert first[2] == second[2]
    assert first[4].weight == second[4].weight
    assert [
        (p.weight, p.length, p.nodes) for p in first[4].passes
    ] == [
        (p.weight, p.length, p.nodes) for p in second[4].passes
    ]


def test_f038_compatibilite_registre_simulation_scenario():
    assert "Anytime" in ALGORITHMS
    assert "Anytime" in RUNNERS
    assert DEFAULT_ALGORITHM == "Anytime"
    assert runner_for("Anytime") is RUNNERS["Anytime"]

    grid = [[EMPTY for _ in range(12)] for _ in range(12)]
    for r in range(8):
        grid[r][6] = OBSTACLE
    start, end = (0, 0), (11, 11)
    path, elapsed, explored, timed_out, replanned, limit = refreshed_path(
        grid, start, end, [], time_limit_ms=1000, search=runner_for("Anytime")
    )
    assert replanned is True
    assert timed_out is False
    assert limit == 1000
    assert elapsed >= 0.0 and explored >= 1
    assert path_is_valid(grid, start, end, path)

    data = {
        "version": 1,
        "rows": 12,
        "cols": 12,
        "obstacles": [[r, 6] for r in range(8)],
        "start": [0, 0],
        "end": [11, 11],
        "seed": 20261114,
        "algorithm": "Anytime",
        "time_limit_ms": 100,
        "random_obstacles": False,
    }
    assert validate_scenario(data)["algorithm"] == "Anytime"

    # ui.py accepte tout ALGORITHMS dans son menu (values=list(ALGORITHMS)).
    source = (ROOT / "ui.py").read_text(encoding="utf-8")
    assert "values=list(ALGORITHMS)" in source


if __name__ == "__main__":
    failures = 0
    for name, func in sorted(globals().items()):
        if name.startswith("test_") and callable(func):
            try:
                func()
                print(f"OK   {name}")
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"FAIL {name} : {type(exc).__name__}: {exc}")
    sys.exit(1 if failures else 0)
