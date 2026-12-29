"""Tests sans fenêtre Tk de l'état unique du chemin (F-017).

`current_path` est la seule source de vérité : aucune case PATH n'est écrite
dans la grille. Les méthodes de `ui.py` sont exercées sur un objet factice
sans canvas Tk réel.
"""

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import COLS, EMPTY, END, OBSTACLE, ROWS, START
from pathfinding import run_astar
from simulation import (
    path_cells_in,
    path_state_consistent,
    random_obstacle_changes,
    refreshed_path,
)
from ui import ModernPathfindingUI


class FakeCanvas:
  def __init__(self):
    self.state = None
    self.coords_args = None

  def itemconfig(self, _item, **kwargs):
    if "state" in kwargs:
      self.state = kwargs["state"]

  def coords(self, *args):
    self.coords_args = args


class FakeLabel:
  def __init__(self):
    self.text = None

  def config(self, **kwargs):
    if "text" in kwargs:
      self.text = kwargs["text"]


class StubUI:
  """Attributs et méthodes réels de l'interface, sans Tk."""

  _apply_path = ModernPathfindingUI._apply_path
  _invalidate_path = ModernPathfindingUI._invalidate_path
  _set_timed_out = ModernPathfindingUI._set_timed_out
  _update_path_line = ModernPathfindingUI._update_path_line
  _update_status = ModernPathfindingUI._update_status
  update_metrics_display = ModernPathfindingUI.update_metrics_display
  modify_cell = ModernPathfindingUI.modify_cell

  def __init__(self, grid, start, end):
    self.grid = grid
    self.start = start
    self.end = end
    self.robot_pos = start
    self.current_path = []
    self.path_length = 0
    self.geometric_length = 0.0
    self.callback_latency = 0.0
    self.calc_time = 0.0
    self.explored_nodes = 0
    self.algorithm = "A*"
    self.timed_out = False
    self.is_moving = False
    self.mode = "start"
    self.cell_size = 8
    self.offset_x = 0
    self.offset_y = 0
    self.canvas = FakeCanvas()
    self.path_line = object()
    self.lbl_status = FakeLabel()
    self.lbl_timeout = FakeLabel()
    self.lbl_time = FakeLabel()
    self.lbl_explored = FakeLabel()
    self.lbl_length = FakeLabel()
    self.lbl_distance = FakeLabel()
    self.lbl_latency = FakeLabel()
    self.lbl_algorithm = FakeLabel()
    self.lbl_method = FakeLabel()
    self.repair_stats = {}

  def update_cell(self, _r, _c):
    pass


def make_grid(rows=20, cols=20, start=(0, 0), end=(0, 5)):
  grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
  grid[start[0]][start[1]] = START
  grid[end[0]][end[1]] = END
  return grid


def test_f017_recalcul_puis_invalidation():
  grid = make_grid()
  path, _, _, _ = run_astar(grid, (0, 0), (0, 5))
  assert path

  stub = StubUI(grid, (0, 0), (0, 5))
  stub._apply_path(path)
  assert stub.current_path == path
  assert stub.path_length == len(path)
  assert path_state_consistent(grid, stub.current_path, stub.robot_pos, stub.end)
  assert path_cells_in(grid) == set()
  assert stub.canvas.state == "normal"

  stub._invalidate_path()
  assert stub.current_path == []
  assert stub.path_length == 0
  assert path_state_consistent(grid, stub.current_path, stub.robot_pos, stub.end)
  assert path_cells_in(grid) == set()
  assert stub.canvas.state == "hidden"


def test_f017_deplacement_du_depart_invalide_sans_case_path():
  grid = make_grid()
  path, _, _, _ = run_astar(grid, (0, 0), (0, 5))
  stub = StubUI(grid, (0, 0), (0, 5))
  stub._apply_path(path)

  # Le robot (donc le départ) est déplacé loin de l'ancien chemin.
  stub.modify_cell((5, 5))

  assert stub.start == (5, 5)
  assert stub.robot_pos == (5, 5)
  assert stub.current_path == []
  assert path_state_consistent(grid, stub.current_path, stub.robot_pos, stub.end)
  assert path_cells_in(grid) == set()


def test_f017_obstacles_aleatoires_gardent_un_seul_etat():
  grid = make_grid()
  robot_pos, end = (0, 0), (0, 5)
  stub = StubUI(grid, robot_pos, end)
  rng = random.Random(2026)

  for _ in range(60):
    path, _, _, _, replanned, _limit = refreshed_path(
        grid, stub.robot_pos, stub.end, stub.current_path
    )
    if replanned:
      if path:
        stub._apply_path(path)
      else:
        stub._invalidate_path()
    assert path_state_consistent(
        grid, stub.current_path, stub.robot_pos, stub.end
    )
    assert path_cells_in(grid) == set()

    blocks, frees = random_obstacle_changes(
        grid, stub.robot_pos, stub.end, rng, 4
    )
    for r, c in blocks:
      grid[r][c] = OBSTACLE
    for r, c in frees:
      grid[r][c] = EMPTY
    assert path_cells_in(grid) == set()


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
