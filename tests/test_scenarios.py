"""Tests F-026 : scénarios JSON purs (lecture, écriture, validation).

Aucune fenêtre Tk n'est ouverte : les boîtes de dialogue sont seulement
vérifiées dans le source de `ui.py`, les fonctions testées vivent dans
`scenario.py`.
"""

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from algorithms import RUNNERS
from scenario import (
    ScenarioError,
    grid_from_scenario,
    load_scenario,
    obstacles_from_grid,
    save_scenario,
    validate_scenario,
)

SCENARIOS = ROOT / "scenarios"


def scenario_data(**overrides):
  data = {
      "version": 1,
      "rows": 6,
      "cols": 6,
      "obstacles": [[2, 3], [1, 1]],
      "start": [0, 0],
      "end": [5, 5],
      "seed": 20261114,
      "algorithm": "A*",
      "time_limit_ms": 100,
      "random_obstacles": False,
  }
  data.update(overrides)
  return data


def expect_error(data):
  try:
    validate_scenario(data)
  except ScenarioError as exc:
    return str(exc)
  raise AssertionError("ScenarioError attendue")


def test_f026_aller_retour_json():
  with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "scenario.json"
    saved = save_scenario(path, scenario_data())
    loaded = load_scenario(path)

    assert loaded == saved
    assert loaded["obstacles"] == [[1, 1], [2, 3]]
    assert loaded["start"] == [0, 0]
    assert loaded["end"] == [5, 5]
    assert loaded["seed"] == 20261114
    assert loaded["algorithm"] == "A*"
    assert loaded["time_limit_ms"] == 100
    assert loaded["random_obstacles"] is False
    assert path.read_text(encoding="utf-8").endswith("\n")


def test_f026_fichier_json_invalide_message_clair():
  with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "casse.json"
    path.write_text('{"rows": 10,', encoding="utf-8")
    try:
      load_scenario(path)
    except ScenarioError as exc:
      message = str(exc)
    else:
      raise AssertionError("ScenarioError attendue")
    assert "JSON invalide" in message
    assert "ligne" in message


def test_f026_fichier_absent_ne_plante_pas():
  path = SCENARIOS / "inexistant.json"
  message = ""
  try:
    load_scenario(path)
  except ScenarioError as exc:
    message = str(exc)
  assert "illisible" in message


def test_f026_champs_manquants_et_valeurs_invalides():
  missing = scenario_data()
  del missing["seed"]
  assert "seed" in expect_error(missing)

  assert "rows" in expect_error(scenario_data(rows=0))
  assert "start" in expect_error(scenario_data(start=[9, 9]))
  assert "distinctes" in expect_error(
      scenario_data(start=[5, 5], end=[5, 5])
  )
  assert "obstacles[0]" in expect_error(
      scenario_data(obstacles=[[0, 0]])
  )
  assert "algorithm" in expect_error(scenario_data(algorithm="Magic"))
  assert "time_limit_ms" in expect_error(scenario_data(time_limit_ms=-1))
  assert "booléen" in expect_error(scenario_data(random_obstacles="oui"))
  assert "rows" in expect_error(scenario_data(rows=True))


def test_f026_grille_et_obstacles_sans_tk():
  data = validate_scenario(scenario_data())
  grid = grid_from_scenario(data)
  assert len(grid) == 6 and len(grid[0]) == 6
  assert obstacles_from_grid(grid) == [[1, 1], [2, 3]]
  assert grid[0][0] != 0  # ROBOT sur le départ
  assert grid[5][5] != 0  # END sur l'arrivée


def test_f026_les_trois_scenarios_sont_valides():
  expected = {
      "n1_mur_fixe.json": False,
      "n2_aleatoire_graine.json": True,
      "n3_dense_limite_courte.json": False,
  }
  for name, random_active in expected.items():
    scenario = load_scenario(SCENARIOS / name)
    assert scenario["rows"] == 100 and scenario["cols"] == 100
    assert scenario["obstacles"], f"{name} doit avoir des obstacles"
    assert scenario["random_obstacles"] is random_active
    assert scenario["algorithm"] in ("A*", "BFS", "Dijkstra", "Greedy")

  n1 = load_scenario(SCENARIOS / "n1_mur_fixe.json")
  assert len(n1["obstacles"]) >= 50

  n2 = load_scenario(SCENARIOS / "n2_aleatoire_graine.json")
  assert n2["seed"] == 20261114

  n3 = load_scenario(SCENARIOS / "n3_dense_limite_courte.json")
  assert n3["time_limit_ms"] == 0
  assert len(n3["obstacles"]) > len(n2["obstacles"])


def test_n4_hybride_charge_et_valide():
  scenario = load_scenario(SCENARIOS / "n4_hybride.json")
  assert scenario["rows"] == 100 and scenario["cols"] == 100
  assert 1500 <= len(scenario["obstacles"]) <= 2000
  assert scenario["random_obstacles"] is True
  assert scenario["algorithm"] == "Anytime"
  assert scenario["time_limit_ms"] == 1
  grid = grid_from_scenario(scenario)
  assert grid[scenario["start"][0]][scenario["start"][1]] != 0
  assert grid[scenario["end"][0]][scenario["end"][1]] != 0


def test_f026_interface_reliee_aux_dialogues():
  import ui

  assert hasattr(ui.ModernPathfindingUI, "load_scenario_dialog")
  assert hasattr(ui.ModernPathfindingUI, "save_scenario_dialog")
  assert hasattr(ui.ModernPathfindingUI, "apply_scenario")

  source = (ROOT / "ui.py").read_text(encoding="utf-8")
  assert "filedialog.askopenfilename" in source
  assert "filedialog.asksaveasfilename" in source
  assert "Charger…" in source
  assert "Sauvegarder…" in source
  assert "messagebox.showerror" in source


def test_n3_dense_depasse_la_limite_courte():
  """Vérifie que le scénario N3 démontre bien le dépassement de temps (F-003).

  Depuis F-030, A* va beaucoup plus vite : un scénario mal calibré pourrait
  finir sous la limite de 0 ms et ne plus rien démontrer. On utilise
  l'algorithme et la limite du fichier, pas de retry (F-034) ici : c'est le
  calcul borné brut que la démonstration doit montrer.
  """
  scenario = load_scenario(SCENARIOS / "n3_dense_limite_courte.json")
  grid = grid_from_scenario(scenario)
  path, _elapsed, _explored, timed_out = RUNNERS[scenario["algorithm"]](
      grid,
      tuple(scenario["start"]),
      tuple(scenario["end"]),
      scenario["time_limit_ms"],
  )
  assert scenario["time_limit_ms"] == 0
  assert timed_out is True, (
      "N3 doit dépasser sa limite courte malgré F-030 ; "
      "sinon recalibrer le fichier de scénario"
  )
  assert path, "le dépassement doit laisser un chemin partiel"


if __name__ == "__main__":
  failures = 0
  for name, func in sorted(globals().items()):
    if name.startswith("test_") and callable(func):
      try:
        func()
        print(f"OK   {name}")
      except Exception as exc:  # noqa: BLE001
        failures += 1
        print(f"FAIL {name} : {type(exc).__name__}: {exc}")
  sys.exit(1 if failures else 0)
