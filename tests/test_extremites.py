"""Tests sans fenêtre du déplacement des extrémités (F-032).

`modify_cell` est appelée sur un objet factice : aucun `tk.Tk` n'est créé,
mais la méthode réelle de `ModernPathfindingUI` est exécutée.
"""

import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, END, ROBOT, START
from ui import ModernPathfindingUI


def make_ui(mode, start, end, robot_pos):
    """Objet minimal portant les attributs lus par `modify_cell`."""
    ui = SimpleNamespace()
    ui.grid = [[EMPTY for _ in range(5)] for _ in range(5)]
    ui.mode = mode
    ui.start = start
    ui.end = end
    ui.robot_pos = robot_pos
    ui.is_moving = False
    ui.current_path = []
    ui.grid[start[0]][start[1]] = START
    ui.grid[end[0]][end[1]] = END
    ui.updated = []
    ui.update_cell = lambda r, c: ui.updated.append((r, c))
    ui._invalidate_path = lambda: None
    return ui


def test_f032_demarrer_ailleurs_garde_l_arrivee():
    # Le robot est arrivé : sa case est END, pas ROBOT.
    ui = make_ui("start", start=(0, 0), end=(2, 2), robot_pos=(2, 2))
    ModernPathfindingUI.modify_cell(ui, (1, 1))

    assert ui.robot_pos == (1, 1)
    assert ui.grid[1][1] == ROBOT
    assert ui.grid[2][2] == END, "la case d'arrivée reste END"
    assert ui.grid[0][0] == EMPTY


def test_f032_deplacer_l_arrivee_garde_le_robot():
    # Le robot est arrivé, puis l'arrivée part ailleurs : il redevient ROBOT.
    ui = make_ui("end", start=(0, 0), end=(2, 2), robot_pos=(2, 2))
    ModernPathfindingUI.modify_cell(ui, (4, 4))

    assert ui.end == (4, 4)
    assert ui.grid[4][4] == END
    assert ui.robot_pos == (2, 2)
    assert ui.grid[2][2] == ROBOT, "le robot ne doit pas devenir invisible"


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
