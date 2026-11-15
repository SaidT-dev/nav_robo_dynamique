"""Tests sans tkinter : obstacles aléatoires (F-006), recalcul à la disparition
(F-007), départ = arrivée (F-014) et scénario de robustesse sur 200 ticks."""

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, END, OBSTACLE, PATH, RANDOM_OBSTACLE_DENSITY, START
from pathfinding import run_astar
from simulation import (
    at_destination,
    destination_message,
    disappearance_needs_replan,
    next_free_step,
    no_path_message,
    path_is_clear,
    random_obstacle_changes,
    random_obstacle_field,
    refreshed_path,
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


def test_f031_tirage_independant_de_la_position_du_robot():
  # Deux positions de robot différentes, même graine et même grille : les
  # cases tirées doivent être les mêmes, hors robot et arrivée.
  obstacles = [(1, c) for c in range(0, 10, 2)] + [(2, c) for c in range(1, 10)]
  grid = make_grid(rows=10, cols=10, obstacles=obstacles, start=(0, 0), end=(0, 9))
  end = (0, 9)
  first_robot, second_robot = (4, 4), (8, 1)

  blocks_a, frees_a = random_obstacle_changes(
      grid, first_robot, end, random.Random(123), 5
  )
  blocks_b, frees_b = random_obstacle_changes(
      grid, second_robot, end, random.Random(123), 5
  )

  assert set(blocks_a) - {first_robot} == set(blocks_b) - {second_robot}
  assert set(frees_a) == set(frees_b)
  assert first_robot not in blocks_a and second_robot not in blocks_b
  assert end not in blocks_a and end not in blocks_b


def test_f007_recalcul_seulement_si_raccourci():
  # Détour autour de (1, 2) : le débloquer relie le robot à (2, 2) en 2 pas
  # au lieu de 6, donc un recalcul est utile.
  robot_pos = (0, 2)
  detour = [(0, 3), (0, 4), (1, 4), (2, 4), (2, 3), (2, 2)]
  assert disappearance_needs_replan(detour, robot_pos, [(1, 2)])

  # Case débloquée loin du chemin : aucun recalcul.
  assert not disappearance_needs_replan(detour, robot_pos, [(9, 9)])

  # Un seul voisin sur le chemin : aucun recalcul (il faut une entrée et une
  # sortie).
  assert not disappearance_needs_replan(detour, robot_pos, [(0, 5)])

  # Gain nul : passer par la case coûte autant que le chemin actuel.
  short = [(1, 0), (1, 1)]
  assert not disappearance_needs_replan(short, (0, 0), [(0, 1)])
  # ... alors qu'un écart de 3 pas ou plus laisse un gain d'au moins 1.
  longer = [(1, 0), (2, 0), (1, 1)]
  assert disappearance_needs_replan(longer, (0, 0), [(0, 1)])

  # Aucun chemin : rien à raccourcir.
  assert not disappearance_needs_replan([], robot_pos, [(1, 2)])
  assert not disappearance_needs_replan(detour, robot_pos, [])


def test_f014_depart_egal_arrivee():
  grid = make_grid(rows=6, cols=6, start=(3, 3), end=(3, 3))
  pos = (3, 3)
  assert at_destination(pos, pos)
  assert not at_destination((3, 3), (3, 4))

  # Aucun calcul : durée, nœuds et recalcul restent à zéro.
  path, elapsed, explored, timed_out, replanned = refreshed_path(
      grid, pos, pos, [], 100
  )
  assert path == []
  assert elapsed == 0.0
  assert explored == 0
  assert timed_out is False
  assert replanned is False

  # A* reste utilisable et ne plante pas sur départ = arrivée.
  raw, _, explored, timed_out = run_astar(grid, pos, pos, 100)
  assert raw == []
  assert timed_out is False
  assert explored == 1

  # Message explicite : arrivée immédiate, pas « aucun chemin ».
  assert destination_message(pos, pos, []) == "Robot déjà à destination"
  assert destination_message((3, 3), (3, 4), []) == no_path_message([])
  assert destination_message((3, 3), (3, 4), [(3, 4)]) == ""


def plan(grid, robot_pos, end):
  """Chemin complet ou None si A* échoue."""
  fresh = run_astar(grid, robot_pos, end, 1000)[0]
  return None if fresh is None else list(fresh)


def test_robustesse_200_ticks_obstacles_aleatoires():
  rows = cols = 100
  grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
  robot_pos = (2, 2)
  end = (52, 52)  # 100 pas : tient dans les 200 ticks.
  rng = random.Random(20261114)
  path = []
  replans = 0
  no_path = False
  moves = 0

  # Même champ initial que l'interface (10 %), avec la même graine.
  for r, c in random_obstacle_field(
      grid, robot_pos, end, rng, RANDOM_OBSTACLE_DENSITY
  ):
    grid[r][c] = OBSTACLE

  for _ in range(200):
    if robot_pos == end:
      break

    blocks, frees = random_obstacle_changes(grid, robot_pos, end, rng, 2)
    for r, c in frees:
      grid[r][c] = EMPTY
    shortcut = disappearance_needs_replan(path, robot_pos, frees)
    for r, c in blocks:
      grid[r][c] = OBSTACLE

    blocked = any(cell in path for cell in blocks)
    if shortcut or blocked or not path or not path_is_clear(grid, path):
      fresh = plan(grid, robot_pos, end)
      replans += 1
      if fresh is None:
        path = []
        no_path = True
        break
      path = fresh

    step = next_free_step(grid, path)
    if step is None:
      fresh = plan(grid, robot_pos, end)
      replans += 1
      if fresh is None:
        path = []
        no_path = True
        break
      path = fresh
      step = next_free_step(grid, path)
      if step is None:
        no_path = True
        break

    assert grid[step[0]][step[1]] != OBSTACLE, "le robot ne traverse pas d'obstacle"
    robot_pos = step
    if path:
      path.pop(0)
    moves += 1

  # Issue toujours définie : arrivée ou message « aucun chemin ».
  assert robot_pos == end or no_path
  assert robot_pos != end or not no_path
  assert moves > 0
  print(
      f"     F-006 : {moves} pas, {replans} recalculs, "
      f"arrivée={'oui' if robot_pos == end else 'non'}, "
      f"aucun_chemin={no_path}"
  )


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
