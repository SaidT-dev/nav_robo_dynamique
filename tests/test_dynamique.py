"""Tests sans tkinter de la logique dynamique (F-001, F-004, F-005, F-008, F-009)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import COLS, EMPTY, END, OBSTACLE, ROWS, START
from simulation import (
    is_free,
    next_free_step,
    no_path_message,
    path_is_clear,
    path_matches,
    path_pixels,
    refreshed_path,
)


def make_grid(obstacles=(), start=(0, 0), end=(0, 5)):
  grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
  for r, c in obstacles:
    grid[r][c] = OBSTACLE
  grid[start[0]][start[1]] = START
  grid[end[0]][end[1]] = END
  return grid


def test_f001_chemin_en_coordonnees_pixels():
  # Le tracé commence au centre du robot puis suit les centres des cases.
  points = path_pixels([(2, 3), (2, 4)], (2, 2), 10)
  assert points == [(25.0, 25.0), (35.0, 25.0), (45.0, 25.0)]

  # Aucun chemin : aucun point, donc la ligne peut être masquée.
  assert path_pixels([], (2, 2), 10) == []

  # La ligne raccourcit quand le robot avance.
  assert len(path_pixels([(2, 3), (2, 4)], (2, 2), 10)) == 3
  assert len(path_pixels([(2, 4)], (2, 3), 10)) == 2

  # Une case égale à la position du robot ne crée pas de segment nul.
  assert path_pixels([(2, 2), (2, 3)], (2, 2), 10) == path_pixels(
      [(2, 3)], (2, 2), 10
  )


def test_f008_deplacement_depart_ou_arrivee_invalide_le_chemin():
  path = [(2, 1), (2, 2), (2, 3)]
  assert path_matches(path, (2, 0), (2, 3))

  # Départ déplacé : le chemin ne part plus du robot.
  assert not path_matches(path, (5, 5), (2, 3))

  # Arrivée déplacée : le chemin ne finit plus sur la destination.
  assert not path_matches(path, (2, 0), (9, 9))

  # Chemin vide : rien à afficher.
  assert not path_matches([], (2, 0), (2, 3))


def test_f009_message_aucun_chemin():
  message = no_path_message([])
  assert message != ""
  assert "Aucun" in message
  assert no_path_message([(0, 1)]) == ""


def test_is_free():
  grid = make_grid(obstacles=[(0, 1)])
  assert is_free(grid, (0, 0))
  assert not is_free(grid, (0, 1))


def test_f004_recalcul_impossible_invalide_chemin_perime():
  # Couloir de la ligne 0, ligne 1 entièrement bloquée : aucune alternative.
  grid = make_grid(
      obstacles=[(1, c) for c in range(COLS)], start=(0, 0), end=(0, 5)
  )
  path, _, _, _, _, _limit = refreshed_path(grid, (0, 0), (0, 5), [])
  assert path == [(0, 1), (0, 2), (0, 3), (0, 4), (0, 5)]

  # Le robot avance d'une case puis un obstacle coupe le couloir.
  pos = next_free_step(grid, path)
  assert pos == (0, 1)
  path = path[1:]
  grid[0][2] = OBSTACLE
  assert not path_is_clear(grid, path)

  # Recalcul impossible : le chemin périmé est invalidé.
  path, _, _, _, replanned, _limit = refreshed_path(grid, pos, (0, 5), path)
  assert replanned
  assert path == []

  # Le robot ne traverse jamais l'obstacle.
  for _ in range(10):
    path, _, _, _, _, _limit = refreshed_path(grid, pos, (0, 5), path)
    if not path:
      break
    step = next_free_step(grid, path)
    assert step is not None
    assert is_free(grid, step)
    pos = step
    path = path[1:]
  assert pos != (0, 2)
  assert path == []


def test_f005_obstacle_a_l_arret_invalide_le_chemin_perime():
  # Robot à l'arrêt ; un détour existe (lignes 1 et 3).
  grid = make_grid(start=(2, 0), end=(2, 4))
  stale, _, _, _, _, _limit = refreshed_path(grid, (2, 0), (2, 4), [])
  assert stale == [(2, 1), (2, 2), (2, 3), (2, 4)]

  # Obstacle posé sur le chemin alors que is_moving est faux.
  grid[2][2] = OBSTACLE
  assert not path_is_clear(grid, stale)

  path, _, _, _, replanned, _limit = refreshed_path(grid, (2, 0), (2, 4), stale)
  assert replanned
  assert path != stale
  assert path_is_clear(grid, path)
  assert (2, 2) not in path
  assert next_free_step(grid, path) != (2, 2)


def test_limite_obstacle_sur_la_case_suivante():
  grid = make_grid(obstacles=[(0, 1)], start=(0, 0), end=(0, 2))
  stale = [(0, 1), (0, 2)]
  assert next_free_step(grid, stale) is None

  path, _, _, _, replanned, _limit = refreshed_path(grid, (0, 0), (0, 2), stale)
  assert replanned
  assert path_is_clear(grid, path)
  assert next_free_step(grid, path) != (0, 1)


def test_limite_obstacle_sur_la_destination():
  grid = make_grid(start=(0, 0), end=(2, 2))
  stale = [(0, 1), (0, 2), (1, 2), (2, 2)]
  grid[2][2] = OBSTACLE

  path, _, _, _, replanned, _limit = refreshed_path(grid, (0, 0), (2, 2), stale)
  assert replanned
  assert path == []


def test_limite_obstacle_hors_chemin_ne_change_rien():
  grid = make_grid(obstacles=[(18, 18)], start=(0, 0), end=(0, 4))
  stale = [(0, 1), (0, 2), (0, 3), (0, 4)]

  path, _, _, _, replanned, _limit = refreshed_path(grid, (0, 0), (0, 4), stale)
  assert not replanned
  assert path == stale
  assert next_free_step(grid, path) == (0, 1)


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
