"""Tests du lanceur `tests/run_all.py` (F-016), sans tkinter."""

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from run_all import discover, result_counts, run_file, run_suite


def test_f016_compte_les_lignes_de_resultat():
  output = "\n".join([
      "OK   test_un",
      "ok    cas_caracterisation",
      "FAIL test_deux : boum",
      "ECHEC cas_trois",
      "3 OK, 1 FAIL",
      "",
  ])
  assert result_counts(output) == (2, 2)


def test_f016_decouvre_tous_les_fichiers_de_test():
  names = [path.name for path in discover(ROOT / "tests")]
  assert "test_temps.py" in names
  assert "test_run_all.py" in names
  assert all(name.startswith("test_") for name in names)
  assert "run_all.py" not in names


def test_f016_un_fichier_en_echec_est_signale():
  with tempfile.TemporaryDirectory() as tmp:
    directory = Path(tmp)
    passing = directory / "test_pass.py"
    passing.write_text('print("OK   test_a")\n', encoding="utf-8")
    failing = directory / "test_fail.py"
    failing.write_text(
        'import sys\nprint("FAIL test_b")\nsys.exit(1)\n',
        encoding="utf-8",
    )

    result = run_file(passing)
    assert result["ok"] is True
    assert result["passed"] == 1

    result = run_file(failing)
    assert result["ok"] is False
    assert result["failed"] == 1

    assert run_suite(directory) == 1


if __name__ == "__main__":
  failures = 0
  for name, func in sorted(globals().items()):
    if name.startswith("test_") and callable(func):
      try:
        func()
        print(f"OK   {name}")
      except Exception as exc:  # noqa: BLE001
        failures += 1
        print(f"FAIL {name} : {type(exc).__name__}: {exc}")
  sys.exit(1 if failures else 0)
