"""Tests sans tkinter de la géométrie redimensionnable (F-029)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import (
    MIN_CELL_SIZE,
    SYMBOL_MIN_CELL_SIZE,
    cell_center,
    fit_cells,
    pixel_to_cell,
    symbols_visible,
)
from simulation import path_pixels


def test_f029_fenetre_carree():
  # 600x600 pour 100x100 : 6 px par case, aucun centrage.
  assert fit_cells(600, 600, 100, 100) == (6, 0, 0)


def test_f029_fenetre_large_centre_horizontalement():
  # 1200x600 : la hauteur limite à 6 px ; 300 px de marge de chaque côté.
  size, offset_x, offset_y = fit_cells(1200, 600, 100, 100)
  assert size == 6
  assert offset_x == 300
  assert offset_y == 0


def test_f029_fenetre_haute_centre_verticalement():
  size, offset_x, offset_y = fit_cells(600, 1200, 100, 100)
  assert size == 6
  assert offset_x == 0
  assert offset_y == 300


def test_f029_tres_petite_zone_plancher_et_marges_nulles():
  # 200x200 ne peut pas contenir 100 cases de MIN_CELL_SIZE px.
  size, offset_x, offset_y = fit_cells(200, 200, 100, 100)
  assert size == MIN_CELL_SIZE
  assert offset_x == 0
  assert offset_y == 0


def test_f029_grille_100x100_taille_typique():
  # 800x700 : 7 px, grille 700x700 centrée avec 50 px à gauche.
  assert fit_cells(800, 700, 100, 100) == (7, 50, 0)


def test_f029_grille_500x500():
  assert fit_cells(760, 720, 500, 500) == (MIN_CELL_SIZE, 0, 0)


def test_f029_decalage_jamais_negatif():
  for width in (0, 1, 7, 99, 400, 800, 1920):
    for height in (0, 1, 5, 90, 400, 720, 1080):
      for rows, cols in ((1, 1), (4, 9), (100, 100), (500, 500)):
        size, offset_x, offset_y = fit_cells(width, height, rows, cols)
        assert isinstance(size, int)
        assert size >= MIN_CELL_SIZE
        assert offset_x >= 0
        assert offset_y >= 0


def test_f029_pixel_vers_case_avec_decalage_et_taille_non_standard():
  # Taille 7, marge (50, 13) : le centre de la case (4, 3) tombe bien dedans.
  point = cell_center(4, 3, 7, 50, 13)
  assert pixel_to_cell(*point, 7, 50, 13) == (4, 3)
  # Un point de la marge gauche ou au-dessus n'est dans aucune case.
  assert pixel_to_cell(49, 20, 7, 50, 13) is None
  assert pixel_to_cell(60, 12, 7, 50, 13) is None
  # Hors grille à droite et en bas.
  assert pixel_to_cell(50 + 100 * 7, 20, 7, 50, 13) is None
  assert pixel_to_cell(60, 13 + 100 * 7, 7, 50, 13) is None


def test_f029_aller_retour_case_pixel_case():
  for size in (4, 5, 7, 13):
    for offset_x in (0, 3, 50):
      for offset_y in (0, 7, 41):
        for row, col in ((0, 0), (1, 2), (37, 64), (99, 99)):
          point = cell_center(row, col, size, offset_x, offset_y)
          assert pixel_to_cell(*point, size, offset_x, offset_y) == (
              row,
              col,
          )


def test_f029_ligne_du_chemin_utilise_le_decalage():
  points = path_pixels([(2, 3)], (2, 2), 10, offset_x=5, offset_y=7)
  assert points == [(30.0, 32.0), (40.0, 32.0)]
  # Sans décalage, la ligne est identique au comportement historique.
  assert path_pixels([(2, 3)], (2, 2), 10) == [(25.0, 25.0), (35.0, 25.0)]


def test_f029_symboles_masques_sous_le_seuil():
  assert not symbols_visible(SYMBOL_MIN_CELL_SIZE - 1)
  assert symbols_visible(SYMBOL_MIN_CELL_SIZE)
  assert symbols_visible(40)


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
