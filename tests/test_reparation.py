"""Tests LOT 16 : réparation locale d'un chemin bloqué, repli A* global.

Aucune fenêtre Tk : `repair_path` et `refreshed_path` sont des fonctions pures
de `simulation.py`.
"""

import random
import sys
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import (
    EMPTY,
    MAX_OBSTACLE_SIZE,
    OBSTACLE,
    RANDOM_OBSTACLE_DENSITY,
    REPAIR_MARGIN,
    REPAIR_MAX_EXPANSIONS,
)
from pathfinding import run_astar
from simulation import (
    block_cells,
    freed_cells_need_replan,
    is_free,
    next_free_step,
    path_is_clear,
    random_obstacle_changes,
    random_obstacle_field,
    repair_path,
    repair_status_message,
    refreshed_path,
)

SEED = 20261114
GRID_COUNT = 300
SIZES = [(5, 5), (8, 12), (15, 15), (20, 25), (30, 25), (50, 50), (100, 100)]
DENSITIES = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def make_grid(rows, cols, obstacles=()):
    grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
    for r, c in obstacles:
        grid[r][c] = OBSTACLE
    return grid


def straight_path(robot, end):
    """Chemin 4 directions en ligne droite (robot exclu, arrivée incluse)."""
    r, c = robot
    er, ec = end
    path = []
    while (r, c) != (er, ec):
        if r != er:
            r += 1 if er > r else -1
        else:
            c += 1 if ec > c else -1
        path.append((r, c))
    return path


def assert_valid_path(grid, robot, end, path):
    assert path, "chemin vide"
    assert path[-1] == end, "le chemin doit finir sur l'arrivée"
    first = path[0]
    assert abs(first[0] - robot[0]) + abs(first[1] - robot[1]) == 1, (
        "le chemin doit partir d'une case voisine du robot"
    )
    for cell in path:
        assert is_free(grid, cell), f"case bloquée dans le chemin : {cell}"
    for a, b in zip(path, path[1:]):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1, (
            f"pas non contigu : {a} -> {b}"
        )


def random_grid(rng, rows, cols, density):
    grid = [
        [OBSTACLE if rng.random() < density else EMPTY for _ in range(cols)]
        for _ in range(rows)
    ]
    grid[0][0] = EMPTY
    grid[rows - 1][cols - 1] = EMPTY
    return grid


def bfs_path(grid, start, end):
    """Plus court chemin BFS 4 directions, robot exclu, arrivée incluse."""
    rows, cols = len(grid), len(grid[0])
    if start == end:
        return []
    queue = deque([start])
    parent = {start: None}
    while queue:
        current = queue.popleft()
        r, c = current
        for dr, dc in STEPS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            cell = (nr, nc)
            if cell in parent or grid[nr][nc] == OBSTACLE:
                continue
            parent[cell] = current
            if cell == end:
                path = []
                node = end
                while node != start:
                    path.append(node)
                    node = parent[node]
                path.reverse()
                return path
            queue.append(cell)
    return None


def test_detour_simple():
    robot, end = (5, 0), (5, 40)
    grid = make_grid(11, 41)
    old = straight_path(robot, end)
    assert len(old) == 40
    grid[5][20] = OBSTACLE

    repaired, expansions = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    )
    assert repaired is not None
    assert expansions <= REPAIR_MAX_EXPANSIONS
    assert_valid_path(grid, robot, end, repaired)
    assert len(repaired) <= 1.10 * len(old)
    # Le préfixe avant l'obstacle et le suffixe après l'obstacle sont gardés.
    blocked_index = old.index((5, 20))
    assert repaired[:blocked_index - 1] == old[:blocked_index - 1]
    assert repaired[-len(old[blocked_index + 1:]):] == old[blocked_index + 1:]


def test_plusieurs_cases_bloquees_taille_3_a_5():
    robot, end = (20, 1), (20, 78)
    old = straight_path(robot, end)
    for size in (3, 5):
        grid = make_grid(40, 80)
        blocked = block_cells((20, 40), size, 40, 80)
        for r, c in blocked:
            grid[r][c] = OBSTACLE
        repaired, expansions = repair_path(
            grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
        )
        assert expansions <= REPAIR_MAX_EXPANSIONS
        if repaired is not None:
            assert_valid_path(grid, robot, end, repaired)
            assert len(repaired) <= (1 + REPAIR_MARGIN) * len(old)

        fresh, _elapsed, _explored, _timeout, replanned, _limit = refreshed_path(
            grid, robot, end, old, 1000, repair=True
        )
        assert replanned is True
        assert_valid_path(grid, robot, end, fresh)


def test_obstacle_sur_case_suivante_robot():
    robot, end = (5, 0), (5, 50)
    grid = make_grid(11, 51)
    old = straight_path(robot, end)
    grid[5][1] = OBSTACLE

    repaired, expansions = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    )
    assert repaired is not None
    assert expansions <= REPAIR_MAX_EXPANSIONS
    assert_valid_path(grid, robot, end, repaired)
    assert repaired[0] != (5, 1), "le point d'ancrage est la position du robot"
    assert len(repaired) <= 1.10 * len(old)


def test_detour_trop_long_repli_global():
    robot, end = (15, 5), (15, 35)
    grid = make_grid(30, 40)
    old = straight_path(robot, end)
    # Mur vertical avec une seule ouverture très lointaine (ligne 0).
    for r in range(1, 30):
        grid[r][15] = OBSTACLE

    repaired, expansions = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    )
    assert repaired is None
    assert expansions <= REPAIR_MAX_EXPANSIONS

    optimal = run_astar(grid, robot, end, 1000)[0]
    stats = {}
    fresh, _elapsed, _explored, _timeout, replanned, _limit = refreshed_path(
        grid, robot, end, old, 1000, repair=True, stats=stats
    )
    assert replanned is True
    assert stats["method"] == "global"
    assert stats["expansions"] <= REPAIR_MAX_EXPANSIONS
    assert len(fresh) == len(optimal)
    assert len(fresh) > len(old)
    assert_valid_path(grid, robot, end, fresh)


def test_chemin_partiel_vide_ou_sans_recollement():
    robot, end = (5, 0), (5, 30)
    grid = make_grid(11, 31)
    old = straight_path(robot, end)
    grid[5][15] = OBSTACLE

    partial = old[:10]
    assert partial[-1] != end
    assert repair_path(
        grid, robot, end, partial, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    ) == (None, 0)
    assert repair_path(
        grid, robot, end, [], REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    ) == (None, 0)

    # Arrivée bloquée : aucune case de recollement libre.
    grid_end = make_grid(11, 31)
    grid_end[5][15] = OBSTACLE
    grid_end[5][30] = OBSTACLE
    assert repair_path(
        grid_end, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    ) == (None, 0)


def test_budget_expansions_borne_meme_grille_ouverte():
    robot, end = (0, 0), (0, 39)
    grid = make_grid(40, 40)
    old = straight_path(robot, end)
    # Blocage sur la case suivante et arrivée enfermée : aucune recollement.
    grid[0][1] = OBSTACLE
    grid[0][38] = OBSTACLE
    grid[1][39] = OBSTACLE

    repaired, expansions = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    )
    assert repaired is None
    assert expansions <= REPAIR_MAX_EXPANSIONS
    assert expansions == REPAIR_MAX_EXPANSIONS

    repaired, expansions = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, 7
    )
    assert repaired is None
    assert expansions <= 7


def test_marges_zero_et_dix_pourcent():
    robot, end = (0, 0), (0, 20)
    grid = make_grid(5, 21)
    old = straight_path(robot, end)
    grid[0][10] = OBSTACLE
    # Détour autour d'une case : 20 -> 22 = 1,10 x 20.
    assert repair_path(
        grid, robot, end, old, 0.0, REPAIR_MAX_EXPANSIONS
    )[0] is None
    repaired, _ = repair_path(
        grid, robot, end, old, 0.10, REPAIR_MAX_EXPANSIONS
    )
    assert repaired is not None
    assert len(repaired) == 22
    assert_valid_path(grid, robot, end, repaired)

    # Chemin ancien avec boucle : le détour a la même longueur (marge 0).
    grid_equal = make_grid(10, 10)
    old_equal = [
        (0, 1), (0, 2), (0, 3), (0, 4), (0, 5),
        (1, 5), (1, 6), (0, 6),
    ]
    end_equal = (0, 6)
    grid_equal[0][5] = OBSTACLE
    repaired, _ = repair_path(
        grid_equal, (0, 0), end_equal, old_equal, 0.0, REPAIR_MAX_EXPANSIONS
    )
    assert repaired is not None
    assert len(repaired) == len(old_equal)
    assert_valid_path(grid_equal, (0, 0), end_equal, repaired)


def test_garantie_300_grilles_aleatoires():
    rng = random.Random(SEED)
    start = (0, 0)
    failures = []
    accepted = 0
    tested = 0
    for index in range(GRID_COUNT):
        rows, cols = SIZES[index % len(SIZES)]
        density = DENSITIES[index % len(DENSITIES)]
        grid = random_grid(rng, rows, cols, density)
        end = (rows - 1, cols - 1)
        old = bfs_path(grid, start, end)
        if not old or len(old) < 2:
            continue
        cell = rng.choice(old[:-1])
        size = rng.randint(1, MAX_OBSTACLE_SIZE)
        square = block_cells(cell, size, rows, cols)
        if start in square or end in square:
            continue
        tested += 1
        blocked_grid = [row[:] for row in grid]
        for r, c in square:
            blocked_grid[r][c] = OBSTACLE
        new_optimal = bfs_path(blocked_grid, start, end)
        repaired, expansions = repair_path(
            blocked_grid,
            start,
            end,
            old,
            REPAIR_MARGIN,
            REPAIR_MAX_EXPANSIONS,
        )
        assert expansions <= REPAIR_MAX_EXPANSIONS
        if repaired is None:
            continue
        accepted += 1
        if not path_is_clear(blocked_grid, repaired):
            failures.append(f"grille {index}: chemin réparé bloqué")
            continue
        try:
            assert_valid_path(blocked_grid, start, end, repaired)
        except AssertionError as exc:
            failures.append(f"grille {index}: {exc}")
            continue
        if len(repaired) > 1.10 * len(old):
            failures.append(
                f"grille {index}: {len(repaired)} > 1.10 x {len(old)}"
            )
        if new_optimal is None:
            failures.append(
                f"grille {index}: réparation acceptée sans chemin global"
            )
        elif len(repaired) > 1.10 * len(new_optimal):
            failures.append(
                f"grille {index}: {len(repaired)} > 1.10 x {len(new_optimal)}"
            )
    assert not failures, "\n".join(failures[:10])
    assert tested > 0
    assert accepted >= tested // 3, (
        f"trop peu de réparations locales acceptées : "
        f"{accepted}/{tested} (seuil {tested // 3})"
    )
    print(f"     réparations locales acceptées : {accepted}/{tested}")


def reference_repair_path(
        grid,
        robot_pos,
        end,
        path,
        margin=REPAIR_MARGIN,
        max_expansions=REPAIR_MAX_EXPANSIONS,
):
    """Ancien repair_path complet : BFS sans arrêt anticipé ni interdiction."""
    if not path:
        return None, 0, None, True
    cells = [tuple(cell) for cell in path]
    if cells[-1] != tuple(end) or not is_free(grid, end):
        return None, 0, None, True
    blocked = [
        index for index, cell in enumerate(cells)
        if not is_free(grid, cell)
    ]
    if not blocked:
        return list(path), 0, None, True
    first_blocked = blocked[0]
    last_blocked = blocked[-1]
    anchor = (
        cells[first_blocked - 1]
        if first_blocked > 0
        else tuple(robot_pos)
    )
    if not is_free(grid, anchor):
        return None, 0, None, True
    targets = {}
    for index in range(last_blocked + 1, len(cells)):
        cell = cells[index]
        if is_free(grid, cell):
            targets[cell] = index
    if not targets:
        return None, 0, None, True
    rows, cols = len(grid), len(grid[0])
    parent = {anchor: None}
    distance = {anchor: 0}
    queue = deque([anchor])
    expansions = 0
    best_cell = None
    best_index = None
    best_total = None
    while queue and expansions < max_expansions:
        current = queue.popleft()
        expansions += 1
        steps = distance[current]
        index = targets.get(current)
        if index is not None:
            total = first_blocked + steps + (len(cells) - 1 - index)
            if best_total is None or total < best_total:
                best_total = total
                best_cell = current
                best_index = index
        if expansions >= max_expansions:
            break
        r, c = current
        for dr, dc in STEPS:
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols):
                continue
            neighbor = (nr, nc)
            if neighbor in parent or not is_free(grid, neighbor):
                continue
            parent[neighbor] = current
            distance[neighbor] = steps + 1
            queue.append(neighbor)
    complete = expansions < max_expansions and not queue
    if best_cell is None:
        return None, expansions, None, complete
    if best_total > (1 + margin) * len(cells) + 1e-9:
        return None, expansions, None, complete
    detour = []
    node = best_cell
    while node != anchor:
        detour.append(node)
        node = parent[node]
    detour.reverse()
    prefix = cells[:first_blocked] if first_blocked > 0 else []
    repaired = prefix + detour + cells[best_index + 1:]
    return repaired, expansions, detour, complete


def test_equivalence_300_grilles_reference():
    rng = random.Random(SEED)
    start = (0, 0)
    for index in range(GRID_COUNT):
        rows, cols = SIZES[index % len(SIZES)]
        density = DENSITIES[index % len(DENSITIES)]
        grid = random_grid(rng, rows, cols, density)
        end = (rows - 1, cols - 1)
        old = bfs_path(grid, start, end)
        if not old or len(old) < 2:
            continue
        cell = rng.choice(old[:-1])
        size = rng.randint(1, MAX_OBSTACLE_SIZE)
        square = block_cells(cell, size, rows, cols)
        if start in square or end in square:
            continue
        blocked_grid = [row[:] for row in grid]
        for r, c in square:
            blocked_grid[r][c] = OBSTACLE
        ref_path, ref_exp, ref_detour, ref_complete = reference_repair_path(
            blocked_grid, start, end, old
        )
        new_path, new_exp = repair_path(
            blocked_grid,
            start,
            end,
            old,
            REPAIR_MARGIN,
            REPAIR_MAX_EXPANSIONS,
        )
        assert new_exp <= ref_exp, (
            f"grille {index}: nouvelles expansions {new_exp} > "
            f"référence {ref_exp}"
        )
        blocked_index = next(
            i for i, c in enumerate(old)
            if not is_free(blocked_grid, c)
        )
        anchor = old[blocked_index - 1] if blocked_index > 0 else start
        forbidden = set(old[:blocked_index])
        forbidden.add(start)
        forbidden.discard(anchor)
        passes_forbidden = ref_detour is not None and any(
            c in forbidden for c in ref_detour
        )
        # Une référence tronquée à max_expansions peut rester sous-optimale :
        # interdire le préfixe concentre alors le BFS et l'améliore.
        if ref_complete and (ref_path is None or not passes_forbidden):
            ref_length = len(ref_path) if ref_path is not None else None
            new_length = len(new_path) if new_path is not None else None
            assert new_length == ref_length, (
                f"grille {index}: longueur nouvelle {new_length} != "
                f"référence {ref_length}"
            )


def test_petit_detour_expansions_faibles():
    robot, end = (0, 0), (0, 99)
    grid = make_grid(100, 100)
    old = straight_path(robot, end)
    grid[0][98] = OBSTACLE
    repaired, expansions = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    )
    assert repaired is not None
    assert_valid_path(grid, robot, end, repaired)
    assert len(repaired) <= (1 + REPAIR_MARGIN) * len(old)
    assert expansions <= 80, f"expansions locales : {expansions}"


def test_aucune_case_repete_sur_300_grilles():
    rng = random.Random(SEED)
    start = (0, 0)
    failures = []
    for index in range(GRID_COUNT):
        rows, cols = SIZES[index % len(SIZES)]
        density = DENSITIES[index % len(DENSITIES)]
        grid = random_grid(rng, rows, cols, density)
        end = (rows - 1, cols - 1)
        old = bfs_path(grid, start, end)
        if not old or len(old) < 2:
            continue
        cell = rng.choice(old[:-1])
        size = rng.randint(1, MAX_OBSTACLE_SIZE)
        square = block_cells(cell, size, rows, cols)
        if start in square or end in square:
            continue
        blocked_grid = [row[:] for row in grid]
        for r, c in square:
            blocked_grid[r][c] = OBSTACLE
        repaired, _expansions = repair_path(
            blocked_grid,
            start,
            end,
            old,
            REPAIR_MARGIN,
            REPAIR_MAX_EXPANSIONS,
        )
        if repaired is None:
            continue
        if len(set(repaired)) != len(repaired):
            failures.append(
                f"grille {index}: case répétée dans le chemin réparé"
            )
        if start in repaired:
            failures.append(
                f"grille {index}: position du robot dans le chemin réparé"
            )
    assert not failures, "\n".join(failures[:10])


def test_retour_arriere_prefixe_repli_global():
    robot, end = (2, 0), (2, 10)
    grid = make_grid(4, 12)
    old = straight_path(robot, end)
    for cell in (
        (2, 5),
        (1, 2), (1, 3), (1, 4),
        (3, 2), (3, 3), (3, 4),
    ):
        grid[cell[0]][cell[1]] = OBSTACLE
    repaired, _expansions = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    )
    assert repaired is None
    stats = {}
    fresh, _elapsed, _explored, _timeout, replanned, _limit = refreshed_path(
        grid, robot, end, old, 1000, repair=True, stats=stats
    )
    assert replanned is True
    assert stats["method"] == "global"
    assert_valid_path(grid, robot, end, fresh)


def test_determinisme_reparation():
    robot, end = (5, 0), (5, 40)
    grid = make_grid(11, 41)
    old = straight_path(robot, end)
    grid[5][20] = OBSTACLE
    first = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    )
    second = repair_path(
        grid, robot, end, old, REPAIR_MARGIN, REPAIR_MAX_EXPANSIONS
    )
    assert first == second
    assert first[0] is not None


def test_refreshed_path_repair_false_comportement_actuel():
    robot, end = (0, 0), (0, 30)
    grid = make_grid(5, 31)
    old = straight_path(robot, end)
    grid[0][15] = OBSTACLE
    calls = []

    def fake_search(grid_arg, start_arg, end_arg, time_limit_ms):
        calls.append((start_arg, end_arg, time_limit_ms))
        return [(9, 9)], 2.5, 7, False

    stats = {}
    result = refreshed_path(
        grid,
        robot,
        end,
        old,
        100,
        fake_search,
        repair=False,
        stats=stats,
    )
    assert result == ([(9, 9)], 2.5, 7, False, True, 100)
    assert calls == [((0, 0), (0, 30), 100)]
    assert stats["method"] == "global"
    assert stats["expansions"] == 0

    # Chemin praticable : renvoyé tel quel, sans recherche ni réparation.
    grid_clear = make_grid(5, 31)
    result = refreshed_path(
        grid_clear, robot, end, old, 100, fake_search, repair=False
    )
    assert result == (list(old), 0.0, 0, False, False, 100)
    assert len(calls) == 1

    # repair=True répare localement sans appeler la recherche globale.
    stats = {}
    repaired, _elapsed, explored, timed_out, replanned, _limit = refreshed_path(
        grid, robot, end, old, 100, fake_search, repair=True, stats=stats
    )
    assert replanned is True and timed_out is False
    assert stats["method"] == "local"
    assert stats["expansions"] == explored
    assert stats["length"] == len(repaired)
    assert_valid_path(grid, robot, end, repaired)
    assert len(calls) == 1


def test_repair_status_message_par_methode():
    assert repair_status_message(
        {"method": "local", "expansions": 17}
    ) == "Chemin réparé localement (17 nœuds)"
    assert repair_status_message(
        {"method": "global", "expansions": 0}
    ) == "Recalcul global (0 nœuds)"
    assert repair_status_message(
        {"method": "global", "expansions": 400, "explored": 572}
    ) == "Recalcul global (572 nœuds)"
    assert repair_status_message({"method": "aucune"}) == ""


def test_repair_status_message_dict_vide_ou_incomplet():
    assert repair_status_message({}) == ""
    assert repair_status_message({"method": "local"}) == (
        "Chemin réparé localement (0 nœuds)"
    )
    assert repair_status_message({"method": "global"}) == (
        "Recalcul global (0 nœuds)"
    )
    assert repair_status_message({"expansions": 12}) == ""
    assert repair_status_message(None) == ""


def test_robustesse_200_ticks_reparation():
    rows = cols = 100
    grid = [[EMPTY for _ in range(cols)] for _ in range(rows)]
    robot_pos = (2, 2)
    end = (52, 52)
    rng = random.Random(20261114)
    path = []
    moves = 0
    no_path = False
    replans = 0
    methods = {"local": 0, "global": 0, "aucune": 0}
    for r, c in random_obstacle_field(
        grid, robot_pos, end, rng, RANDOM_OBSTACLE_DENSITY
    ):
        grid[r][c] = OBSTACLE

    for _ in range(200):
        if robot_pos == end:
            break
        blocks, frees = random_obstacle_changes(
            grid, robot_pos, end, rng, 2
        )
        for r, c in frees:
            grid[r][c] = EMPTY
        shortcut = freed_cells_need_replan(path, frees)
        for r, c in blocks:
            grid[r][c] = OBSTACLE
        blocked = any(cell in path for cell in blocks)
        if shortcut or blocked or not path or not path_is_clear(grid, path):
            stats = {}
            fresh, _elapsed, _explored, _timeout, replanned, _limit = (
                refreshed_path(
                    grid, robot_pos, end, path, 100, repair=True, stats=stats
                )
            )
            methods[stats["method"]] += 1
            if replanned:
                replans += 1
            if not fresh:
                path = []
                no_path = True
                break
            path = list(fresh)
        step = next_free_step(grid, path)
        if step is None:
            stats = {}
            fresh, _elapsed, _explored, _timeout, replanned, _limit = (
                refreshed_path(
                    grid, robot_pos, end, path, 100, repair=True, stats=stats
                )
            )
            methods[stats["method"]] += 1
            if replanned:
                replans += 1
            if not fresh:
                path = []
                no_path = True
                break
            path = list(fresh)
            step = next_free_step(grid, path)
            if step is None:
                no_path = True
                break
        assert grid[step[0]][step[1]] != OBSTACLE, (
            "le robot ne traverse pas d'obstacle"
        )
        robot_pos = step
        if path:
            path.pop(0)
        moves += 1

    assert robot_pos == end or no_path
    assert robot_pos != end or not no_path
    assert moves > 0
    print(
        f"     LOT 16 : {moves} pas, {replans} replanifications, "
        f"locales={methods['local']}, globales={methods['global']}, "
        f"aucune={methods['aucune']}, "
        f"arrivée={'oui' if robot_pos == end else 'non'}, "
        f"aucun_chemin={no_path}"
    )


if __name__ == "__main__":
    failures = 0
    for name, func in sorted(globals().items()):
        if name.startswith("test_") and callable(func):
            try:
                func()
                print(f"OK   {name}")
            except Exception as exc:  # noqa: BLE001 - rapport lisible
                failures += 1
                print(f"FAIL {name} : {type(exc).__name__}: {exc}")
    sys.exit(1 if failures else 0)
