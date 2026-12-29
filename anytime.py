"""Recherche initiale anytime : passes d'A* pondéré (aucun import Tk).

Les passes successives utilisent f = g + w*h, avec h de Manhattan et les poids
décroissants de `config.ANYTIME_WEIGHTS`, jusqu'à l'A* exact (w = 1). Une même
échéance est partagée par toutes les passes, calculée depuis `clock` au début ;
l'horloge est lue tous les `TIMEOUT_CHECK_EVERY` nœuds.

`run_anytime` a la signature de retour de `pathfinding.run_astar` :

    (chemin, durée_ms, nœuds_explorés, temps_dépassé)

`run_anytime_detailed` ajoute un `AnytimeDetails(weight, passes)` où `weight`
est la borne de sous-optimalité du chemin retourné (1.0 s'il est prouvé
optimal) et `passes` la liste des `Pass(weight, length, nodes, duration_ms)`
(`length` vaut None pour une passe interrompue ou sans chemin).
"""

import heapq
import time
from collections import namedtuple

from config import ANYTIME_WEIGHTS, OBSTACLE, TIME_LIMIT_MS
from model import in_bounds, neighbors
from pathfinding import TIMEOUT_CHECK_EVERY, heuristic

Pass = namedtuple("Pass", "weight length nodes duration_ms")
AnytimeDetails = namedtuple("AnytimeDetails", "weight passes")


def _reconstruct(came_from, node):
    """Chemin du départ au nœud, extrémité exclue."""
    path = []
    while node in came_from:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def run_anytime_detailed(
        grid,
        start_node,
        end_node,
        time_limit_ms=TIME_LIMIT_MS,
        clock=time.perf_counter,
        explored_out=None,
):
    """Anytime détaillé : résultat de run_astar + AnytimeDetails en 5e élément."""
    rows, cols = len(grid), len(grid[0])
    start_time = clock()
    explored_count = 0
    passes = []
    last_elapsed = 0.0

    best_path = None
    best_weight = None
    best_is_optimal = False

    manhattan = heuristic(start_node, end_node)

    for weight in ANYTIME_WEIGHTS:
        # Échéance déjà atteinte après une passe complète : on garde le
        # meilleur chemin complet et on ne lance pas de nouvelle passe.
        if best_path is not None and last_elapsed >= time_limit_ms:
            break

        pass_start = last_elapsed
        open_set = [(weight * manhattan, 0, start_node)]
        came_from = {}
        g_score = {start_node: 0}
        closed = set()
        pass_nodes = 0
        best_node = start_node
        best_h = manhattan
        complete_path = None
        pass_timed_out = False

        while open_set:
            _f, neg_g, current = heapq.heappop(open_set)
            g = -neg_g
            if current in closed:
                continue
            if g > g_score.get(current, float("inf")):
                continue
            closed.add(current)
            pass_nodes += 1
            explored_count += 1
            if explored_out is not None:
                explored_out.append(current)

            distance = heuristic(current, end_node)
            if distance < best_h:
                best_h = distance
                best_node = current

            if current == end_node:
                complete_path = _reconstruct(came_from, current)
                break

            if pass_nodes % TIMEOUT_CHECK_EVERY == 0:
                last_elapsed = (clock() - start_time) * 1000
                if last_elapsed >= time_limit_ms:
                    pass_timed_out = True
                    break

            for neighbor in neighbors(*current):
                nr, nc = neighbor
                if not in_bounds(nr, nc, rows, cols):
                    continue
                if grid[nr][nc] == OBSTACLE:
                    continue
                if neighbor in closed:
                    continue
                tentative_g = g + 1
                if tentative_g < g_score.get(neighbor, float("inf")):
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    heapq.heappush(
                        open_set,
                        (
                            tentative_g + weight * heuristic(neighbor, end_node),
                            -tentative_g,
                            neighbor,
                        ),
                    )

        if complete_path is not None:
            last_elapsed = (clock() - start_time) * 1000
            duration = max(0.0, last_elapsed - pass_start)
            passes.append(Pass(weight, len(complete_path), pass_nodes, duration))
            if best_path is None or len(complete_path) < len(best_path):
                best_path = complete_path
                best_weight = weight
            if len(complete_path) == manhattan or weight == 1.0:
                best_is_optimal = True
                break
        elif pass_timed_out:
            duration = max(0.0, last_elapsed - pass_start)
            passes.append(Pass(weight, None, pass_nodes, duration))
            if best_path is None:
                partial = _reconstruct(came_from, best_node)
                return (
                    partial,
                    last_elapsed,
                    explored_count,
                    True,
                    AnytimeDetails(None, passes),
                )
            return (
                best_path,
                last_elapsed,
                explored_count,
                False,
                AnytimeDetails(best_weight, passes),
            )
        else:
            last_elapsed = (clock() - start_time) * 1000
            duration = max(0.0, last_elapsed - pass_start)
            passes.append(Pass(weight, None, pass_nodes, duration))
            return (
                None,
                last_elapsed,
                explored_count,
                False,
                AnytimeDetails(None, passes),
            )

    if best_path is None:
        return (
            None,
            last_elapsed,
            explored_count,
            False,
            AnytimeDetails(None, passes),
        )
    result_weight = 1.0 if best_is_optimal else best_weight
    return (
        best_path,
        last_elapsed,
        explored_count,
        False,
        AnytimeDetails(result_weight, passes),
    )


def run_anytime(
        grid,
        start_node,
        end_node,
        time_limit_ms=TIME_LIMIT_MS,
        clock=time.perf_counter,
        explored_out=None,
):
    """Recherche anytime bornée : même retour que run_astar."""
    path, elapsed, explored, timed_out, _details = run_anytime_detailed(
        grid,
        start_node,
        end_node,
        time_limit_ms,
        clock=clock,
        explored_out=explored_out,
    )
    return path, elapsed, explored, timed_out
