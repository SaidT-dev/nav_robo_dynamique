"""Tests F-020 : longueur géométrique du chemin, sans tkinter.

F-025 : vérifie que le temps de calcul et la latence du callback complet sont
deux mesures distinctes, sans ouvrir de fenêtre Tk.
"""

import inspect
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, OBSTACLE
from simulation import path_distance
from ui import ModernPathfindingUI


def test_f020_chemin_vide():
    assert path_distance([], (0, 0)) == 0.0


def test_f020_ligne_droite_orthogonale():
    path = [(0, 1), (0, 2), (0, 3)]
    assert path_distance(path, (0, 0)) == 3.0


def test_f020_coude():
    path = [(0, 1), (0, 2), (1, 2), (1, 3)]
    assert path_distance(path, (0, 0)) == 4.0


def test_f020_pas_diagonal_vaut_racine_de_deux():
    assert math.isclose(
        path_distance([(1, 1)], (0, 0)), math.sqrt(2), rel_tol=1e-12
    )


def test_f020_egale_longueur_en_cases_sur_4_directions():
    path = [(0, 1), (0, 2), (1, 2), (2, 2)]
    assert path_distance(path, (0, 0)) == len(path)


def test_f020_grille_obstacle_sans_effet_sur_la_formule():
    grid = [[EMPTY for _ in range(5)] for _ in range(5)]
    grid[2][2] = OBSTACLE
    path = [(0, 1), (0, 2)]
    assert path_distance(path, (0, 0)) == 2.0


class FakeLabel:
    def __init__(self):
        self.text = ""

    def config(self, **kwargs):
        if "text" in kwargs:
            self.text = kwargs["text"]


class LatencyStub:
    _set_latency = ModernPathfindingUI._set_latency

    def __init__(self):
        self.callback_latency = 0.0
        self.lbl_latency = FakeLabel()


def test_f025_latence_calculee_separement():
    stub = LatencyStub()
    started = time.perf_counter() - 0.01
    stub._set_latency(started)
    assert stub.callback_latency >= 10.0
    assert "Latence callback" in stub.lbl_latency.text


def test_f025_callback_mesure_calcul_et_affichage():
    source = inspect.getsource(ModernPathfindingUI.calculate_path)
    assert "callback_start = time.perf_counter()" in source
    assert "_set_latency(callback_start)" in source
    assert "update_metrics_display()" in source

    recalc = inspect.getsource(ModernPathfindingUI.recalculate_dynamic_path)
    assert "callback_start = time.perf_counter()" in recalc
    assert "_set_latency(callback_start)" in recalc


def test_f025_libelles_distincts():
    setup = inspect.getsource(ModernPathfindingUI.setup_ui)
    display = inspect.getsource(ModernPathfindingUI.update_metrics_display)
    assert "Temps de calcul" in setup
    assert "Latence callback" in setup
    assert "Temps de calcul" in display
    assert "Latence callback" in display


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
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"FAIL {name} : {type(exc).__name__}: {exc}")
    total = len([n for n in globals() if n.startswith("test_")])
    print(f"{total - failures} OK, {failures} FAIL")
    sys.exit(1 if failures else 0)
