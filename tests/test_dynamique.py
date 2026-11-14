"""Tests de la logique dynamique (F-004, F-005), sans tkinter."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import COLS, EMPTY, END, OBSTACLE, ROWS, START
from simulation import (
    is_free,
    next_free_step,
    path_is_clear,
    refreshed_path,
)


def make_grid(obstacles=(), start=(0, 0), end=(0, 5)):
  grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
  for r, c in obstacles:
    grid[r][c] = OBSTACLE
  grid[start[0]][start[1]] = START
  grid[end[0]][end[1]] = END
  return grid


def test_is_free():
  grid = make_grid(obstacles=[(0, 1)])
  assert is_free(grid, (0, 0))
  assert not is_free(grid, (0, 1))


def test_f004_recalcul_impossible_invalide_chemin_perime():
  # Couloir de la ligne 0, ligne 1 entièrement bloquée : aucune alternative.
  grid = make_grid(
      obstacles=[(1, c) for c in range(COLS)], start=(0, 0), end=(0, 5)
  )
  path, _, _, _ = refreshed_path(grid, (0, 0), (0, 5), [])
  assert path == [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5)]

  # Le robot avance d'une case puis un obstacle coupe le couloir.
  pos = next_free_step(grid, path)
  assert pos == (0, 1)
  path = path[1:]
  grid[0][2] = OBSTACLE
  assert not path_is_clear(grid, path)

  # Recalcul impossible : le chemin périmé est invalidé.
  path, _, _, replanned = refreshed_path(grid, pos, (0, 5), path)
  assert replanned
  assert path == []

  # Le robot ne traverse jamais l'obstacle.
  for _ in range(10):
    path, _, _, _ = refreshed_path(grid, pos, (0, 5), path)
    if not path:
      break
    step = next_free_step(grid, path)
    assert step is not None
    assert is_free(grid, step)
    pos = step
    path = path[1:]
  assert pos != (0, 2)
  assert path == []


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
  sys.exit(1 if failures else 0)
