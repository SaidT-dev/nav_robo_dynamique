"""Tests sans fenêtre des obstacles carrés (F-035).

Taille 1 = ancien comportement ; taille > 1 = carrés posés au clic ou au tirage
aléatoire, jamais sur le robot ni l'arrivée.
"""

import random
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import EMPTY, END, OBSTACLE, START
from simulation import block_cells, random_obstacle_changes, random_obstacle_field
from ui import ModernPathfindingUI


def empty_grid(rows=20, cols=20):
    return [[EMPTY for _ in range(cols)] for _ in range(rows)]


def test_f035_carre_centre_et_coupe_au_bord():
    assert block_cells((5, 5), 1, 10, 10) == [(5, 5)]
    assert len(block_cells((5, 5), 3, 10, 10)) == 9
    assert (4, 4) in block_cells((5, 5), 3, 10, 10)
    assert (6, 6) in block_cells((5, 5), 3, 10, 10)
    # Au coin, seules les cases dans la grille restent.
    assert sorted(block_cells((0, 0), 3, 10, 10)) == [(0, 0), (0, 1), (1, 0), (1, 1)]


def test_f035_taille_1_identique_a_l_ancien_tirage():
    grid = empty_grid()
    old = random_obstacle_field(grid, (0, 0), (19, 19), random.Random(7), 0.2)
    new = random_obstacle_field(grid, (0, 0), (19, 19), random.Random(7), 0.2, 1)
    assert old == new


def test_f035_champ_en_blocs_reproductible_et_protege():
    grid = empty_grid(50, 50)
    a = random_obstacle_field(grid, (0, 0), (49, 49), random.Random(3), 0.2, 3)
    b = random_obstacle_field(grid, (0, 0), (49, 49), random.Random(3), 0.2, 3)
    assert a == b and a
    assert (0, 0) not in a and (49, 49) not in a
    assert len(a) == len(set(a))


def test_f035_tick_en_blocs_protege_robot_et_arrivee():
    grid = empty_grid()
    for r in range(5, 10):
        for c in range(5, 10):
            grid[r][c] = OBSTACLE
    rng = random.Random(11)
    for _ in range(50):
        to_block, to_free = random_obstacle_changes(grid, (7, 7), (0, 0), rng, 3, 2)
        assert (7, 7) not in to_block + to_free
        assert (0, 0) not in to_block + to_free
        assert all(grid[r][c] != OBSTACLE for r, c in to_block)
        assert all(grid[r][c] == OBSTACLE for r, c in to_free)


def make_ui(size):
    ui = SimpleNamespace()
    ui.grid = empty_grid(10, 10)
    ui.mode = "obstacle"
    ui.start = ui.robot_pos = (5, 5)
    ui.end = (0, 0)
    ui.grid[5][5] = START
    ui.grid[0][0] = END
    ui.is_moving = False
    ui.current_path = []
    ui.obstacle_size = size
    ui.paint_value = None
    ui.update_cell = lambda r, c: None
    ui._after_obstacle_change = lambda blocked, freed: None
    ui._apply_obstacle_change = (
            lambda cell, blocked: ModernPathfindingUI._apply_obstacle_change(ui, cell, blocked)
    )
    return ui


def count(ui):
    return sum(row.count(OBSTACLE) for row in ui.grid)


def test_f035_clic_pose_puis_efface_un_carre():
    ui = make_ui(3)
    ModernPathfindingUI.modify_cell(ui, (2, 2))
    assert count(ui) == 9
    ModernPathfindingUI.modify_cell(ui, (2, 2))
    assert count(ui) == 0


def test_f035_carre_sur_le_robot_ne_l_ecrase_pas():
    ui = make_ui(3)
    ModernPathfindingUI.modify_cell(ui, (5, 5))
    assert ui.grid[5][5] == START
    assert count(ui) == 8


def test_f035_glisser_garde_l_action_du_clic():
    ui = make_ui(2)
    ui.paint_value = True
    ModernPathfindingUI.modify_cell(ui, (2, 2))
    ModernPathfindingUI.modify_cell(ui, (2, 3))  # centre déjà bloqué : reste posé
    assert ui.grid[2][3] == OBSTACLE and ui.grid[2][4] == OBSTACLE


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
