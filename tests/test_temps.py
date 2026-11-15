"""Tests F-003 : borne de temps de calcul paramétrable, sans tkinter."""

import inspect
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, OBSTACLE, TIME_LIMIT_MS
from pathfinding import run_astar
from simulation import refreshed_path, timeout_message


def make_grid(rows=100, cols=100, obstacles=()):
  grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
  for r, c in obstacles:
    grid[r][c] = OBSTACLE
  return grid


def assert_contiguous(path, start):
  previous = start
  for cell in path:
    assert abs(cell[0] - previous[0]) + abs(cell[1] - previous[1]) == 1
    previous = cell


def test_f003_limite_zero_200x200():
  # 200x200 : plus de 256 expansions, donc la borne est réellement testée.
  grid = make_grid(rows=200, cols=200)
  path, elapsed, explored, timed_out = run_astar(
      grid, (0, 0), (199, 199), time_limit_ms=0
  )
  # La vérification a lieu tous les 256 nœuds : retour bien avant la grille
  # entière, avec une marge de 100 ms.
  assert timed_out is True
  assert elapsed < 100
  assert 256 <= explored < 1000
  assert path, "un chemin partiel est attendu"
  assert len(path) < 199 + 199
  for r, c in path:
    assert grid[r][c] != OBSTACLE
  assert_contiguous(path, (0, 0))


def test_f003_defaut_100ms():
  # Défaut dans config.py et dans la signature de run_astar.
  assert TIME_LIMIT_MS == 100
  default = inspect.signature(run_astar).parameters["time_limit_ms"].default
  assert default == TIME_LIMIT_MS

  grid = make_grid()
  path, _elapsed, _explored, timed_out = run_astar(
      grid, (0, 0), (99, 99)
  )
  assert timed_out is False
  assert path is not None
  assert path[-1] == (99, 99)
  assert len(path) == 99 + 99


def test_f003_refreshed_path_propage_le_depassement():
  grid = make_grid(rows=200, cols=200)
  path, _elapsed, _explored, timed_out, replanned, _limit = refreshed_path(
      grid, (0, 0), (199, 199), [], time_limit_ms=0
  )
  assert replanned is True
  assert timed_out is True
  assert path == [] or path[-1] != (99, 99)


def test_f003_message_de_depassement():
  assert timeout_message(True) != ""
  assert timeout_message(False) == ""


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
