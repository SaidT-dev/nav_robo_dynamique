"""Structure de grille et opérations indépendantes de Tk."""

from config import COLS, EMPTY, ROWS


def create_grid():
    """Grille vide ROWS x COLS, une ligne par liste."""
    return [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]


def in_bounds(r, c, rows, cols):
    """Bornes explicites : la grille reçue fait foi (pas les globales)."""
    return 0 <= r < rows and 0 <= c < cols


def neighbors(r, c):
    """Quatre voisins orthogonaux, bornes vérifiées par l'appelant."""
    return [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
