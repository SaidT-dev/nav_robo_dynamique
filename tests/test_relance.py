"""Tests F-034 : relance du calcul quand le timeout laisse un chemin vide.

Aucune fenêtre Tk : la relance et ses messages sont des fonctions pures de
`simulation.py`. Le mur en U vérifie le comportement complet de
`refreshed_path` avec une limite de départ de 0 ms.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, MAX_RETRY_LIMIT_MS, MIN_RETRY_LIMIT_MS, OBSTACLE
from simulation import (
    limit_status,
    next_free_step,
    next_retry_limit,
    refreshed_path,
    search_with_retry,
)


def test_f034_limite_doublee_avec_plancher_et_plafond():
  assert MIN_RETRY_LIMIT_MS == 10
  assert MAX_RETRY_LIMIT_MS == 2000
  assert next_retry_limit(0) == 10
  assert next_retry_limit(10) == 20
  assert next_retry_limit(100) == 200
  assert next_retry_limit(1000) == 2000
  assert next_retry_limit(2000) == 2000
  assert next_retry_limit(5000) == 5000


def test_f034_succes_au_second_essai():
  calls = []

  def fake_search(grid, start, end, time_limit_ms):
    calls.append(time_limit_ms)
    if len(calls) == 1:
      return [], 1.0, 7, True
    return [(0, 1), (0, 2)], 2.0, 3, False

  path, elapsed, explored, timed_out, used = search_with_retry(
      None, (0, 0), (0, 2), 0, fake_search
  )
  assert calls == [0, MIN_RETRY_LIMIT_MS]
  assert path == [(0, 1), (0, 2)]
  assert elapsed == 3.0
  assert explored == 10
  assert timed_out is False
  assert used == 10


def test_f034_depart_zero_puis_dix_puis_vingt():
  calls = []

  def fake_search(grid, start, end, time_limit_ms):
    calls.append(time_limit_ms)
    if len(calls) < 3:
      return [], 0.5, 4, True
    return [(0, 1)], 0.5, 4, False

  _path, _elapsed, _explored, _timed_out, used = search_with_retry(
      None, (0, 0), (0, 2), 0, fake_search
  )
  assert calls[:3] == [0, 10, 20]
  assert used == 20


def test_f034_plafond_respecte():
  calls = []

  def always_timeout(grid, start, end, time_limit_ms):
    calls.append(time_limit_ms)
    return [], 1.0, 5, True

  path, elapsed, explored, timed_out, used = search_with_retry(
      None, (0, 0), (0, 2), 0, always_timeout
  )
  assert path == []
  assert timed_out is True
  assert used == MAX_RETRY_LIMIT_MS
  assert calls[0] == 0
  assert calls[-1] == MAX_RETRY_LIMIT_MS
  assert all(limit <= MAX_RETRY_LIMIT_MS for limit in calls)
  assert calls == sorted(calls)
  assert elapsed == float(len(calls))
  assert explored == 5 * len(calls)


def test_f034_pas_de_relance_sans_timeout():
  calls = []

  def failure(grid, start, end, time_limit_ms):
    calls.append(time_limit_ms)
    return [], 1.0, 5, False

  path, _elapsed, _explored, timed_out, used = search_with_retry(
      None, (0, 0), (0, 2), 0, failure
  )
  assert calls == [0]
  assert path == []
  assert timed_out is False
  assert used == 0


def test_f034_pas_de_relance_avec_chemin_partiel():
  calls = []

  def partial(grid, start, end, time_limit_ms):
    calls.append(time_limit_ms)
    return [(0, 1)], 1.0, 5, True

  path, _elapsed, _explored, timed_out, used = search_with_retry(
      None, (0, 0), (0, 2), 0, partial
  )
  assert calls == [0]
  assert path == [(0, 1)]
  assert timed_out is True
  assert used == 0


def test_f034_messages_de_limite():
  assert limit_status(0, 10, [(0, 1)], False) == "Limite élargie à 10 ms"
  assert limit_status(100, 200, [], True) == "Limite élargie à 200 ms"
  assert limit_status(100, 100, [], False) == ""
  assert limit_status(0, MAX_RETRY_LIMIT_MS, [], True) == (
      "Temps de calcul insuffisant"
  )
  assert limit_status(0, MAX_RETRY_LIMIT_MS, [(0, 1)], True) == (
      "Limite élargie à 2000 ms"
  )


def test_f034_mur_en_u_robot_dans_la_poche():
  rows = cols = 40
  grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
  # Poche ouverte vers le haut, arrivée sous le fond : le robot doit sortir,
  # contourner le U puis redescendre.
  for r in range(5, 31):
    grid[r][10] = OBSTACLE
    grid[r][20] = OBSTACLE
  for c in range(10, 21):
    grid[30][c] = OBSTACLE

  robot_pos = (28, 15)
  end = (38, 15)
  path = []
  replans = 0

  for _ in range(500):
    path, _elapsed, _explored, _timed_out, replanned, _used = refreshed_path(
        grid, robot_pos, end, path, 0
    )
    if replanned:
      replans += 1
    if robot_pos == end:
      break
    step = next_free_step(grid, path)
    assert step is not None, "chemin vide : le robot ne peut plus avancer"
    path.pop(0)
    robot_pos = step

  assert robot_pos == end, "le robot doit sortir de la poche"
  assert replans > 0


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
