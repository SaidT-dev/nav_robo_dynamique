"""Tests sans fenêtre du rendu Fedora (F-019).

Vérifie la police de repli déclarée et l'absence de symboles emoji dans les
sources : les glyphes géométriques choisis existent dans DejaVu Sans.
La vérification visuelle de la fenêtre reste manuelle (voir CHANGES.md).
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import END, ROBOT, START
from ui import FONT_CANDIDATES, cell_style

# Plages des emojis et pictogrammes qui dépendent d'une police dédiée.
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\uFE0F]")

# Glyphes géométriques présents dans DejaVu Sans (vérifié par fc-list).
SAFE_SYMBOLS = {"▶", "◎", "●", "■"}


def test_f019_police_de_repli_dejavu():
  assert FONT_CANDIDATES[0] == "DejaVu Sans"
  assert "helvetica" in FONT_CANDIDATES


def test_f019_symboles_sans_emoji():
  for state in (START, END, ROBOT):
    symbol = cell_style(state)[1]
    assert symbol
    assert symbol in SAFE_SYMBOLS
    assert all(ord(char) < 0x1F000 for char in symbol)


def test_f019_sources_sans_emoji():
  for name in ("ui.py", "simulation.py"):
    text = (ROOT / name).read_text(encoding="utf-8")
    assert not EMOJI.search(text), name


def test_f019_aucune_police_windows():
  text = (ROOT / "ui.py").read_text(encoding="utf-8")
  assert "Segoe UI" not in text


if __name__ == "__main__":
  failures = 0
  for name, func in sorted(globals().items()):
    if name.startswith("test_") and callable(func):
      try:
        func()
        print(f"OK   {name}")
      except AssertionError as exc:
        failures += 1
        print(f"FAIL {name} : {exc}")
  sys.exit(1 if failures else 0)
