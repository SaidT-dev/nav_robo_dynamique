"""Tests des dimensions de grille (F-028), sans tkinter.

A* doit utiliser les dimensions de la grille reçue, jamais les constantes
globales de `config.py`.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, END, OBSTACLE, START
from model import in_bounds
from pathfinding import run_astar


def make_grid(rows, cols, obstacles=(), start=(0, 0), end=None):
  end = end if end is not None else (rows - 1, cols - 1)
  grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
  for r, c in obstacles:
    grid[r][c] = OBSTACLE
  grid[start[0]][start[1]] = START
  grid[end[0]][end[1]] = END
  return grid


def test_f028_in_bounds_utilise_les_dimensions_recues():
  assert in_bounds(0, 0, 1, 1)
  assert not in_bounds(1, 0, 1, 1)
  assert not in_bounds(0, 1, 1, 1)
  assert in_bounds(29, 24, 30, 25)


def test_f028_chemin_jusqu_au_bord_grille_plus_grande():
  # 30x25 : la dernière ligne et la dernière colonne sont hors des 20x20
  # globaux ; A* doit pourtant atteindre l'arrivée posée sur le bord.
  grid = make_grid(30, 25, obstacles=[(10, 10), (10, 11)], end=(29, 24))
  path, _elapsed, _explored = run_astar(grid, (0, 0), (29, 24))
  assert path is not None
  assert path[-1] == (29, 24)
  assert len(path) == 29 + 24
  for r, c in path:
    assert 0 <= r < 30 and 0 <= c < 25


def test_f028_grille_plus_petite_que_les_globales():
  # 15x12 : borner avec ROWS/COLS globaux lirait grid[15..19].
  grid = make_grid(15, 12)
  path, _elapsed, _explored = run_astar(grid, (0, 0), (14, 11))
  assert path is not None
  assert path[-1] == (14, 11)
  assert len(path) == 14 + 11


def test_f028_obstacle_hors_grille_ignore():
  # Une grille 5x5 avec obstacle sur la ligne 4 : le chemin doit rester court
  # et ne jamais indexer au-delà de la grille.
  grid = make_grid(5, 5, obstacles=[(2, 2)])
  path, _elapsed, _explored = run_astar(grid, (0, 0), (4, 4))
  assert path is not None
  assert path[-1] == (4, 4)
  assert len(path) == 8
  assert (2, 2) not in path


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
