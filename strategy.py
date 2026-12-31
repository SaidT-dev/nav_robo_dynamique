"""Boucle de simulation complète du robot (sans Tk).

Extrait la boucle de robustesse du LOT 16 : à chaque pas, des obstacles
aléatoires apparaissent et disparaissent, le chemin est rafraîchi par
`refreshed_path` si besoin, puis le robot avance d'une case. Utilisée par les
tests de réparation et par `benchmark_strategie.py`.
"""

import time

from config import EMPTY, OBSTACLE
from pathfinding import run_astar
from simulation import (
        freed_cells_need_replan,
        limit_status,
        next_free_step,
        path_is_clear,
        random_obstacle_changes,
        refreshed_path,
)


def simulate_loop(
        grid,
        robot_pos,
        end,
        rng,
        *,
        max_steps=200,
        rate=2,
        obstacle_size=1,
        time_limit_ms=100,
        search=run_astar,
        repair=True,
):
    """Simule le robot pas à pas et retourne les mesures de la boucle.

  La grille est modifiée en place. `search` a la signature de `run_astar`
  (A*, Anytime, etc.). `obstacle_size` est transmis à
  `random_obstacle_changes`. Le temps cumulé ne compte que les appels à
  `refreshed_path` (réparation et recherche globale comprises).
    """
    path = []
    moves = 0
    no_path = False
    replans = 0
    methods = {"local": 0, "global": 0, "aucune": 0}
    compute_ms = 0.0
    stop_reason = "pas_max"

    for _ in range(max_steps):
        if robot_pos == end:
            stop_reason = "arrivee"
            break
        blocks, frees = random_obstacle_changes(
                grid, robot_pos, end, rng, rate, obstacle_size
        )
        for r, c in frees:
            grid[r][c] = EMPTY
        shortcut = freed_cells_need_replan(path, frees)
        for r, c in blocks:
            grid[r][c] = OBSTACLE
        blocked = any(cell in path for cell in blocks)
        if shortcut or blocked or not path or not path_is_clear(grid, path):
            stats = {}
            started = time.perf_counter()
            fresh, _elapsed, _explored, timed_out, replanned, used_limit = (
                    refreshed_path(
                            grid,
                            robot_pos,
                            end,
                            path,
                            time_limit_ms,
                            search=search,
                            repair=repair,
                            stats=stats,
                    )
            )
            compute_ms += (time.perf_counter() - started) * 1000.0
            methods[stats["method"]] += 1
            if replanned:
                replans += 1
            if not fresh:
                path = []
                no_path = True
                notice = limit_status(
                        time_limit_ms, used_limit, fresh, timed_out
                )
                stop_reason = (
                        "temps_insuffisant"
                        if notice == "Temps de calcul insuffisant"
                        else "aucun_chemin"
                )
                break
            path = list(fresh)
        step = next_free_step(grid, path)
        if step is None:
            stats = {}
            started = time.perf_counter()
            fresh, _elapsed, _explored, timed_out, replanned, used_limit = (
                    refreshed_path(
                            grid,
                            robot_pos,
                            end,
                            path,
                            time_limit_ms,
                            search=search,
                            repair=repair,
                            stats=stats,
                    )
            )
            compute_ms += (time.perf_counter() - started) * 1000.0
            methods[stats["method"]] += 1
            if replanned:
                replans += 1
            if not fresh:
                path = []
                no_path = True
                notice = limit_status(
                        time_limit_ms, used_limit, fresh, timed_out
                )
                stop_reason = (
                        "temps_insuffisant"
                        if notice == "Temps de calcul insuffisant"
                        else "aucun_chemin"
                )
                break
            path = list(fresh)
            step = next_free_step(grid, path)
            if step is None:
                no_path = True
                stop_reason = "aucun_chemin"
                break
        robot_pos = step
        if path:
            path.pop(0)
        moves += 1

    arrived = robot_pos == end
    if arrived:
        stop_reason = "arrivee"
    return {
            "robot_pos": robot_pos,
            "arrived": arrived,
            "steps": moves,
            "replans": replans,
            "methods": methods,
            "compute_ms": compute_ms,
            "no_path": no_path,
            "stop_reason": stop_reason,
    }
