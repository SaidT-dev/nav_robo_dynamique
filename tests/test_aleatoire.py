"""Tests sans tkinter des obstacles aléatoires reproductibles (F-006)."""

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, END, OBSTACLE, PATH, RANDOM_OBSTACLE_DENSITY, START
from simulation import (
    random_obstacle_changes,
    random_obstacle_field,
)


def make_grid(rows=12, cols=12, obstacles=(), start=(0, 0), end=(0, 11)):
  grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
  for r, c in obstacles:
    grid[r][c] = OBSTACLE
  grid[start[0]][start[1]] = START
  grid[end[0]][end[1]] = END
  return grid


def test_f006_meme_graine_meme_suite():
  obstacles = [(1, c) for c in range(0, 10, 2)] + [(2, c) for c in range(1, 10, 3)]
  grid = make_grid(obstacles=obstacles)
  robot_pos, end = (0, 0), (0, 11)

  first = [
      random_obstacle_changes(grid, robot_pos, end, random.Random(42), 3)
      for _ in range(25)
  ]
  second = [
      random_obstacle_changes(grid, robot_pos, end, random.Random(42), 3)
      for _ in range(25)
  ]
  assert first == second, "même graine : même suite de changements"

  other = [
      random_obstacle_changes(grid, robot_pos, end, random.Random(43), 3)
      for _ in range(25)
  ]
  assert other != first, "graine différente : suite différente"

  # Les deux effets existent bien : des cases se bloquent et se libèrent.
  assert any(blocks for blocks, _ in first)
  assert any(frees for _, frees in first)


def test_f006_jamais_sur_le_robot_ni_la_destination():
  grid = make_grid(
      rows=20,
      cols=20,
      obstacles=[(r, c) for r in range(20) for c in range(20) if (r + c) % 2],
      start=(3, 3),
      end=(17, 17),
  )
  robot_pos, end = (3, 3), (17, 17)

  for seed in range(40):
    rng = random.Random(seed)
    for _ in range(10):
      blocks, frees = random_obstacle_changes(grid, robot_pos, end, rng, 4)
      assert robot_pos not in blocks
      assert end not in blocks
      assert robot_pos not in frees
      assert end not in frees
      for cell in blocks:
        r, c = cell
        assert grid[r][c] in (EMPTY, PATH)
      for cell in frees:
        r, c = cell
        assert grid[r][c] == OBSTACLE
      # Les deux listes sont disjointes : aucune case bloquée puis libérée.
      assert not set(blocks) & set(frees)


def test_f006_grille_aleatoire_reproductible():
  grid = make_grid(rows=40, cols=40, start=(2, 2), end=(37, 37))
  robot_pos, end = (2, 2), (37, 37)

  first = random_obstacle_field(
      grid, robot_pos, end, random.Random(2026), RANDOM_OBSTACLE_DENSITY
  )
  second = random_obstacle_field(
      grid, robot_pos, end, random.Random(2026), RANDOM_OBSTACLE_DENSITY
  )
  assert first == second
  assert robot_pos not in first and end not in first

  # Densité proche de la demande (10 % des 1600 cases, marges larges).
  assert 120 <= len(first) <= 200

  # Densité nulle : champ vide, quel que soit le générateur.
  assert (
      random_obstacle_field(grid, robot_pos, end, random.Random(1), 0) == []
  )


def test_f006_taux_zero_aucun_changement():
  grid = make_grid(obstacles=[(1, 1), (1, 2), (2, 1)])
  rng = random.Random(7)
  for _ in range(10):
    blocks, frees = random_obstacle_changes(grid, (0, 0), (0, 11), rng, 0)
    assert blocks == []
    assert frees == []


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
