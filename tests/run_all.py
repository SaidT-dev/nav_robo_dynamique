"""Lance tous les tests du dossier `tests/` (F-016).

Chaque fichier `test_*.py` est exécuté dans un sous-processus, avec la racine
du projet comme répertoire courant. Le script affiche le nombre de tests
passés par fichier puis le total, et retourne 1 si un fichier échoue.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = ROOT / "tests"

# Les fichiers de tests impriment « OK   nom » (ou « ok » pour la
# caractérisation) et « FAIL/Echec nom » en cas d'échec.
PASS_LINE = re.compile(r"^(?:OK|ok|PASS)\b")
FAIL_LINE = re.compile(r"^(?:FAIL|ECHEC|ÉCHEC)\b")


def result_counts(output):
    """Compte les lignes de tests passés et échoués d'une sortie de test."""
    passed = failed = 0
    for line in output.splitlines():
        if PASS_LINE.match(line):
            passed += 1
        elif FAIL_LINE.match(line):
            failed += 1
    return passed, failed


def discover(directory=TESTS_DIR):
    """Fichiers de tests présents, triés par nom."""
    return sorted(
        path
        for path in Path(directory).glob("test_*.py")
        if path.is_file()
    )


def run_file(path, timeout=600):
    """Exécute un fichier de tests et retourne son bilan."""
    completed = subprocess.run(
        [sys.executable, str(path)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    output = completed.stdout + completed.stderr
    passed, failed = result_counts(output)
    ok = completed.returncode == 0 and failed == 0 and passed > 0
    return {
        "path": Path(path),
        "passed": passed,
        "failed": failed,
        "returncode": completed.returncode,
        "ok": ok,
        "output": output,
    }


def run_suite(directory=TESTS_DIR):
    """Lance tous les tests et retourne 0 si tout passe, 1 sinon."""
    files = discover(directory)
    if not files:
        print(f"Aucun test trouvé dans {directory}")
        return 1

    total_passed = 0
    total_failed = 0
    broken = []

    for path in files:
        try:
            result = run_file(path)
        except subprocess.TimeoutExpired:
            print(f"{path.name:<32} TIMEOUT")
            broken.append(path.name)
            total_failed += 1
            continue

        total_passed += result["passed"]
        total_failed += result["failed"]
        state = "ok" if result["ok"] else "ECHEC"
        print(
            f"{path.name:<32} {result['passed']:>3} passés"
            f"  {result['failed']:>2} échoués  {state}"
        )
        if not result["ok"]:
            broken.append(path.name)
            if result["output"].strip():
                for line in result["output"].rstrip().splitlines():
                    print(f"    {line}")

    print("-" * 56)
    print(f"TOTAL : {total_passed} passés, {total_failed} échoués")
    if broken:
        print("Fichiers en échec : " + ", ".join(broken))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(run_suite())
