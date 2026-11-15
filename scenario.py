"""Lecture et écriture des scénarios JSON (F-026), sans import Tk.

Format (version 1) :

    {
      "version": 1,
      "rows": 100,
      "cols": 100,
      "obstacles": [[r, c], ...],
      "start": [r, c],
      "end": [r, c],
      "seed": 20261114,
      "algorithm": "A*",
      "time_limit_ms": 100,
      "random_obstacles": false
    }

`load_scenario` et `save_scenario` valident tout le contenu et lèvent
`ScenarioError` avec un message lisible : l'interface affiche ce message au
lieu de planter. Aucun de ces contrôles ne dépend de tkinter.
"""

import json
from pathlib import Path

from algorithms import ALGORITHMS
from config import EMPTY, END, OBSTACLE, ROBOT

FORMAT_VERSION = 1
REQUIRED_FIELDS = (
        "rows",
        "cols",
        "obstacles",
        "start",
        "end",
        "seed",
        "algorithm",
        "time_limit_ms",
        "random_obstacles",
)
MAX_DIMENSION = 1000
MAX_TIME_LIMIT_MS = 600_000


class ScenarioError(ValueError):
    """Scénario illisible ou invalide, avec un message destiné à l'utilisateur."""


def _integer(value, name, minimum=None, maximum=None):
    """Entier strict : les booléens sont refusés malgré leur héritage de int."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ScenarioError(f"« {name} » doit être un entier")
    if minimum is not None and value < minimum:
        raise ScenarioError(f"« {name} » doit être supérieur ou égal à {minimum}")
    if maximum is not None and value > maximum:
        raise ScenarioError(f"« {name} » doit être inférieur ou égal à {maximum}")
    return value


def _cell(value, name, rows, cols):
    """Case [ligne, colonne] dans les bornes de la grille."""
    if (
            not isinstance(value, (list, tuple))
            or len(value) != 2
            or isinstance(value[0], bool)
            or isinstance(value[1], bool)
            or not isinstance(value[0], int)
            or not isinstance(value[1], int)
    ):
        raise ScenarioError(f"« {name} » doit être une case [ligne, colonne]")
    r, c = value
    if not (0 <= r < rows and 0 <= c < cols):
        raise ScenarioError(
                f"« {name} » hors grille : [{r}, {c}] pour {rows}x{cols}"
        )
    return (r, c)


def validate_scenario(data):
    """Retourne un scénario normalisé, ou lève `ScenarioError`."""
    if not isinstance(data, dict):
        raise ScenarioError("Le scénario doit être un objet JSON")

    missing = [name for name in REQUIRED_FIELDS if name not in data]
    if missing:
        raise ScenarioError(
                "Champ(s) manquant(s) : " + ", ".join(missing)
        )

    version = data.get("version", FORMAT_VERSION)
    _integer(version, "version")
    if version != FORMAT_VERSION:
        raise ScenarioError(f"Version de scénario non prise en charge : {version}")

    rows = _integer(data["rows"], "rows", 2, MAX_DIMENSION)
    cols = _integer(data["cols"], "cols", 2, MAX_DIMENSION)
    start = _cell(data["start"], "start", rows, cols)
    end = _cell(data["end"], "end", rows, cols)
    if start == end:
        raise ScenarioError("« start » et « end » doivent être deux cases distinctes")

    if not isinstance(data["obstacles"], list):
        raise ScenarioError("« obstacles » doit être une liste de cases")

    obstacles = set()
    for index, obstacle in enumerate(data["obstacles"]):
        cell = _cell(obstacle, f"obstacles[{index}]", rows, cols)
        if cell in (start, end):
            raise ScenarioError(
                    f"« obstacles[{index}] » ne peut pas couvrir le départ ou l'arrivée"
            )
        obstacles.add(cell)

    seed = _integer(data["seed"], "seed")

    algorithm = data["algorithm"]
    if algorithm not in ALGORITHMS:
        raise ScenarioError(
                "« algorithm » doit être l'un de : " + ", ".join(ALGORITHMS)
        )

    time_limit_ms = _integer(
            data["time_limit_ms"], "time_limit_ms", 0, MAX_TIME_LIMIT_MS
    )

    random_obstacles = data["random_obstacles"]
    if not isinstance(random_obstacles, bool):
        raise ScenarioError("« random_obstacles » doit être un booléen")

    return {
            "version": FORMAT_VERSION,
            "rows": rows,
            "cols": cols,
            "obstacles": [[r, c] for r, c in sorted(obstacles)],
            "start": list(start),
            "end": list(end),
            "seed": seed,
            "algorithm": algorithm,
            "time_limit_ms": time_limit_ms,
            "random_obstacles": random_obstacles,
    }


def load_scenario(path):
    """Lit et valide un fichier de scénario ; lève `ScenarioError` si invalide."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ScenarioError(
                f"Fichier de scénario illisible : {path} ({exc.strerror})"
        ) from None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ScenarioError(
                f"Fichier JSON invalide : {path} "
                f"(ligne {exc.lineno}, colonne {exc.colno})"
        ) from None
    return validate_scenario(data)


def save_scenario(path, scenario):
    """Valide puis écrit un scénario JSON UTF-8 ; retourne le scénario normalisé."""
    data = validate_scenario(scenario)
    path = Path(path)
    try:
        path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
        )
    except OSError as exc:
        raise ScenarioError(
                f"Écriture du scénario impossible : {path} ({exc.strerror})"
        ) from None
    return data


def grid_from_scenario(scenario):
    """Grille de travail : obstacles, robot sur le départ, arrivée marquée."""
    data = validate_scenario(scenario)
    grid = [[EMPTY for _ in range(data["cols"])] for _ in range(data["rows"])]
    for r, c in data["obstacles"]:
        grid[r][c] = OBSTACLE
    start_r, start_c = data["start"]
    end_r, end_c = data["end"]
    grid[start_r][start_c] = ROBOT
    grid[end_r][end_c] = END
    return grid


def obstacles_from_grid(grid):
    """Cases obstacle d'une grille, triées, pour l'écriture d'un scénario."""
    return [
            [r, c]
            for r, row in enumerate(grid)
            for c, value in enumerate(row)
            if value == OBSTACLE
    ]
