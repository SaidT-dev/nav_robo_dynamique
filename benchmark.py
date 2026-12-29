"""Benchmark comparatif des algorithmes (aucun import Tk).

Exécution :

    python3 benchmark.py

Paramètres par défaut : tailles 100x100, 200x200, 500x500 ; densités 10 %,
20 %, 30 % ; 20 grilles utilisables par cas ; graine fixe 20261115. Les
grilles sans chemin sont exclues et comptées. Sorties : un CSV (ignoré par
git) et `audit/RESULTATS.md` (tableau lisible, versionné).
"""

import argparse
import csv
import datetime
import os
import platform
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from algorithms import ALGORITHMS, RUNNERS, run_bfs
from anytime import run_anytime_detailed
from config import EMPTY, OBSTACLE

DEFAULT_SIZES = "100x100,200x200,500x500"
DEFAULT_DENSITIES = "0.1,0.2,0.3"
DEFAULT_GRIDS = 20
DEFAULT_SEED = 20261115
DEFAULT_TIME_LIMIT_MS = 10000
DEFAULT_MAX_ATTEMPTS = 500
DEFAULT_ANYTIME_SIZES = "100x100,200x200"
DEFAULT_LIMITS = "1,2,5,20,100"
# Sans --limits, le benchmark historique garde les quatre algorithmes classiques
# et les mêmes sorties ; Anytime est mesuré par le mode --limits.
DEFAULT_ALGORITHMS = tuple(name for name in ALGORITHMS if name != "Anytime")
ANYTIME_ALGORITHM = "Anytime"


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


def parse_limits(text):
    """Convertit « 1,2,5,20,100 » en liste d'entiers (ms)."""
    limits = []
    for item in text.replace(" ", "").split(","):
        if not item:
            continue
        value = int(item)
        if value < 0:
            raise ValueError("un budget doit être positif ou nul")
        limits.append(value)
    if not limits:
        raise ValueError("--limits doit contenir au moins un budget")
    return limits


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


def mean_std(values):
    """Moyenne et écart-type d'échantillon ; (0, 0) si la liste est vide."""
    if not values:
        return 0.0, 0.0
    if len(values) == 1:
        return values[0], 0.0
    return statistics.mean(values), statistics.stdev(values)


def run_case(rows, cols, density, rng, grids, time_limit_ms, max_attempts):
    """Exécute un cas et retourne (statistiques, grilles exclues)."""
    stats = {
        name: {"time": [], "length": [], "nodes": [], "timeouts": 0}
        for name in DEFAULT_ALGORITHMS
    }
    start = (0, 0)
    end = (rows - 1, cols - 1)
    excluded = 0
    attempts = 0
    usable = 0

    while usable < grids:
        if attempts >= max_attempts:
            break
        attempts += 1
        grid = make_grid(rng, rows, cols, density)
        probe, _elapsed, _nodes, _timed_out = run_bfs(
            grid, start, end, time_limit_ms
        )
        if probe is None:
            excluded += 1
            continue
        usable += 1

        for name in DEFAULT_ALGORITHMS:
            path, elapsed, explored, timed_out = RUNNERS[name](
                grid, start, end, time_limit_ms
            )
            if path is None or timed_out:
                stats[name]["timeouts"] += 1
                continue
            stats[name]["time"].append(elapsed)
            stats[name]["length"].append(len(path))
            stats[name]["nodes"].append(explored)

    return stats, excluded, attempts


def write_csv(path, rows):
    """Écrit les lignes de mesures en CSV, en-tête compris."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "taille",
                "densite",
                "algorithme",
                "grilles",
                "grilles_exclues",
                "timeouts",
                "temps_moy_ms",
                "temps_ecart_type_ms",
                "longueur_moy",
                "longueur_ecart_type",
                "noeuds_moy",
                "noeuds_ecart_type",
            ]
        )
        for row in rows:
            writer.writerow(row)


def write_markdown(path, rows, meta):
    """Écrit audit/RESULTATS.md : contexte machine puis tableau des mesures."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Résultats du benchmark",
        "",
        f"- Date : {meta['date']}",
        f"- Machine : {meta['machine']}",
        f"- Processeur : {meta['cpu']} ({meta['cores']} cœurs logiques)",
        f"- Python : {meta['python']}",
        f"- Graine : {meta['seed']}",
        f"- Limite de calcul par exécution : {meta['time_limit_ms']} ms",
        f"- Grilles utilisables visées par cas : {meta['grids']}",
        f"- Grilles sans chemin exclues : {meta['excluded_total']} "
        f"(sur {meta['attempts_total']} tirages)",
        "",
        "| Taille | Densité | Algorithme | Grilles | Temps moy. (ms) | "
        "Écart-type (ms) | Longueur moy. | Écart-type | Nœuds moy. | "
        "Écart-type | Timeouts |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        (
            size,
            density,
            algorithm,
            count,
            excluded,
            timeouts,
            time_mean,
            time_std,
            length_mean,
            length_std,
            nodes_mean,
            nodes_std,
        ) = row
        lines.append(
            f"| {size} | {density} | {algorithm} | {count} | "
            f"{time_mean:.3f} | {time_std:.3f} | {length_mean:.1f} | "
            f"{length_std:.1f} | {nodes_mean:.1f} | {nodes_std:.1f} | "
            f"{timeouts} |"
        )

    lines += [
        "",
        "Lecture : le temps est celui renvoyé par l'algorithme (recherche "
        "seule, sans Tk). La longueur est le nombre de pas du chemin. Les "
        "nœuds sont les cases uniques développées. Les grilles sans chemin "
        "sont exclues et comptées ci-dessous.",
        "",
        "| Taille | Densité | Grilles exclues | Tirages |",
        "|---|---:|---:|---:|",
    ]
    for (size, density), (excluded, attempts) in meta["excluded"].items():
        lines.append(f"| {size} | {density} | {excluded} | {attempts} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def run_anytime_case(
        rows, cols, density, rng, grids, limits, time_limit_ms, max_attempts
):
    """Grilles utilisables et mesures A* / Anytime à chaque budget."""
    entries = []
    excluded = 0
    attempts = 0
    start = (0, 0)
    end = (rows - 1, cols - 1)

    while len(entries) < grids:
        if attempts >= max_attempts:
            break
        attempts += 1
        grid = make_grid(rng, rows, cols, density)
        probe, _elapsed, _nodes, _timed_out = run_bfs(
            grid, start, end, time_limit_ms
        )
        if probe is None:
            excluded += 1
            continue
        entries.append((grid, len(probe)))

    stats = {}
    for limit in limits:
        for name in ("A*", ANYTIME_ALGORITHM):
            stats[(limit, name)] = {
                "total": len(entries),
                "complete": 0,
                "ratios": [],
                "times": [],
                "passes": [],
            }

    for grid, optimal in entries:
        for limit in limits:
            for name in ("A*", ANYTIME_ALGORITHM):
                bucket = stats[(limit, name)]
                if name == ANYTIME_ALGORITHM:
                    path, elapsed, _nodes, timed_out, details = (
                        run_anytime_detailed(grid, start, end, limit)
                    )
                    passes = sum(
                        1 for item in details.passes if item.length is not None
                    )
                else:
                    path, elapsed, _nodes, timed_out = RUNNERS[name](
                        grid, start, end, limit
                    )
                    passes = 1 if (path is not None and not timed_out) else 0
                complete = path is not None and not timed_out
                bucket["times"].append(elapsed)
                bucket["passes"].append(passes)
                if complete:
                    bucket["complete"] += 1
                    bucket["ratios"].append(len(path) / optimal)

    return stats, excluded, attempts


def write_anytime_markdown(path, rows, meta):
    """Écrit audit/RESULTATS_ANYTIME.md : comparaison A* / Anytime par budget."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Résultats anytime — budgets de calcul",
        "",
        f"- Date : {meta['date']}",
        f"- Machine : {meta['machine']}",
        f"- Processeur : {meta['cpu']} ({meta['cores']} cœurs logiques)",
        f"- Python : {meta['python']}",
        f"- Graine : {meta['seed']}",
        "- Tailles : 100x100, 200x200",
        "- Densités : 10 %, 20 %, 30 %",
        f"- Grilles utilisables par cas : {meta['grids']}",
        "- Budgets testés (ms) : "
        + ", ".join(str(limit) for limit in meta["limits"]),
        f"- Grilles sans chemin exclues : {meta['excluded_total']} "
        f"(sur {meta['attempts_total']} tirages)",
        f"- Référence optimale : longueur BFS exacte "
        f"(limite {meta['time_limit_ms']} ms)",
        "- A* (référence) et Anytime sont relancés avec le même budget à "
        "chaque grille.",
        "",
        "| Taille | Densité | Budget (ms) | Algorithme | Complètes | "
        "Part complètes | Ratio moy. | Ratio max | Temps moy. (ms) | "
        "Passes terminées (moy.) |",
        "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        (
            size,
            density,
            limit,
            algorithm,
            total,
            complete,
            share,
            ratio_mean,
            ratio_max,
            time_mean,
            passes_mean,
        ) = row
        lines.append(
            f"| {size} | {density} | {limit} | {algorithm} | "
            f"{complete}/{total} | {share:.1f} % | {ratio_mean:.3f} | "
            f"{ratio_max:.3f} | {time_mean:.3f} | {passes_mean:.2f} |"
        )

    lines += [
        "",
        "Lecture : une grille est « complète » si un chemin complet vers "
        "l'arrivée est renvoyé sans temps dépassé (un chemin partiel ne "
        "compte pas). Le ratio est la longueur du chemin divisé par la "
        "longueur optimale BFS, calculé sur les grilles complètes ; il est "
        "affiché à 0.000 si aucune grille n'est complète. Le temps moyen porte "
        "sur toutes les grilles. « Passes terminées » est la moyenne du "
        "nombre de passes d'A* pondéré terminées par grille (0 pour une "
        "passe interrompue, 1 pour A* s'il termine).",
        "",
        "| Taille | Densité | Grilles exclues | Tirages |",
        "|---|---:|---:|---:|",
    ]
    for (size, density), (excluded, attempts) in meta["excluded"].items():
        lines.append(f"| {size} | {density} | {excluded} | {attempts} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None):
    """Point d'entrée CLI : options, tirages, mesures, export CSV et Markdown."""
    parser = argparse.ArgumentParser(
        description="Benchmark BFS / Dijkstra / Greedy / A* sans Tk."
    )
    parser.add_argument("--sizes", default=DEFAULT_SIZES)
    parser.add_argument("--densities", default=DEFAULT_DENSITIES)
    parser.add_argument("--grids", type=int, default=DEFAULT_GRIDS)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument(
        "--time-limit-ms", type=int, default=DEFAULT_TIME_LIMIT_MS
    )
    parser.add_argument(
        "--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS
    )
    parser.add_argument("--csv", default="benchmark.csv")
    parser.add_argument("--md", default="audit/RESULTATS.md")
    parser.add_argument(
        "--limits",
        default=None,
        help="budgets en ms pour comparer A* et Anytime (ex. 1,2,5,20,100)",
    )
    parser.add_argument(
        "--anytime-md", default="audit/RESULTATS_ANYTIME.md"
    )
    args = parser.parse_args(argv)

    if args.limits is not None:
        try:
            limits = parse_limits(args.limits)
        except ValueError as exc:
            parser.error(str(exc))
        sizes = parse_sizes(DEFAULT_ANYTIME_SIZES)
        densities = parse_densities(DEFAULT_DENSITIES)
        rows = []
        excluded_stats = {}
        excluded_total = 0
        attempts_total = 0
        for size_index, (rows_count, cols_count) in enumerate(sizes):
            for density_index, density in enumerate(densities):
                seed = args.seed + size_index * 1000 + density_index
                rng = random.Random(seed)
                stats, excluded, attempts = run_anytime_case(
                    rows_count,
                    cols_count,
                    density,
                    rng,
                    args.grids,
                    limits,
                    args.time_limit_ms,
                    args.max_attempts,
                )
                size_label = f"{rows_count}x{cols_count}"
                density_label = f"{density * 100:.0f} %"
                excluded_stats[(size_label, density_label)] = (
                    excluded,
                    attempts,
                )
                excluded_total += excluded
                attempts_total += attempts
                print(
                    f"{size_label} {density_label} : "
                    f"{args.grids} grilles visées, {excluded} exclues",
                    flush=True,
                )
                for limit in limits:
                    for name in ("A*", ANYTIME_ALGORITHM):
                        bucket = stats[(limit, name)]
                        total = bucket["total"]
                        complete = bucket["complete"]
                        share = 100.0 * complete / total if total else 0.0
                        ratios = bucket["ratios"]
                        ratio_mean = statistics.mean(ratios) if ratios else 0.0
                        ratio_max = max(ratios) if ratios else 0.0
                        time_mean = (
                            statistics.mean(bucket["times"])
                            if bucket["times"]
                            else 0.0
                        )
                        passes_mean = (
                            statistics.mean(bucket["passes"])
                            if bucket["passes"]
                            else 0.0
                        )
                        rows.append(
                            (
                                size_label,
                                density_label,
                                limit,
                                name,
                                total,
                                complete,
                                share,
                                ratio_mean,
                                ratio_max,
                                time_mean,
                                passes_mean,
                            )
                        )
        meta = {
            "date": datetime.date.today().isoformat(),
            "machine": platform.platform(),
            "cpu": cpu_name(),
            "cores": os.cpu_count(),
            "python": platform.python_version(),
            "seed": args.seed,
            "time_limit_ms": args.time_limit_ms,
            "grids": args.grids,
            "limits": limits,
            "excluded_total": excluded_total,
            "attempts_total": attempts_total,
            "excluded": excluded_stats,
        }
        write_anytime_markdown(args.anytime_md, rows, meta)
        print(f"Tableau anytime : {args.anytime_md}")
        return

    sizes = parse_sizes(args.sizes)
    densities = parse_densities(args.densities)
    rows = []
    excluded_stats = {}
    excluded_total = 0
    attempts_total = 0

    for size_index, (rows_count, cols_count) in enumerate(sizes):
        for density_index, density in enumerate(densities):
            seed = args.seed + size_index * 1000 + density_index
            rng = random.Random(seed)
            stats, excluded, attempts = run_case(
                rows_count,
                cols_count,
                density,
                rng,
                args.grids,
                args.time_limit_ms,
                args.max_attempts,
            )
            size_label = f"{rows_count}x{cols_count}"
            density_label = f"{density * 100:.0f} %"
            excluded_stats[(size_label, density_label)] = (excluded, attempts)
            excluded_total += excluded
            attempts_total += attempts
            print(
                f"{size_label} {density_label} : "
                f"{len(stats['A*']['time'])} grilles, {excluded} exclues",
                flush=True,
            )
            for algorithm in DEFAULT_ALGORITHMS:
                values = stats[algorithm]
                time_mean, time_std = mean_std(values["time"])
                length_mean, length_std = mean_std(values["length"])
                nodes_mean, nodes_std = mean_std(values["nodes"])
                rows.append(
                    (
                        size_label,
                        density_label,
                        algorithm,
                        len(values["time"]),
                        excluded,
                        values["timeouts"],
                        time_mean,
                        time_std,
                        length_mean,
                        length_std,
                        nodes_mean,
                        nodes_std,
                    )
                )

    meta = {
        "date": datetime.date.today().isoformat(),
        "machine": platform.platform(),
        "cpu": cpu_name(),
        "cores": os.cpu_count(),
        "python": platform.python_version(),
        "seed": args.seed,
        "time_limit_ms": args.time_limit_ms,
        "grids": args.grids,
        "excluded_total": excluded_total,
        "attempts_total": attempts_total,
        "excluded": excluded_stats,
    }
    write_csv(args.csv, rows)
    write_markdown(args.md, rows, meta)
    print(f"CSV : {args.csv}")
    print(f"Tableau : {args.md}")


if __name__ == "__main__":
    main()
