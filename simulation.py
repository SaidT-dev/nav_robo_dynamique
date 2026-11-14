"""Décisions pures du robot dynamique : aucun import tkinter.

Le module ne modifie jamais la grille : il répond à des questions sur son
état, ce qui rend la logique testable sans interface.
"""

from config import OBSTACLE, TIME_LIMIT_MS
from pathfinding import run_astar


def is_free(grid, cell):
  """True si la case n'est pas un obstacle."""
  r, c = cell
  return grid[r][c] != OBSTACLE


def path_is_clear(grid, path):
  """True si toutes les cases du chemin sont encore libres."""
  return all(is_free(grid, cell) for cell in path)


def next_free_step(grid, path):
  """Case suivante si elle est libre, sinon None (chemin inutilisable)."""
  if not path:
    return None
  return path[0] if is_free(grid, path[0]) else None


def path_pixels(path, robot_pos, cell_size):
  """Points pixels de la ligne : centre du robot puis centres des cases.

  Retourne une liste vide si le chemin est vide, ce qui permet de masquer
  la ligne sans la recréer.
  """
  if not path:
    return []
  cells = [robot_pos]
  for cell in path:
    if cell != cells[-1]:
      cells.append(cell)
  half = cell_size / 2
  return [(c * cell_size + half, r * cell_size + half) for r, c in cells]


def path_matches(path, robot_pos, end):
  """True si le chemin part d'une case voisine du robot et finit sur l'arrivée."""
  if not path:
    return False
  dr = abs(path[0][0] - robot_pos[0])
  dc = abs(path[0][1] - robot_pos[1])
  return dr + dc == 1 and path[-1] == end


def no_path_message(path):
  """Message affiché quand A* n'a trouvé aucun chemin, sinon chaîne vide."""
  if path:
    return ""
  return "⚠️ Aucun chemin : destination inaccessible"


def timeout_message(timed_out):
  """Indicateur affiché quand la limite de calcul est dépassée."""
  if timed_out:
    return "⏱ Temps de calcul dépassé"
  return ""


def refreshed_path(grid, robot_pos, end, path, time_limit_ms=TIME_LIMIT_MS):
  """Chemin utilisable maintenant, et faut-il le remettre à jour ?

  Si `path` est encore praticable, il est renvoyé tel quel (replanned=False).
  Sinon A* recalcule depuis `robot_pos` ; en cas d'échec le chemin périmé est
  invalidé et la liste vide est renvoyée (replanned=True).

  Retourne (chemin, durée_ms, nœuds_explorés, temps_dépassé, replanned).
  """
  if path and path_is_clear(grid, path):
    return list(path), 0.0, 0, False, False

  fresh, elapsed, explored, timed_out = run_astar(
      grid, robot_pos, end, time_limit_ms
  )
  if fresh:
    return list(fresh), elapsed, explored, timed_out, True
  return [], elapsed, explored, timed_out, True
