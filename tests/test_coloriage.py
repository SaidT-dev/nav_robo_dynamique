"""Tests sans tkinter du coloriage des cases explorées (F-037).

`explored_out` doit recevoir exactement les nœuds comptés, sans changer le
résultat de la recherche ; seules les cases vides sont coloriées.
"""

import random
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from algorithms import RUNNERS
from config import COLOR_EXPLORED, EMPTY, OBSTACLE
from ui import ModernPathfindingUI


def random_grid(seed, rows=40, cols=40, density=0.25):
    rng = random.Random(seed)
    grid = [
            [OBSTACLE if rng.random() < density else EMPTY for _ in range(cols)]
            for _ in range(rows)
    ]
    grid[0][0] = EMPTY
    grid[rows - 1][cols - 1] = EMPTY
    return grid


def test_f037_cases_notees_egales_au_compte():
    for seed in range(20):
        grid = random_grid(seed)
        for name, runner in RUNNERS.items():
            cells = []
            path, _t, explored, _to = runner(grid, (0, 0), (39, 39), 1000, explored_out=cells)
            assert len(cells) == explored, name
            if name == "Anytime":
                # Somme des passes : une case peut être revue d'une passe à l'autre.
                assert len(set(cells)) <= explored, f"{name} : doublon"
            else:
                assert len(set(cells)) == explored, f"{name} : doublon"
            assert all(grid[r][c] != OBSTACLE for r, c in cells), name


def test_f037_option_ne_change_pas_le_resultat():
    for seed in range(20):
        grid = random_grid(seed)
        for name, runner in RUNNERS.items():
            plain = runner(grid, (0, 0), (39, 39), 1000)
            noted = runner(grid, (0, 0), (39, 39), 1000, explored_out=[])
            assert plain[0] == noted[0] and plain[2] == noted[2], name


def test_f037_a_etoile_explore_moins_que_dijkstra():
    grid = random_grid(1, 60, 60, 0.15)
    a, d = [], []
    RUNNERS["A*"](grid, (0, 0), (59, 59), 1000, explored_out=a)
    RUNNERS["Dijkstra"](grid, (0, 0), (59, 59), 1000, explored_out=d)
    assert len(a) < len(d)


class FakeCanvas:
    def __init__(self):
        self.fills = {}

    def itemconfig(self, item, **kwargs):
        if "fill" in kwargs:
            self.fills[item] = kwargs["fill"]


def make_ui():
    ui = SimpleNamespace()
    ui.grid = [[EMPTY, OBSTACLE], [EMPTY, EMPTY]]
    ui.view = {}
    ui.cell_items = {(r, c): (r, c) for r in range(2) for c in range(2)}
    ui.cell_texts = {}
    ui.cell_size = 8
    ui.canvas = FakeCanvas()
    ui.explored_cells = set()
    ui.update_cell = lambda r, c: ModernPathfindingUI.update_cell(ui, r, c)
    return ui


def test_f037_coloriage_puis_effacement():
    ui = make_ui()
    for r in range(2):
        for c in range(2):
            ui.update_cell(r, c)
    ModernPathfindingUI._set_explored(ui, [(0, 0), (0, 1), (1, 0)])
    assert ui.canvas.fills[(0, 0)] == COLOR_EXPLORED
    assert ui.canvas.fills[(1, 0)] == COLOR_EXPLORED
    assert ui.canvas.fills[(0, 1)] != COLOR_EXPLORED, "un obstacle garde sa couleur"
    ModernPathfindingUI._set_explored(ui, [])
    assert ui.canvas.fills[(0, 0)] != COLOR_EXPLORED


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
