"""Constantes de grille, états de case et palette (aucun import Tk)."""

ROWS, COLS = 100, 100
START_CELL = (2, 2)
END_CELL = (ROWS - 3, COLS - 3)

# Borne de calcul par défaut d'A*, en millisecondes (F-003).
TIME_LIMIT_MS = 100

# Recherche initiale anytime (F-038) : passes d'A* pondéré avec poids
# décroissants, jusqu'à A* exact (w = 1). La borne de sous-optimalité d'une
# passe est w x longueur optimale.
ANYTIME_WEIGHTS = (3.0, 2.0, 1.5, 1.0)

# Réparation locale (LOT 16) : un détour est accepté si sa longueur reste
# dans (1 + REPAIR_MARGIN) x l'ancien chemin ; recherche locale bornée à
# REPAIR_MAX_EXPANSIONS nœuds avant repli sur la recherche globale.
REPAIR_MARGIN = 0.10
REPAIR_MAX_EXPANSIONS = 400

# Relance après un timeout sans aucun chemin (F-034) : la limite double à
# chaque essai, avec un plancher de 10 ms (0 ms doublerait à l'infini) et un
# plafond de 2000 ms (au-delà, on arrête et on prévient l'utilisateur).
MIN_RETRY_LIMIT_MS = 10
MAX_RETRY_LIMIT_MS = 2000

# Obstacles aléatoires (F-006) : densité initiale, cases tirées par tick, graine
# et cadence indépendante de l'animation.
RANDOM_OBSTACLE_DENSITY = 0.10
RANDOM_OBSTACLE_RATE = 2
RANDOM_OBSTACLE_SEED = 20261114
RANDOM_TICK_MS = 300

# Taille des obstacles (F-035) : un clic ou un tirage aléatoire pose un carré
# de OBSTACLE_SIZE x OBSTACLE_SIZE cases. 1 = ancien comportement (une case).
DEFAULT_OBSTACLE_SIZE = 2
MAX_OBSTACLE_SIZE = 5

# Réinitialisation complète de l'interface (F-022) : mode d'édition, position
# du curseur de vitesse et pause correspondante (speed_ms = 550 - curseur).
DEFAULT_MODE = "obstacle"
DEFAULT_SPEED_SLIDER = 200
DEFAULT_SPEED_MS = 350

# Taille de case : la grille doit tenir à l'écran, sans devenir illisible.
MIN_CELL_SIZE = 4
CANVAS_MAX_WIDTH = 760
CANVAS_MAX_HEIGHT = 720

# F-029 : sous ce seuil (pixels), les symboles ne sont plus lisibles ; seules
# les couleurs du robot, du départ et de l'arrivée restent affichées.
SYMBOL_MIN_CELL_SIZE = 14

# Barre latérale fixe et taille minimale de fenêtre (pixels).
SIDEBAR_WIDTH = 220
MIN_WINDOW_WIDTH = 640
MIN_WINDOW_HEIGHT = 480


def fit_cells(avail_width, avail_height, rows, cols, min_cell=MIN_CELL_SIZE):
    """Taille entière de case et marges (x, y) pour centrer la grille.

    La zone disponible peut être plus petite que la grille minimale : la taille
    est alors bornée par `min_cell` et les marges valent 0 (jamais négatives).
    """
    if rows <= 0 or cols <= 0:
        raise ValueError("rows et cols doivent être positifs")
    width = max(0, int(avail_width))
    height = max(0, int(avail_height))
    size = max(min_cell, min(width // cols, height // rows))
    offset_x = max(0, (width - cols * size) // 2)
    offset_y = max(0, (height - rows * size) // 2)
    return size, offset_x, offset_y


def cell_size(
        rows, cols, max_width=CANVAS_MAX_WIDTH, max_height=CANVAS_MAX_HEIGHT
):
    """Taille en pixels d'une case pour tenir dans max_width x max_height."""
    return fit_cells(max_width, max_height, rows, cols)[0]


def cell_center(row, col, size, offset_x=0, offset_y=0):
    """Centre pixel d'une case, décalage de centrage compris."""
    half = size / 2
    return (offset_x + col * size + half, offset_y + row * size + half)


def pixel_to_cell(x, y, size, offset_x=0, offset_y=0, rows=ROWS, cols=COLS):
    """Case (ligne, colonne) sous un pixel, ou None hors de la grille."""
    if size <= 0:
        return None
    col = (x - offset_x) // size
    row = (y - offset_y) // size
    if 0 <= row < rows and 0 <= col < cols:
        return int(row), int(col)
    return None


def symbols_visible(size):
    """True si la case est assez grande pour afficher un symbole lisible."""
    return size >= SYMBOL_MIN_CELL_SIZE

EMPTY = 0
OBSTACLE = 1
START = 2
END = 3
PATH = 4
ROBOT = 5

# Palette Modern Dark (Style VS Code / Cyber UI)
COLOR_BG_DARK = "#1E1E2E"  # Fond principal
COLOR_PANEL_BG = "#252538"  # Fond des panneaux latéraux
COLOR_CARD_BG = "#2F2F46"  # Cartes de métriques
COLOR_TEXT = "#CDD6F4"  # Texte principal
COLOR_TEXT_MUTED = "#A6ADC8"  # Texte secondaire

COLOR_EMPTY_CELL = "#181825"  # Case vide
COLOR_GRID_BORDER = "#313244"  # Grille
COLOR_OBSTACLE = "#45475A"  # Obstacle (Gris foncé)
COLOR_START = "#A6E3A1"  # Vert pastel brillant
COLOR_END = "#F38BA8"  # Rouge pastel / Rose
COLOR_PATH = "#FAB387"  # Orange chaleureux
COLOR_ROBOT = "#89B4FA"  # Bleu néon clair
COLOR_EXPLORED = "#2E3B55"  # Case explorée par le dernier calcul (F-037)
