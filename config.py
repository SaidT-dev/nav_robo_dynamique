"""Constantes de grille, états de case et palette (aucun import Tk)."""

ROWS, COLS = 100, 100
START_CELL = (2, 2)
END_CELL = (ROWS - 3, COLS - 3)

# Borne de calcul par défaut d'A*, en millisecondes (F-003).
TIME_LIMIT_MS = 100

# Obstacles aléatoires (F-006) : densité initiale, cases tirées par tick, graine
# et cadence indépendante de l'animation.
RANDOM_OBSTACLE_DENSITY = 0.10
RANDOM_OBSTACLE_RATE = 2
RANDOM_OBSTACLE_SEED = 20261114
RANDOM_TICK_MS = 300

# Réinitialisation complète de l'interface (F-022) : mode d'édition, position
# du curseur de vitesse et pause correspondante (speed_ms = 550 - curseur).
DEFAULT_MODE = "obstacle"
DEFAULT_SPEED_SLIDER = 200
DEFAULT_SPEED_MS = 350

# Taille de case : la grille doit tenir à l'écran, sans devenir illisible.
MIN_CELL_SIZE = 4
CANVAS_MAX_WIDTH = 760
CANVAS_MAX_HEIGHT = 720


def cell_size(rows, cols, max_width=CANVAS_MAX_WIDTH, max_height=CANVAS_MAX_HEIGHT):
    """Taille en pixels d'une case pour tenir dans max_width x max_height."""
    return max(MIN_CELL_SIZE, min(max_width // cols, max_height // rows))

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
