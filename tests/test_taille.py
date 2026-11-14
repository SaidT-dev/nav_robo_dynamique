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
  path, _elapsed, _explored, _timed_out = run_astar(grid, (0, 0), (29, 24))
  assert path is not None
  assert path[-1] == (29, 24)
  assert len(path) == 29 + 24
  for r, c in path:
    assert 0 <= r < 30 and 0 <= c < 25


def test_f028_grille_plus_petite_que_les_globales():
  # 15x12 : borner avec ROWS/COLS globaux lirait grid[15..19].
  grid = make_grid(15, 12)
  path, _elapsed, _explored, _timed_out = run_astar(grid, (0, 0), (14, 11))
  assert path is not None
  assert path[-1] == (14, 11)
  assert len(path) == 14 + 11


def test_f028_obstacle_hors_grille_ignore():
  # Une grille 5x5 avec obstacle sur la ligne 4 : le chemin doit rester court
  # et ne jamais indexer au-delà de la grille.
  grid = make_grid(5, 5, obstacles=[(2, 2)])
  path, _elapsed, _explored, _timed_out = run_astar(grid, (0, 0), (4, 4))
  assert path is not None
  assert path[-1] == (4, 4)
  assert len(path) == 8
  assert (2, 2) not in path


def test_f002_dimensions_par_defaut_100x100():
  import config

  assert (config.ROWS, config.COLS) == (100, 100)
  assert config.START_CELL == (2, 2)
  assert config.END_CELL == (97, 97)


def test_f002_taille_de_case_calculée():
  import config

  # 100x100 dans 760x720 : 7 px par case, la grille tient à l'écran.
  assert config.cell_size(100, 100, 760, 720) == 7
  # Très grande grille : minimum raisonnable, jamais 0 ni négatif.
  assert config.cell_size(500, 500, 760, 720) == config.MIN_CELL_SIZE
  # Petite grille : plafonnée par la place disponible.
  assert config.cell_size(4, 4, 760, 720) == 180


def test_f002_astar_sur_100x100():
  grid = make_grid(
      100,
      100,
      obstacles=[(r, 50) for r in range(100) if r != 20],
      end=(99, 99),
  )
  path, _elapsed, _explored, _timed_out = run_astar(grid, (0, 0), (99, 99))
  assert path is not None
  assert path[-1] == (99, 99)
  assert (20, 50) in path
  assert len(path) == 99 + 99
  for r, c in path:
    assert 0 <= r < 100 and 0 <= c < 100
    assert grid[r][c] != OBSTACLE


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
