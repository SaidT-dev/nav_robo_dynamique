"""Benchmark de la réparation locale et du repli A* global (LOT 16).

Exécution :

    python3 benchmark_replan.py

Sans Tk. Pour 100x100 et 200x200, densités 10, 20, 30 %, 20 grilles par cas
et tailles d'obstacle 1 à 5 : calcule le chemin optimal BFS, pose un obstacle
sur ce chemin, puis compare `repair=True` et `repair=False`. Écrit
`audit/RESULTATS_REPARATION.md` sans toucher aux autres fichiers de résultats.
"""

import argparse
import datetime
import os
import platform
import random
import statistics
import sys
import time
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from config import EMPTY, OBSTACLE, REPAIR_MAX_EXPANSIONS
from simulation import block_cells, path_is_clear, refreshed_path

DEFAULT_SIZES = "100x100,200x200"
DEFAULT_DENSITIES = "0.1,0.2,0.3"
DEFAULT_GRIDS = 20
DEFAULT_SEED = 20261115
DEFAULT_SIZES_OBSTACLE = "1,2,3,4,5"
DEFAULT_TIME_LIMIT_MS = 10000
DEFAULT_MAX_ATTEMPTS = 500
STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def parse_sizes(text):
    """Convertit « 100x100,200x200 » en liste de tuples (lignes, colonnes)."""
    sizes = []
    for item in text.replace(" ", "").split(","):
        if not item:
            continue
        rows, cols = item.lower().split("x")
        sizes.append((int(rows), int(cols)))
    return sizes


def parse_densities(text):
    """Convertit « 0.1,20% » en fractions (0,1 et 0,2)."""
    densities = []
    for item in text.replace(" ", "").replace("%", "").split(","):
        if not item:
            continue
        value = float(item)
        if value > 1:
            value /= 100
        densities.append(value)
    return densities


def parse_obstacle_sizes(text):
    """Convertit « 1,2,3,4,5 » en liste de tailles entières positives."""
    sizes = []
    for item in text.replace(" ", "").split(","):
        if not item:
            continue
        value = int(item)
        if value < 1:
            raise ValueError("une taille d'obstacle doit être positive")
        sizes.append(value)
    if not sizes:
        raise ValueError("--obstacle-sizes doit contenir au moins une taille")
    return sizes


def make_grid(rng, rows, cols, density):
    """Grille aléatoire, bords du départ et de l'arrivée dégagés."""
    grid = [
        [OBSTACLE if rng.random() < density else EMPTY for _ in range(cols)]
        for _ in range(rows)
    ]
    for r in range(3):
        for c in range(3):
            grid[r][c] = EMPTY
            grid[rows - 1 - r][cols - 1 - c] = EMPTY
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


def choose_obstacle(rng, path, size, rows, cols, start, end):
    """Carré d'obstacle sur une case du chemin, sans couvrir start/end."""
    eligible = []
    for cell in path[:-1]:
        square = block_cells(cell, size, rows, cols)
        if start in square or end in square:
            continue
        eligible.append((cell, square))
    if not eligible:
        return None
    return rng.choice(eligible)[1]


def measure(grid, start, end, old_path, repair, time_limit_ms):
    """Appelle refreshed_path et mesure le temps total et les métriques."""
    stats = {}
    started = time.perf_counter()
    path, _elapsed, explored, timed_out, replanned, _limit = refreshed_path(
        grid,
        start,
        end,
        old_path,
        time_limit_ms,
        repair=repair,
        stats=stats,
    )
    wall_ms = (time.perf_counter() - started) * 1000.0
    return {
        "path": path,
        "stats": stats,
        "explored": explored,
        "timed_out": timed_out,
        "replanned": replanned,
        "time_ms": wall_ms,
    }


def valid_ratio(result, grid, end, optimal):
    """Longueur / optimal si le chemin est complet et libre, sinon None."""
    path = result["path"]
    if not path or result["timed_out"]:
        return None
    if path[-1] != end or not path_is_clear(grid, path):
        return None
    return len(path) / optimal


def mean_or_none(values):
    """Moyenne ou None si la liste est vide (affichée « - »)."""
    return statistics.mean(values) if values else None


def max_or_none(values):
    """Maximum ou None si la liste est vide."""
    return max(values) if values else None


def fmt(value, digits=3):
    """Formate une mesure ; « - » sans cas valide."""
    if value is None:
        return "-"
    return f"{value:.{digits}f}"


def run_case(
        rows, cols, density, obstacle_size, rng, grids, time_limit_ms,
        max_attempts
):
    """Exécute un cas et retourne (mesures, grilles exclues, tirages)."""
    start = (0, 0)
    end = (rows - 1, cols - 1)
    usable = 0
    attempts = 0
    excluded = 0
    true_results = []
    false_results = []
    ratios_true = []

    while usable < grids and attempts < max_attempts:
        attempts += 1
        base = make_grid(rng, rows, cols, density)
        old_path = bfs_path(base, start, end)
        if not old_path or len(old_path) < 2:
            excluded += 1
            continue
        square = choose_obstacle(
            rng, old_path, obstacle_size, rows, cols, start, end
        )
        if not square:
            excluded += 1
            continue
        blocked = [row[:] for row in base]
        for r, c in square:
            blocked[r][c] = OBSTACLE
        new_optimal = bfs_path(blocked, start, end)
        if not new_optimal:
            excluded += 1
            continue

        usable += 1
        optimal = len(new_optimal)
        result_true = measure(
            blocked, start, end, old_path, True, time_limit_ms
        )
        result_false = measure(
            blocked, start, end, old_path, False, time_limit_ms
        )
        true_results.append(result_true)
        false_results.append(result_false)
        ratio = valid_ratio(result_true, blocked, end, optimal)
        if ratio is not None:
            ratios_true.append(ratio)

    local = [r for r in true_results if r["stats"]["method"] == "local"]
    fallback = [
        r for r in true_results if r["stats"]["method"] == "global"
    ]
    stats = {
        "grids": usable,
        "excluded": excluded,
        "attempts": attempts,
        "local": len(local),
        "fallback": len(fallback),
        "local_expansions": mean_or_none(
            [r["stats"]["expansions"] for r in local]
        ),
        "local_exp_ratio": None,
        "fallback_expansions": mean_or_none(
            [r["explored"] for r in fallback]
        ),
        "global_expansions": mean_or_none(
            [r["explored"] for r in false_results]
        ),
        "time_true": mean_or_none([r["time_ms"] for r in true_results]),
        "time_false": mean_or_none([r["time_ms"] for r in false_results]),
        "ratio_mean": mean_or_none(ratios_true),
        "ratio_max": max_or_none(ratios_true),
    }
    if stats["local_expansions"] is not None:
        stats["local_exp_ratio"] = (
            stats["local_expansions"] / REPAIR_MAX_EXPANSIONS
        )
    return stats, excluded, attempts


def cpu_name():
    """Nom du processeur lu dans /proc/cpuinfo, avec repli portable."""
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def write_markdown(path, rows, meta):
    """Écrit audit/RESULTATS_REPARATION.md : contexte puis tableau."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Résultats de la réparation locale",
        "",
        f"- Date : {meta['date']}",
        f"- Machine : {meta['machine']}",
        f"- Processeur : {meta['cpu']} ({meta['cores']} cœurs logiques)",
        f"- Python : {meta['python']}",
        f"- Graine : {meta['seed']}",
        "- Tailles : 100x100, 200x200",
        "- Densités : 10 %, 20 %, 30 %",
        "- Tailles d'obstacle : "
        + ", ".join(str(size) for size in meta["obstacle_sizes"]),
        f"- Grilles utilisables par cas : {meta['grids']}",
        f"- Limite de calcul A* global : {meta['time_limit_ms']} ms",
        f"- Grilles exclues : {meta['excluded_total']} "
        f"(sur {meta['attempts_total']} tirages)",
        "- Référence : longueur BFS exacte sur la grille après pose de "
        "l'obstacle.",
        "",
        "| Taille | Densité | Obst. | Grilles | Réparées locales | "
        "Repli global | Expans. locales | Ratio exp. locales (après/400) | "
        "Expans. repli global | Expans. A* global | "
        "Temps repair=True (ms) | Temps repair=False (ms) | "
        "Ratio long. moy. | Ratio long. max |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        (
            size_label,
            density_label,
            obstacle_size,
            count,
            local,
            fallback,
            local_exp,
            local_exp_ratio,
            fallback_exp,
            global_exp,
            time_true,
            time_false,
            ratio_mean,
            ratio_max,
        ) = row
        lines.append(
            f"| {size_label} | {density_label} | {obstacle_size} | "
            f"{count} | {local}/{count} | {fallback} | "
            f"{fmt(local_exp, 1)} | {fmt(local_exp_ratio)} | "
            f"{fmt(fallback_exp, 1)} | "
            f"{fmt(global_exp, 1)} | {fmt(time_true)} | "
            f"{fmt(time_false)} | {fmt(ratio_mean)} | "
            f"{fmt(ratio_max)} |"
        )
    lines += [
        "",
        "Lecture : « Réparées locales » compte les chemins acceptés par "
        "`repair_path` ; « Repli global » ceux qui retombent sur la recherche "
        "globale. Les expansions locales portent sur les cas réparés "
        "localement ; le ratio les divise par 400 (valeur avant le LOT 16 "
        "bis) et vaut « - » sans cas réparé localement. Les expansions A* "
        "global sur `repair=False`. Le temps est mesuré autour de "
        "`refreshed_path` (ms), repli compris pour "
        "`repair=True`. Le ratio est la longueur du chemin réparé divisé par "
        "la longueur optimale BFS du nouvel état ; il vaut « - » sans cas "
        "valide.",
        "",
        "| Taille | Densité | Obst. | Grilles exclues | Tirages |",
        "|---|---:|---:|---:|---:|",
    ]
    for (size_label, density_label, obstacle_size), (excluded, attempts) in (
        meta["excluded"].items()
    ):
        lines.append(
            f"| {size_label} | {density_label} | {obstacle_size} | "
            f"{excluded} | {attempts} |"
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None):
    """Point d'entrée CLI : tirages, mesures, export Markdown."""
    parser = argparse.ArgumentParser(
        description="Benchmark réparation locale / repli A* global sans Tk."
    )
    parser.add_argument("--sizes", default=DEFAULT_SIZES)
    parser.add_argument("--densities", default=DEFAULT_DENSITIES)
    parser.add_argument("--grids", type=int, default=DEFAULT_GRIDS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--obstacle-sizes",
        default=DEFAULT_SIZES_OBSTACLE,
        help="tailles d'obstacle séparées par des virgules (1 à 5)",
    )
    parser.add_argument(
        "--time-limit-ms", type=int, default=DEFAULT_TIME_LIMIT_MS
    )
    parser.add_argument(
        "--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS
    )
    parser.add_argument(
        "--md", default="audit/RESULTATS_REPARATION.md"
    )
    args = parser.parse_args(argv)

    sizes = parse_sizes(args.sizes)
    densities = parse_densities(args.densities)
    try:
        obstacle_sizes = parse_obstacle_sizes(args.obstacle_sizes)
    except ValueError as exc:
        parser.error(str(exc))

    rows = []
    excluded_stats = {}
    excluded_total = 0
    attempts_total = 0
    for size_index, (rows_count, cols_count) in enumerate(sizes):
        for density_index, density in enumerate(densities):
            for obstacle_index, obstacle_size in enumerate(obstacle_sizes):
                seed = (
                    args.seed
                    + size_index * 100000
                    + density_index * 1000
                    + obstacle_index
                )
                rng = random.Random(seed)
                stats, excluded, attempts = run_case(
                    rows_count,
                    cols_count,
                    density,
                    obstacle_size,
                    rng,
                    args.grids,
                    args.time_limit_ms,
                    args.max_attempts,
                )
                size_label = f"{rows_count}x{cols_count}"
                density_label = f"{density * 100:.0f} %"
                excluded_stats[
                    (size_label, density_label, obstacle_size)
                ] = (excluded, attempts)
                excluded_total += excluded
                attempts_total += attempts
                print(
                    f"{size_label} {density_label} obstacle {obstacle_size} : "
                    f"{stats['grids']} grilles, {excluded} exclues, "
                    f"locales {stats['local']}/{stats['grids']}, "
                    f"repli {stats['fallback']}",
                    flush=True,
                )
                rows.append(
                    (
                        size_label,
                        density_label,
                        obstacle_size,
                        stats["grids"],
                        stats["local"],
                        stats["fallback"],
                        stats["local_expansions"],
                        stats["local_exp_ratio"],
                        stats["fallback_expansions"],
                        stats["global_expansions"],
                        stats["time_true"],
                        stats["time_false"],
                        stats["ratio_mean"],
                        stats["ratio_max"],
                    )
                )

    meta = {
        "date": datetime.date.today().isoformat(),
        "machine": platform.platform(),
        "cpu": cpu_name(),
        "cores": os.cpu_count(),
        "python": platform.python_version(),
        "seed": args.seed,
        "grids": args.grids,
        "obstacle_sizes": obstacle_sizes,
        "time_limit_ms": args.time_limit_ms,
        "excluded_total": excluded_total,
        "attempts_total": attempts_total,
        "excluded": excluded_stats,
    }
    write_markdown(args.md, rows, meta)
    print(f"Tableau : {args.md}")


if __name__ == "__main__":
    main()
