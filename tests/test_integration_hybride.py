"""Tests d'intégration de la stratégie hybride B+A (LOT 17), sans Tk."""

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ui import ModernPathfindingUI


class FakeLabel:
    def __init__(self):
        self.text = ""

    def config(self, **kwargs):
        if "text" in kwargs:
            self.text = kwargs["text"]


def metrics_stub(method=None):
    stub = SimpleNamespace()
    for name in (
        "lbl_algorithm",
        "lbl_method",
        "lbl_time",
        "lbl_explored",
        "lbl_length",
        "lbl_distance",
        "lbl_latency",
    ):
        setattr(stub, name, FakeLabel())
    stub.algorithm = "Anytime"
    stub.repair_stats = {} if method is None else {"method": method}
    stub.calc_time = 1.0
    stub.explored_nodes = 2
    stub.path_length = 3
    stub.geometric_length = 3.0
    stub.callback_latency = 0.5
    return stub


def test_lot17_metrique_methode_affichee():
    stub = metrics_stub("local")
    ModernPathfindingUI.update_metrics_display(stub)
    assert stub.lbl_method.text == "Méthode : réparation locale"

    stub = metrics_stub("global")
    ModernPathfindingUI.update_metrics_display(stub)
    assert stub.lbl_method.text == "Méthode : recalcul global"

    stub = metrics_stub()
    ModernPathfindingUI.update_metrics_display(stub)
    assert stub.lbl_method.text == "Méthode : -"


def test_lot17_interface_cable_reparation_et_stats():
    source = (ROOT / "ui.py").read_text(encoding="utf-8")
    assert "Réparation locale" in source
    assert "repair_status_message" in source
    assert source.count("repair=self.repair_enabled.get()") == 2
    assert source.count("stats=stats") >= 2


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
