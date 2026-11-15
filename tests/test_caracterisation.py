"""Test de caractérisation de l'algorithme A* (LOT 0).

Le fichier `tests/reference.json` est produit en exécutant le code d'origine
extrait de git (`git show fbed0c6:robot_pathfinding.py`), jamais le code du
répertoire de travail. Le test compare ensuite l'implémentation courante
(`pathfinding.run_astar` si présente, sinon la méthode d'origine) aux résultats
de référence : chemin, longueur et nombre de nœuds explorés.

Le temps de calcul n'est pas comparé (non déterministe).

Régénérer la référence :
    python3 tests/test_caracterisation.py --regen

`--regen` enregistre l'implémentation courante (changement volontaire de
l'ordre du tas, F-030) ; sans option, la référence versionnée est comparée.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = Path(__file__).with_name("reference.json")
ORIGINAL_REV = "fbed0c6"
sys.path.insert(0, str(ROOT))

ROWS, COLS = 20, 20
EMPTY, OBSTACLE, START, END = 0, 1, 2, 3


def make_grid(obstacles=(), start=(0, 0), end=(19, 19), blocked_end=False):
    grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
    for r, c in obstacles:
        grid[r][c] = OBSTACLE
    if blocked_end:
        grid[end[0]][end[1]] = OBSTACLE
    else:
        grid[end[0]][end[1]] = END
    grid[start[0]][start[1]] = START
    return grid


def corridor():
    obstacles = []
    for r in range(ROWS):
        for c in range(COLS):
            if r != 5 or not (2 <= c <= 17):
                obstacles.append((r, c))
    return make_grid(obstacles, start=(5, 2), end=(5, 17))


def maze():
    obstacles = []
    for r in range(4, 16):
        obstacles.append((r, 10))
    for c in range(10, 20):
        if c != 17:
            obstacles.append((4, c))
    for r in range(4, 12):
        if r != 9:
            obstacles.append((r, 16))
    return make_grid(obstacles, start=(2, 2), end=(17, 17))


# (nom, grille, départ, arrivée)
CASES = [
    ("grille_vide", make_grid(start=(0, 0), end=(19, 19)), (0, 0), (19, 19)),
    ("depart_egal_arrivee", make_grid(start=(2, 2), end=(2, 2)), (2, 2), (2, 2)),
    (
        "arrivee_bloquee",
        make_grid(start=(10, 10), end=(10, 15), blocked_end=True),
        (10, 10),
        (10, 15),
    ),
    (
        "aucun_chemin_mur",
        make_grid([(r, 10) for r in range(ROWS)], start=(5, 5), end=(5, 15)),
        (5, 5),
        (5, 15),
    ),
    ("couloir", corridor(), (5, 2), (5, 17)),
    ("ligne_droite", make_grid(start=(0, 0), end=(0, 19)), (0, 0), (0, 19)),
    (
        "obstacles_disperses",
        make_grid(
            [(3, 3), (3, 4), (3, 5), (8, 8), (9, 8), (10, 8), (12, 15), (13, 15)],
            start=(0, 0),
            end=(19, 19),
        ),
        (0, 0),
        (19, 19),
    ),
    (
        "depart_encercle",
        make_grid(
            [(1, 1), (1, 2), (1, 3), (2, 1), (2, 3), (3, 1), (3, 2), (3, 3)],
            start=(2, 2),
            end=(10, 10),
        ),
        (2, 2),
        (10, 10),
    ),
    ("maze", maze(), (2, 2), (17, 17)),
    (
        "arrivee_adjacente",
        make_grid(start=(10, 10), end=(10, 11)),
        (10, 10),
        (10, 11),
    ),
]


def run_current(grid, start, end):
    """Exécute l'implémentation courante, sans Tk."""
    try:
        import pathfinding
    except ImportError:
        import robot_pathfinding

        app = object.__new__(robot_pathfinding.ModernPathfindingUI)
        app.grid = grid
        path, _elapsed, explored = app.run_astar(start, end)
    else:
        path, _elapsed, explored, _timed_out = pathfinding.run_astar(
            grid, start, end
        )
    return path, explored


def run_original(grid, start, end):
    """Exécute l'original figé, extrait de git via `git show`."""
    source = subprocess.run(
        ["git", "show", f"{ORIGINAL_REV}:robot_pathfinding.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    namespace = {"__name__": "original_robot_pathfinding"}
    exec(compile(source, "<original>", "exec"), namespace)
    app = object.__new__(namespace["ModernPathfindingUI"])
    app.grid = grid
    path, _elapsed, explored = app.run_astar(start, end)
    return path, explored


def to_json(path, explored):
    return {
        "path": None if path is None else [list(cell) for cell in path],
        "longueur": len(path) if path else 0,
        "explores": explored,
    }


def build_reference(
    run=run_original,
    source=f"git {ORIGINAL_REV}:robot_pathfinding.py",
):
    """Construit la référence ; `--regen` la prend sur l'implémentation courante."""
    reference = {
        "source": source,
        "cases": {},
    }
    for name, grid, start, end in CASES:
        path, explored = run(grid, start, end)
        reference["cases"][name] = to_json(path, explored)
    REFERENCE.write_text(
        json.dumps(reference, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return reference


def main():
    if "--regen" in sys.argv:
        # Changement volontaire de l'ordre du tas (F-030) : la référence est
        # régénérée depuis l'implémentation courante.
        reference = build_reference(
            run_current, "pathfinding.run_astar (régénéré après F-030)"
        )
    elif not REFERENCE.exists():
        reference = build_reference()
    else:
        reference = json.loads(REFERENCE.read_text(encoding="utf-8"))

    failures = 0
    for name, grid, start, end in CASES:
        expected = reference["cases"][name]
        path, explored = run_current(grid, start, end)
        actual = to_json(path, explored)
        if actual != expected:
            failures += 1
            print(f"ECHEC {name}")
            print(f"  attendu : {expected}")
            print(f"  obtenu  : {actual}")
        else:
            print(f"ok    {name}")

    if failures:
        print(f"\n{failures} échec(s) de caractérisation.")
        return 1
    print(f"\n{len(CASES)}/{len(CASES)} cas identiques à {reference['source']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
