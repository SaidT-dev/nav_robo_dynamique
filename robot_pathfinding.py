"""=============================================================================
Nom du Projet : Thème 2 - Navigation intelligente d'un robot dans un environnement dynamique
Niveau : Master 1 ASR/GL
Description : Application interactive professionnelle avec interface graphique
              moderne (Thème Sombre / Dashboard) simulant le pathfinding d'un robot (A*).
=============================================================================
"""

import heapq
import time
import tkinter as tk
from tkinter import ttk

# =============================================================================
# CONFIGURATION ET PALETTE DE COULEURS (DARK THEME / MODERN DASHBOARD)
# =============================================================================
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


class ModernPathfindingUI:

  def __init__(self, root):
    self.root = root
    self.root.title(
        "Robot Pathfinding AI - Control Center | Master 1 ASR/GL"
    )
    self.root.geometry("1020x700")
    self.root.config(bg=COLOR_BG_DARK)
    self.root.resizable(False, False)

    # Grille de données
    self.grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
    self.start = (2, 2)
    self.end = (17, 17)
    self.robot_pos = self.start

    self.grid[self.start[0]][self.start[1]] = START
    self.grid[self.end[0]][self.end[1]] = END

    self.mode = "obstacle"
    self.current_path = []
    self.is_moving = False
    self.animation_id = None
    self.speed_ms = 200  # Vitesse initiale du robot

    # Métriques
    self.calc_time = 0.0
    self.explored_nodes = 0
    self.path_length = 0

    self.setup_ui()
    self.draw_grid()

  def setup_ui(self):
    """Construit l'interface graphique style Dashboard moderne."""
    # En-tête / Header
    header = tk.Frame(self.root, bg=COLOR_PANEL_BG, height=60, padx=20)
    header.pack(fill=tk.X, side=tk.TOP)
    header.pack_propagate(False)

    title_label = tk.Label(
        header,
        text="🤖 NAVIGATION INTELLIGENTE D'UN ROBOT",
        font=("Segoe UI", 16, "bold"),
        fg=COLOR_ROBOT,
        bg=COLOR_PANEL_BG,
    )
    title_label.pack(side=tk.LEFT, pady=12)

    subtitle_label = tk.Label(
        header,
        text="Thème 2 • Recherche A* & Recalcul Temps Réel",
        font=("Segoe UI", 10),
        fg=COLOR_TEXT_MUTED,
        bg=COLOR_PANEL_BG,
    )
    subtitle_label.pack(side=tk.RIGHT, pady=15)

    # Main Body Container
    body = tk.Frame(self.root, bg=COLOR_BG_DARK, padx=15, pady=15)
    body.pack(fill=tk.BOTH, expand=True)

    # --- CANVAS (GRILLE) ---
    grid_frame = tk.Frame(body, bg=COLOR_GRID_BORDER, bd=2, relief=tk.FLAT)
    grid_frame.pack(side=tk.LEFT, padx=(0, 15))

    self.canvas = tk.Canvas(
        grid_frame,
        width=COLS * CELL_SIZE,
        height=ROWS * CELL_SIZE,
        bg=COLOR_EMPTY_CELL,
        highlightthickness=0,
    )
    self.canvas.pack()
    self.canvas.bind("<Button-1>", self.on_click)
    self.canvas.bind("<B1-Motion>", self.on_drag)

    # --- PANNEAU DE CONTRÔLE SUR LE CÔTÉ ---
    sidebar = tk.Frame(body, bg=COLOR_PANEL_BG, width=320, padx=15, pady=15)
    sidebar.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    # Mode Édition
    tk.Label(
        sidebar,
        text="MODES D'ÉDITION",
        font=("Segoe UI", 9, "bold"),
        fg=COLOR_TEXT_MUTED,
        bg=COLOR_PANEL_BG,
    ).pack(anchor="w", pady=(0, 5))

    btn_frame = tk.Frame(sidebar, bg=COLOR_PANEL_BG)
    btn_frame.pack(fill=tk.X, pady=(0, 15))

    self.btn_obs = self.create_styled_button(
        btn_frame,
        "🧱 Obstacle",
        command=lambda: self.set_mode("obstacle"),
        active=True,
    )
    self.btn_obs.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

    self.btn_start = self.create_styled_button(
        btn_frame, "🚩 Départ", command=lambda: self.set_mode("start")
    )
    self.btn_start.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

    self.btn_end = self.create_styled_button(
        btn_frame, "🎯 Arrivée", command=lambda: self.set_mode("end")
    )
    self.btn_end.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

    # Actions
    tk.Label(
        sidebar,
        text="SIMULATION & CONTROLE",
        font=("Segoe UI", 9, "bold"),
        fg=COLOR_TEXT_MUTED,
        bg=COLOR_PANEL_BG,
    ).pack(anchor="w", pady=(5, 5))

    btn_calc = tk.Button(
        sidebar,
        text="⚡ Calculer Itinéraire (A*)",
        font=("Segoe UI", 10, "bold"),
        bg=COLOR_START,
        fg="#11111B",
        activebackground="#89DCEB",
        relief=tk.FLAT,
        cursor="hand2",
        command=self.calculate_path,
    )
    btn_calc.pack(fill=tk.X, pady=4, ipady=6)

    self.btn_move = tk.Button(
        sidebar,
        text="▶ Lancer l'Animation",
        font=("Segoe UI", 10, "bold"),
        bg=COLOR_ROBOT,
        fg="#11111B",
        activebackground="#74C7EC",
        relief=tk.FLAT,
        cursor="hand2",
        command=self.toggle_robot_movement,
    )
    self.btn_move.pack(fill=tk.X, pady=4, ipady=6)

    # Slider de vitesse
    speed_frame = tk.Frame(sidebar, bg=COLOR_PANEL_BG)
    speed_frame.pack(fill=tk.X, pady=5)
    tk.Label(
        speed_frame,
        text="Vitesse du Robot :",
        font=("Segoe UI", 9),
        fg=COLOR_TEXT,
        bg=COLOR_PANEL_BG,
    ).pack(side=tk.LEFT)

    self.speed_slider = tk.Scale(
        speed_frame,
        from_=50,
        to=500,
        orient=tk.HORIZONTAL,
        bg=COLOR_PANEL_BG,
        fg=COLOR_TEXT,
        highlightthickness=0,
        troughcolor=COLOR_CARD_BG,
        activebackground=COLOR_ROBOT,
        length=140,
        command=self.update_speed,
    )
    self.speed_slider.set(200)
    self.speed_slider.pack(side=tk.RIGHT)

    # Section Métriques & Statistiques
    tk.Label(
        sidebar,
        text="MÉTRIQUES DE PERFORMANCE",
        font=("Segoe UI", 9, "bold"),
        fg=COLOR_TEXT_MUTED,
        bg=COLOR_PANEL_BG,
    ).pack(anchor="w", pady=(15, 5))

    metrics_card = tk.Frame(sidebar, bg=COLOR_CARD_BG, padx=12, pady=12)
    metrics_card.pack(fill=tk.X, pady=5)

    self.lbl_time = tk.Label(
        metrics_card,
        text="⏱️ Temps de calcul : 0.000 ms",
        font=("Segoe UI", 9),
        fg=COLOR_TEXT,
        bg=COLOR_CARD_BG,
        anchor="w",
    )
    self.lbl_time.pack(fill=tk.X, pady=3)

    self.lbl_explored = tk.Label(
        metrics_card,
        text="🔍 Nœuds explorés : 0",
        font=("Segoe UI", 9),
        fg=COLOR_TEXT,
        bg=COLOR_CARD_BG,
        anchor="w",
    )
    self.lbl_explored.pack(fill=tk.X, pady=3)

    self.lbl_length = tk.Label(
        metrics_card,
        text="📏 Longueur du chemin : 0 cases",
        font=("Segoe UI", 9),
        fg=COLOR_TEXT,
        bg=COLOR_CARD_BG,
        anchor="w",
    )
    self.lbl_length.pack(fill=tk.X, pady=3)

    # Réinitialisation
    btn_clear = tk.Button(
        sidebar,
        text="🗑️ Réinitialiser tout",
        font=("Segoe UI", 10, "bold"),
        bg=COLOR_END,
        fg="#11111B",
        activebackground="#E5C890",
        relief=tk.FLAT,
        cursor="hand2",
        command=self.reset_grid,
    )
    btn_clear.pack(fill=tk.X, pady=(15, 0), ipady=6)

  def create_styled_button(self, parent, text, command, active=False):
    """Crée un bouton épuré avec état actif/inactif."""
    bg_color = COLOR_CARD_BG if not active else COLOR_ROBOT
    fg_color = COLOR_TEXT if not active else "#11111B"

    btn = tk.Button(
        parent,
        text=text,
        font=("Segoe UI", 9, "bold"),
        bg=bg_color,
        fg=fg_color,
        relief=tk.FLAT,
        cursor="hand2",
        command=command,
    )
    return btn

  def update_speed(self, val):
    # Inverser la valeur : plus la valeur du slider est petite, plus c'est rapide
    self.speed_ms = 550 - int(val)

  def set_mode(self, mode):
    self.mode = mode
    # Mise à jour visuelle des boutons de mode
    self.btn_obs.config(
        bg=COLOR_ROBOT if mode == "obstacle" else COLOR_CARD_BG,
        fg="#11111B" if mode == "obstacle" else COLOR_TEXT,
    )
    self.btn_start.config(
        bg=COLOR_ROBOT if mode == "start" else COLOR_CARD_BG,
        fg="#11111B" if mode == "start" else COLOR_TEXT,
    )
    self.btn_end.config(
        bg=COLOR_ROBOT if mode == "end" else COLOR_CARD_BG,
        fg="#11111B" if mode == "end" else COLOR_TEXT,
    )

  def draw_grid(self):
    """Dessine la grille avec symboles et couleurs néons."""
    self.canvas.delete("all")
    for r in range(ROWS):
      for c in range(COLS):
        color = COLOR_EMPTY_CELL
        val = self.grid[r][c]
        text_symbol = ""

        if val == OBSTACLE:
          color = COLOR_OBSTACLE
        elif val == START:
          color = COLOR_START
          text_symbol = "🚩"
        elif val == END:
          color = COLOR_END
          text_symbol = "🎯"
        elif val == PATH:
          color = COLOR_PATH
        elif val == ROBOT:
          color = COLOR_ROBOT
          text_symbol = "🤖"

        x1, y1 = c * CELL_SIZE, r * CELL_SIZE
        x2, y2 = x1 + CELL_SIZE, y1 + CELL_SIZE

        # Rectangle de cellule
        self.canvas.create_rectangle(
            x1, y1, x2, y2, fill=color, outline=COLOR_GRID_BORDER, width=1
        )

        # Symbole au centre si présent
        if text_symbol:
          self.canvas.create_text(
              x1 + CELL_SIZE // 2,
              y1 + CELL_SIZE // 2,
              text=text_symbol,
              font=("Segoe UI", 12),
          )

  def get_cell_from_coord(self, event):
    c = event.x // CELL_SIZE
    r = event.y // CELL_SIZE
    if 0 <= r < ROWS and 0 <= c < COLS:
      return r, c
    return None

  def on_click(self, event):
    cell = self.get_cell_from_coord(event)
    if cell:
      self.modify_cell(cell)

  def on_drag(self, event):
    cell = self.get_cell_from_coord(event)
    if cell and self.mode == "obstacle":
      self.modify_cell(cell)

  def modify_cell(self, cell):
    r, c = cell
    if self.mode == "obstacle":
      if (
          (r, c) != self.start
          and (r, c) != self.end
          and (r, c) != self.robot_pos
      ):
        self.grid[r][c] = OBSTACLE if self.grid[r][c] != OBSTACLE else EMPTY

        # Temps réel : Recalcul dynamique si un obstacle est posé sur le chemin
        if self.is_moving and (r, c) in self.current_path:
          self.recalculate_dynamic_path()

    elif self.mode == "start":
      if self.grid[r][c] != END and not self.is_moving:
        old_r, old_c = self.start
        self.grid[old_r][old_c] = EMPTY
        self.start = (r, c)
        self.robot_pos = (r, c)
        self.grid[r][c] = START
    elif self.mode == "end":
      if self.grid[r][c] != START and not self.is_moving:
        old_r, old_c = self.end
        self.grid[old_r][old_c] = EMPTY
        self.end = (r, c)
        self.grid[r][c] = END

    self.draw_grid()

  def heuristic(self, a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

  def run_astar(self, start_node, end_node):
    start_time = time.perf_counter()
    explored_count = 0

    open_set = []
    heapq.heappush(open_set, (0, start_node))
    came_from = {}
    g_score = {start_node: 0}
    f_score = {start_node: self.heuristic(start_node, end_node)}

    while open_set:
      current = heapq.heappop(open_set)[1]
      explored_count += 1

      if current == end_node:
        path = []
        while current in came_from:
          path.append(current)
          current = came_from[current]
        path.reverse()
        elapsed_time = (time.perf_counter() - start_time) * 1000
        return path, elapsed_time, explored_count

      r, c = current
      neighbors = [(r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)]
      for nr, nc in neighbors:
        if 0 <= nr < ROWS and 0 <= nc < COLS:
          if self.grid[nr][nc] == OBSTACLE:
            continue
          tentative_g = g_score[current] + 1
          if tentative_g < g_score.get((nr, nc), float("inf")):
            came_from[(nr, nc)] = current
            g_score[(nr, nc)] = tentative_g
            f_score[(nr, nc)] = tentative_g + self.heuristic(
                (nr, nc), end_node
            )
            if (nr, nc) not in [i[1] for i in open_set]:
              heapq.heappush(open_set, (f_score[(nr, nc)], (nr, nc)))

    elapsed_time = (time.perf_counter() - start_time) * 1000
    return None, elapsed_time, explored_count

  def calculate_path(self):
    for r in range(ROWS):
      for c in range(COLS):
        if self.grid[r][c] == PATH:
          self.grid[r][c] = EMPTY

    path, elapsed_time, explored = self.run_astar(self.robot_pos, self.end)
    self.calc_time = elapsed_time
    self.explored_nodes = explored

    if path:
      self.current_path = path
      self.path_length = len(path)
      for r, c in path:
        if (r, c) != self.end and (r, c) != self.robot_pos:
          self.grid[r][c] = PATH
    else:
      self.path_length = 0

    self.update_metrics_display()
    self.draw_grid()

  def update_metrics_display(self):
    self.lbl_time.config(text=f"⏱️ Temps de calcul : {self.calc_time:.3f} ms")
    self.lbl_explored.config(text=f"🔍 Nœuds explorés : {self.explored_nodes}")
    self.lbl_length.config(
        text=f"📏 Longueur du chemin : {self.path_length} cases"
    )

  def toggle_robot_movement(self):
    if not self.is_moving:
      if not self.current_path:
        path, elapsed, explored = self.run_astar(self.robot_pos, self.end)
        if not path:
          return
        self.current_path = path
        self.calc_time = elapsed
        self.explored_nodes = explored
        self.path_length = len(path)
        self.update_metrics_display()

      self.is_moving = True
      self.btn_move.config(text="⏹ Arrêter Robot", bg="#FAB387")
      self.move_robot_step()
    else:
      self.stop_robot()

  def stop_robot(self):
    self.is_moving = False
    if self.animation_id:
      self.root.after_cancel(self.animation_id)
      self.animation_id = None
    self.btn_move.config(text="▶ Lancer l'Animation", bg=COLOR_ROBOT)

  def move_robot_step(self):
    if not self.is_moving:
      return

    if self.robot_pos == self.end:
      self.stop_robot()
      return

    if not self.current_path:
      path, elapsed, explored = self.run_astar(self.robot_pos, self.end)
      if path:
        self.current_path = path
        self.calc_time = elapsed
        self.explored_nodes = explored
        self.path_length = len(path)
        self.update_metrics_display()
      else:
        self.stop_robot()
        return

    next_step = self.current_path.pop(0)

    old_r, old_c = self.robot_pos
    if (old_r, old_c) != self.start:
      self.grid[old_r][old_c] = EMPTY

    self.robot_pos = next_step
    if self.robot_pos != self.end:
      self.grid[self.robot_pos[0]][self.robot_pos[1]] = ROBOT

    self.draw_grid()
    self.animation_id = self.root.after(self.speed_ms, self.move_robot_step)

  def recalculate_dynamic_path(self):
    path, elapsed, explored = self.run_astar(self.robot_pos, self.end)
    self.calc_time = elapsed
    self.explored_nodes = explored

    if path:
      self.current_path = path
      self.path_length = len(path)
      for r in range(ROWS):
        for c in range(COLS):
          if self.grid[r][c] == PATH:
            self.grid[r][c] = EMPTY
      for r, c in path:
        if (r, c) != self.end and (r, c) != self.robot_pos:
          self.grid[r][c] = PATH
      self.draw_grid()
    else:
      self.path_length = 0

    self.update_metrics_display()

  def reset_grid(self):
    self.stop_robot()
    self.grid = [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]
    self.start = (2, 2)
    self.end = (17, 17)
    self.robot_pos = self.start
    self.current_path = []
    self.calc_time = 0.0
    self.explored_nodes = 0
    self.path_length = 0
    self.update_metrics_display()
    self.grid[self.start[0]][self.start[1]] = START
    self.grid[self.end[0]][self.end[1]] = END
    self.draw_grid()


if __name__ == "__main__":
  root = tk.Tk()
  app = ModernPathfindingUI(root)
  root.mainloop()