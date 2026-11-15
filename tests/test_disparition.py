"""Tests F-033 : recalcul à chaque disparition, sans tkinter.

Un mur vertical percé loin du robot ne raccourcit le chemin que si l'on
recalcule dès qu'une case du mur est libérée. La décision est pure ; le
« un seul recalcul par tick » est vérifié sur la vraie méthode
`_after_obstacle_change` appelée avec un objet factice.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, OBSTACLE
from pathfinding import run_astar
from simulation import freed_cells_need_replan
from ui import ModernPathfindingUI

SIZE = 40
WALL_COL = 20
OPENING_ROW = 35
ROBOT = (10, 19)
END = (10, 21)


def wall_grid(hole=None):
  """Mur vertical d'une case, ouverture lointaine, trou optionnel."""
  grid = [[EMPTY for _ in range(SIZE)] for _ in range(SIZE)]
  for r in range(SIZE):
    if r != OPENING_ROW:
      grid[r][WALL_COL] = OBSTACLE
  if hole is not None:
    grid[hole[0]][hole[1]] = EMPTY
  return grid


def shortest(grid):
  path = run_astar(grid, ROBOT, END, 1000)[0]
  assert path, "le mur doit laisser un détour praticable"
  return path


def test_f033_mur_perce_pres_du_robot_raccourcit_le_chemin():
  grid = wall_grid()
  before = shortest(grid)
  assert len(before) > 20, "le détour par l'ouverture lointaine est long"

  # Case du mur voisine du robot : l'ancien test de voisinage direct ne
  # voyait qu'un seul voisin sur le chemin et refusait de recalculer.
  assert freed_cells_need_replan(before, {(10, WALL_COL)})

  grid[10][WALL_COL] = EMPTY
  after = shortest(grid)
  assert after == [(10, WALL_COL), END]
  assert len(after) < len(before)
  assert freed_cells_need_replan(before, {(10, WALL_COL)})


def test_f033_aucune_disparition_ou_aucun_chemin_aucun_recalcul():
  path = [(1, 0), (1, 1)]
  assert not freed_cells_need_replan([], [(5, 5)])
  assert not freed_cells_need_replan(path, [])
  assert not freed_cells_need_replan([], [])
  assert freed_cells_need_replan(path, [(5, 5)])


class FakeUI:
  """Objet minimal portant les attributs lus par _after_obstacle_change."""

  _after_obstacle_change = ModernPathfindingUI._after_obstacle_change

  def __init__(self, path, robot_pos, is_moving=False):
    self.current_path = list(path)
    self.robot_pos = robot_pos
    self.is_moving = is_moving
    self.replans = 0
    self.invalidations = 0

  def recalculate_dynamic_path(self):
    self.replans += 1

  def _invalidate_path(self):
    self.invalidations += 1


def test_f033_un_seul_recalcul_par_tick():
  ui = FakeUI([(0, 1), (0, 2)], (0, 0), is_moving=True)

  ui._after_obstacle_change(set(), {(5, 5), (6, 6), (7, 7)})
  assert ui.replans == 1, "plusieurs libérations : un seul recalcul"

  # Libérations et blocages dans le même lot : toujours un seul recalcul.
  ui._after_obstacle_change({(0, 1), (0, 2)}, {(8, 8), (9, 9)})
  assert ui.replans == 2
  assert ui.invalidations == 0


def test_f033_regles_existantes_conservees():
  # Obstacle posé sur le chemin à l'arrêt : invalidation, pas de recalcul.
  ui = FakeUI([(0, 1), (0, 2)], (0, 0), is_moving=False)
  ui._after_obstacle_change({(0, 1)}, set())
  assert ui.invalidations == 1
  assert ui.replans == 0

  # En marche : le même obstacle déclenche un recalcul.
  ui = FakeUI([(0, 1), (0, 2)], (0, 0), is_moving=True)
  ui._after_obstacle_change({(0, 1)}, set())
  assert ui.replans == 1
  assert ui.invalidations == 0

  # Obstacle hors chemin et aucune libération : rien.
  ui = FakeUI([(0, 1), (0, 2)], (0, 0), is_moving=True)
  ui._after_obstacle_change({(7, 7)}, set())
  assert ui.replans == 0
  assert ui.invalidations == 0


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
