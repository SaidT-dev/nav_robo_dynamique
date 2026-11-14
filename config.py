"""Constantes de grille, états de case et palette (aucun import Tk)."""

ROWS, COLS = 20, 20
CELL_SIZE = 32  # Taille en pixels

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
