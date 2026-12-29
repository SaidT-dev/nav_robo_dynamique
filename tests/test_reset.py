"""Tests sans fenêtre de la réinitialisation complète (F-022).

`reset_grid` est appelé sur un objet factice : aucun `tk.Tk` n'est créé, mais
la méthode réelle est exécutée. La vérification visuelle des boutons, du
curseur et des libellés reste manuelle (voir CHANGES.md).
"""

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import (
    DEFAULT_MODE,
    DEFAULT_SPEED_MS,
    DEFAULT_SPEED_SLIDER,
    END,
    ROBOT,
)
from ui import ModernPathfindingUI


class FakeVar:
  """Remplace une variable Tk (BooleanVar)."""

  def __init__(self, value):
    self.value = value

  def get(self):
    return self.value

  def set(self, value):
    self.value = value


class FakeSlider:
  """Remplace un tk.Scale : retient la dernière valeur demandée."""

  def __init__(self):
    self.value = None

  def set(self, value):
    self.value = value


class FakeLabel:
  """Remplace un tk.Label : retient le dernier texte affiché."""

  def __init__(self):
    self.text = None

  def config(self, **options):
    if "text" in options:
      self.text = options["text"]


def make_ui(animation_id=None, random_on=True, random_tick_id="tick"):
  """Objet minimal portant les attributs lus par `reset_grid`."""
  ui = SimpleNamespace()
  ui.animation_id = animation_id
  ui.is_moving = True
  ui.random_tick_id = random_tick_id
  ui.random_enabled = FakeVar(random_on)
  ui.repair_enabled = FakeVar(False)
  ui.repair_stats = {"method": "local"}
  ui.root = SimpleNamespace(after_cancel=lambda ident: None)
  ui.speed_slider = FakeSlider()
  ui.speed_slider.value = 487
  ui.lbl_status = FakeLabel()
  ui.lbl_status.text = "Aucun chemin"
  ui.mode = "start"
  ui.speed_ms = 63
  ui.timed_out = True
  ui.grid = None
  ui.start = None
  ui.end = None
  ui.robot_pos = None
  ui.current_path = [(1, 1)]
  ui.calc_time = 9.0
  ui.explored_nodes = 42
  ui.path_length = 7
  ui.geometric_length = 7.0
  ui.callback_latency = 3.0
  ui.calls = []
  ui.stop_robot = lambda: ui.calls.append("stop_robot")
  ui.apply_random_seed = lambda: ui.calls.append("seed")
  ui.update_metrics_display = lambda: ui.calls.append("metrics")
  ui.draw_grid = lambda: ui.calls.append("draw")
  ui._update_path_line = lambda: ui.calls.append("line")

  def set_mode(mode):
    ui.mode = mode
    ui.calls.append("mode")

  def set_timed_out(value):
    ui.timed_out = value

  ui.set_mode = set_mode
  ui._set_timed_out = set_timed_out
  return ui


def test_f022_mode_edition_reinitialise():
  ui = make_ui()
  ModernPathfindingUI.reset_grid(ui)
  assert ui.mode == DEFAULT_MODE


def test_f022_vitesse_reinitialisee():
  ui = make_ui()
  ModernPathfindingUI.reset_grid(ui)
  assert ui.speed_slider.value == DEFAULT_SPEED_SLIDER
  assert ui.speed_ms == DEFAULT_SPEED_MS


def test_f022_obstacles_aleatoires_desactives():
  ui = make_ui(random_on=True, random_tick_id="tick")
  ModernPathfindingUI.reset_grid(ui)
  assert ui.random_enabled.get() is False
  assert ui.random_tick_id is None


def test_f022_reparation_locale_recochee():
  ui = make_ui()
  ModernPathfindingUI.reset_grid(ui)
  assert ui.repair_enabled.get() is True
  assert ui.repair_stats == {}


def test_f022_messages_et_indicateur_effaces():
  ui = make_ui()
  ModernPathfindingUI.reset_grid(ui)
  assert ui.lbl_status.text == " "
  assert ui.timed_out is False


def test_f022_grille_et_metriques_remises_a_zero():
  ui = make_ui()
  ModernPathfindingUI.reset_grid(ui)
  assert ui.grid[ui.start[0]][ui.start[1]] == ROBOT
  assert ui.grid[ui.end[0]][ui.end[1]] == END
  assert ui.robot_pos == ui.start
  assert ui.current_path == []
  assert ui.calc_time == 0.0
  assert ui.explored_nodes == 0
  assert ui.callback_latency == 0.0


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
