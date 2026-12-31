"""Benchmark de la stratégie hybride B+A en simulation complète (LOT 17).

Exécution :

    python3 benchmark_strategie.py

Sans Tk. Réutilise `strategy.simulate_loop` (boucle extraite du test de
robustesse) : obstacles aléatoires à chaque pas, déplacement du robot, 800 pas
maximum, 100x100, densités 10 et 20 %, 20 grilles par cas, obstacles carrés de
taille 2, 2 cases modifiées par tick, budgets 2 ms et 100 ms. Trois
configurations : A* sans réparation, A* avec réparation locale, Anytime avec
réparation locale. Écrit `audit/RESULTATS_STRATEGIE.md`.
"""

import argparse
import datetime
import os
import platform
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from algorithms import RUNNERS
from benchmark_replan import bfs_path, cpu_name, fmt
from config import EMPTY, END_CELL, OBSTACLE, START_CELL
from simulation import random_obstacle_field
from strategy import simulate_loop

DEFAULT_SEED = 20261115
DEFAULT_GRIDS = 20
DEFAULT_DENSITIES = (0.1, 0.2)
DEFAULT_BUDGETS = (2, 100)
DEFAULT_MAX_STEPS = 800
DEFAULT_RATE = 2
DEFAULT_OBSTACLE_SIZE = 2
ROWS = COLS = 100
START = START_CELL
END = END_CELL
CONFIGURATIONS = (
        ("A*, repair=False", "A*", False),
        ("A*, repair=True", "A*", True),
        ("Anytime, repair=True", "Anytime", True),
)


def build_grids(density, count, seed, max_attempts=2000):
    """20 grilles 100x100 avec chemin initial, ou compteurs d'exclusion."""
    rng = random.Random(seed)
    grids = []
    excluded = 0
    attempts = 0
    while len(grids) < count and attempts < max_attempts:
        attempts += 1
        grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
        blocked = random_obstacle_field(
                grid,
                START,
                END,
                rng,
                density,
                DEFAULT_OBSTACLE_SIZE,
        )
        for r, c in blocked:
            grid[r][c] = OBSTACLE
        initial = bfs_path(grid, START, END)
        if not initial:
            excluded += 1
            continue
        simulation_seed = seed + attempts
        grids.append((grid, simulation_seed, len(initial)))
    return grids, excluded, attempts


def summarize(results):
    """Agrège les résultats de simulation d'un cas."""
    count = len(results)
    arrived = [r for r in results if r["arrived"]]
    local = sum(r["methods"]["local"] for r in results)
    global_count = sum(r["methods"]["global"] for r in results)
    replans = local + global_count
    ratios = [
            r["steps"] / r["optimal_initial"]
            for r in arrived
            if r["optimal_initial"] > 0
    ]
    return {
            "count": count,
            "arrived": len(arrived),
            "steps": statistics.mean(r["steps"] for r in results),
            "replans": statistics.mean(r["replans"] for r in results),
            "local_share": local / replans if replans else None,
            "compute_ms": statistics.mean(
                    r["compute_ms"] for r in results
            ),
            "no_path": sum(
                    1 for r in results if r["stop_reason"] == "aucun_chemin"
            ),
            "timeout": sum(
                    1
                    for r in results
                    if r["stop_reason"] == "temps_insuffisant"
            ),
            "ratio": statistics.mean(ratios) if ratios else None,
    }


def run_case(grids, budget_ms, algorithm, repair, max_steps=DEFAULT_MAX_STEPS):
    """Exécute une configuration sur les grilles d'un cas."""
    search = RUNNERS[algorithm]
    results = []
    for base_grid, simulation_seed, optimal in grids:
        grid = [row[:] for row in base_grid]
        rng = random.Random(simulation_seed)
        result = simulate_loop(
                grid,
                START,
                END,
                rng,
                max_steps=max_steps,
                rate=DEFAULT_RATE,
                obstacle_size=DEFAULT_OBSTACLE_SIZE,
                time_limit_ms=budget_ms,
                search=search,
                repair=repair,
        )
        result["optimal_initial"] = optimal
        results.append(result)
    return summarize(results)


def write_markdown(path, rows, meta):
    """Écrit audit/RESULTATS_STRATEGIE.md : contexte puis tableau."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Résultats de la stratégie hybride B+A en simulation",
        "",
        f"- Date : {meta['date']}",
        f"- Machine : {meta['machine']}",
        f"- Processeur : {meta['cpu']} ({meta['cores']} cœurs logiques)",
        f"- Python : {meta['python']}",
        f"- Graine : {meta['seed']}",
        f"- Taille : {ROWS}x{COLS}",
        "- Densités : " + ", ".join(
                f"{density * 100:.0f} %" for density in meta["densities"]
        ),
        f"- Grilles utilisables par cas : {meta['grids']}",
        f"- Taille des obstacles : {DEFAULT_OBSTACLE_SIZE}",
        f"- Cases modifiées par tick : {DEFAULT_RATE}",
        f"- Pas maximum par simulation : {DEFAULT_MAX_STEPS}",
        "- Budgets testés (ms) : "
        + ", ".join(str(budget) for budget in meta["budgets"]),
        "- Configurations : (1) A*, repair=False ; (2) A*, repair=True ; "
        "(3) Anytime, repair=True",
        f"- Grilles sans chemin exclues : {meta['excluded_total']} "
        f"(sur {meta['attempts_total']} tirages)",
        "- Référence de longueur : plus court chemin BFS initial.",
        "",
        "| Densité | Budget (ms) | Configuration | Arrivées | Pas moy. | "
        "Replan. moy. | Part locale | Temps calcul cumulé moy. (ms) | "
        "Arrêts aucun chemin | Arrêts temps insuffisant | "
        "Ratio long. parcourue / optimale initiale |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for (
            density_label,
            budget,
            configuration,
            stats,
    ) in rows:
        lines.append(
                f"| {density_label} | {budget} | {configuration} | "
                f"{stats['arrived']}/{stats['count']} | "
                f"{fmt(stats['steps'], 1)} | {fmt(stats['replans'], 1)} | "
                f"{fmt(stats['local_share'])} | "
                f"{fmt(stats['compute_ms'])} | {stats['no_path']} | "
                f"{stats['timeout']} | {fmt(stats['ratio'])} |"
        )
    lines += [
        "",
        "Lecture : « Arrivées » compte les simulations où le robot atteint "
        "l'arrivée en 800 pas au plus. « Pas moy. » et « Replan. moy. » sont "
        "les moyennes par grille sur les 20 grilles. « Part locale » est le "
        "rapport réparations locales / replanifications (locale ou globale) ; "
        "il vaut « - » sans replanification. Le temps cumulé mesure les appels "
        "à `refreshed_path` (réparation et recherche globale comprises), "
        "moyenné par grille. « Arrêts aucun chemin » et « Arrêts temps "
        "insuffisant » comptent les simulations arrêtées par ces messages. Le "
        "ratio est le nombre de pas du trajet divisé par la longueur optimale "
        "BFS de la grille initiale, moyenné sur les arrivées ; il vaut « - » "
        "sans arrivée.",
        "",
        "| Densité | Grilles exclues | Tirages |",
        "|---|---:|---:|",
    ]
    for density_label, (excluded, attempts) in meta["excluded"].items():
        lines.append(f"| {density_label} | {excluded} | {attempts} |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv=None):
    """Point d'entrée CLI : tirages, simulations, export Markdown."""
    parser = argparse.ArgumentParser(
            description="Benchmark stratégie hybride B+A sans Tk."
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--grids", type=int, default=DEFAULT_GRIDS)
    parser.add_argument(
            "--max-steps", type=int, default=DEFAULT_MAX_STEPS
    )
    parser.add_argument(
            "--md", default="audit/RESULTATS_STRATEGIE.md"
    )
    args = parser.parse_args(argv)

    rows = []
    excluded_stats = {}
    excluded_total = 0
    attempts_total = 0
    for density_index, density in enumerate(DEFAULT_DENSITIES):
        density_label = f"{density * 100:.0f} %"
        density_seed = args.seed + density_index * 100000
        grids, excluded, attempts = build_grids(
                density, args.grids, density_seed
        )
        excluded_stats[density_label] = (excluded, attempts)
        excluded_total += excluded
        attempts_total += attempts
        print(
                f"{density_label} : {len(grids)} grilles, {excluded} exclues",
                flush=True,
        )
        for budget in DEFAULT_BUDGETS:
            for configuration, algorithm, repair in CONFIGURATIONS:
                stats = run_case(
                        grids, budget, algorithm, repair, args.max_steps
                )
                print(
                        f"{density_label} {budget} ms {configuration} : "
                        f"arrivées {stats['arrived']}/{stats['count']}, "
                        f"pas {stats['steps']:.1f}, "
                        f"replan {stats['replans']:.1f}, "
                        f"temps {stats['compute_ms']:.3f} ms",
                        flush=True,
                )
                rows.append(
                        (density_label, budget, configuration, stats)
                )

    meta = {
            "date": datetime.date.today().isoformat(),
            "machine": platform.platform(),
            "cpu": cpu_name(),
            "cores": os.cpu_count(),
            "python": platform.python_version(),
            "seed": args.seed,
            "grids": args.grids,
            "densities": DEFAULT_DENSITIES,
            "budgets": DEFAULT_BUDGETS,
            "excluded_total": excluded_total,
            "attempts_total": attempts_total,
            "excluded": excluded_stats,
    }
    write_markdown(args.md, rows, meta)
    print(f"Tableau : {args.md}")


if __name__ == "__main__":
    main()
