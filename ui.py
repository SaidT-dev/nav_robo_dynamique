"""Interface Tk : fenêtre, canvas, boutons, événements, dessin, animation."""

import random
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
from tkinter import font as tkfont
from tkinter import ttk

from algorithms import DEFAULT_ALGORITHM, runner_for
from config import (
        COLOR_BG_DARK,
        COLOR_CARD_BG,
        COLOR_EMPTY_CELL,
        COLOR_END,
        COLOR_EXPLORED,
        COLOR_GRID_BORDER,
        COLOR_OBSTACLE,
        COLOR_PANEL_BG,
        COLOR_PATH,
        COLOR_ROBOT,
        COLOR_START,
        COLOR_TEXT,
        COLOR_TEXT_MUTED,
        COLS,
        DEFAULT_MODE,
        DEFAULT_OBSTACLE_SIZE,
        DEFAULT_SPEED_MS,
        DEFAULT_SPEED_SLIDER,
        EMPTY,
        END,
        MAX_OBSTACLE_SIZE,
        END_CELL,
        MIN_WINDOW_HEIGHT,
        MIN_WINDOW_WIDTH,
        OBSTACLE,
        PATH,
        RANDOM_OBSTACLE_DENSITY,
        RANDOM_OBSTACLE_RATE,
        RANDOM_OBSTACLE_SEED,
        RANDOM_TICK_MS,
        ROBOT,
        ROWS,
        SIDEBAR_WIDTH,
        START,
        START_CELL,
        TIME_LIMIT_MS,
        fit_cells,
        pixel_to_cell,
        symbols_visible,
)
from model import create_grid
from scenario import (
        ScenarioError,
        grid_from_scenario,
        load_scenario,
        obstacles_from_grid,
        save_scenario,
)
from simulation import (
        at_destination,
        block_cells,
        destination_message,
        freed_cells_need_replan,
        limit_status,
        next_free_step,
        no_path_message,
        path_distance,
        path_matches,
        path_pixels,
        random_obstacle_changes,
        random_obstacle_field,
        refreshed_path,
        repair_status_message,
        search_with_retry,
        timeout_message,
)

# Chrome de la fenêtre : en-tête (pixels) et attente avant reconstruction.
CHROME_HEIGHT = 190
RESIZE_DEBOUNCE_MS = 150

# Dossier proposé par les boîtes de dialogue de scénarios (F-026).
SCENARIO_DIR = Path(__file__).resolve().parent / "scenarios"

# Polices disponibles sous Fedora ; la première sert de repli minimal (F-019).
FONT_CANDIDATES = ("DejaVu Sans", "Noto Sans", "Liberation Sans", "helvetica")


def pick_font_family(root):
    """Première police installée parmi les candidates, sinon `helvetica`."""
    available = set(tkfont.families(root))
    for name in FONT_CANDIDATES:
        if name in available:
            return name
    return FONT_CANDIDATES[-1]


def cell_style(value):
    """Couleur de fond et symbole d'une case selon son état."""
    if value == OBSTACLE:
        return COLOR_OBSTACLE, ""
    if value == START:
        return COLOR_START, "▶"
    if value == END:
        return COLOR_END, "◎"
    if value == PATH:
        return COLOR_EMPTY_CELL, ""  # le chemin est porté par la ligne (F-001)
    if value == ROBOT:
        return COLOR_ROBOT, "●"
    return COLOR_EMPTY_CELL, ""


class ModernPathfindingUI:

    def __init__(self, root):
        """Fenêtre principale : état du robot, du chemin et des contrôles."""
        self.root = root
        self.root.title(
                "Robot Pathfinding AI - Control Center | Master 1 ASR/GL"
        )
        self.root.geometry("1020x700")
        self.root.config(bg=COLOR_BG_DARK)
        self.root.resizable(True, True)
        self.root.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)

        # Police choisie une fois, avec repli si la première est absente (F-019).
        self.font_family = pick_font_family(self.root)

        # F-029 : géométrie initiale estimée depuis l'écran ; elle est recalculée
        # sur chaque <Configure> du canvas (taille entière + marges de centrage).
        self.cell_size = fit_cells(
                max(200, self.root.winfo_screenwidth() - SIDEBAR_WIDTH),
                max(200, self.root.winfo_screenheight() - CHROME_HEIGHT),
                ROWS,
                COLS,
        )[0]
        self.offset_x = 0
        self.offset_y = 0
        self._resize_job = None
        self._pending_canvas_size = None
        self.rebuild_ms = 0.0

        # Grille de données
        self.grid = create_grid()
        self.start = START_CELL
        self.end = END_CELL
        self.robot_pos = self.start

        self.grid[self.start[0]][self.start[1]] = ROBOT
        self.grid[self.end[0]][self.end[1]] = END

        self.mode = DEFAULT_MODE
        # F-035 : taille des carrés d'obstacles (clic et aléatoire) ; au clic,
        # on retient si l'on pose ou efface, pour que le glisser reste cohérent.
        self.obstacle_size = DEFAULT_OBSTACLE_SIZE
        self.paint_value = None
        self.current_path = []
        self.is_moving = False
        self.animation_id = None
        self.speed_ms = DEFAULT_SPEED_MS  # Vitesse initiale du robot
        self.time_limit_ms = TIME_LIMIT_MS  # Borne de calcul A* (F-003)
        self.timed_out = False

        # Algorithme courant (F-015) : Anytime par défaut, choix dans le panneau.
        self.algorithm = DEFAULT_ALGORITHM
        # LOT 17 : réparation locale activée par défaut (stratégie hybride B+A).
        self.repair_enabled = tk.BooleanVar(value=True)
        self.repair_stats = {}

        # Obstacles aléatoires (F-006) : graine connue, donc démo reproductible.
        self.random_enabled = tk.BooleanVar(value=False)
        # F-037 : cases développées par le dernier calcul, coloriées sur demande.
        self.show_explored = tk.BooleanVar(value=False)
        self.explored_cells = set()
        self.random_seed_var = tk.StringVar(value=str(RANDOM_OBSTACLE_SEED))
        self.random_rate = RANDOM_OBSTACLE_RATE
        self.random_rng = random.Random(RANDOM_OBSTACLE_SEED)
        self.random_tick_id = None

        # Métriques
        self.calc_time = 0.0
        self.explored_nodes = 0
        self.path_length = 0
        self.geometric_length = 0.0
        self.callback_latency = 0.0

        self.setup_ui()
        self.build_canvas()

    def setup_ui(self):
        """Construit l'interface graphique style Dashboard moderne."""
        # En-tête / Header
        header = tk.Frame(self.root, bg=COLOR_PANEL_BG, height=60, padx=20)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        title_label = tk.Label(
                header,
                text="NAVIGATION INTELLIGENTE D'UN ROBOT",
                font=(self.font_family, 16, "bold"),
                fg=COLOR_ROBOT,
                bg=COLOR_PANEL_BG,
        )
        title_label.pack(side=tk.LEFT, pady=12)

        subtitle_label = tk.Label(
                header,
                text="Thème 2 • Recherche A* & Recalcul Temps Réel",
                font=(self.font_family, 10),
                fg=COLOR_TEXT_MUTED,
                bg=COLOR_PANEL_BG,
        )
        subtitle_label.pack(side=tk.RIGHT, pady=15)

        # Main Body Container
        body = tk.Frame(self.root, bg=COLOR_BG_DARK, padx=15, pady=15)
        body.pack(fill=tk.BOTH, expand=True)

        # --- ZONE DE GRILLE : occupe tout l'espace restant (F-029) ---
        self.grid_frame = tk.Frame(body, bg=COLOR_GRID_BORDER, bd=2, relief=tk.FLAT)
        self.grid_frame.pack(
                side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 15)
        )

        self.canvas = tk.Canvas(
                self.grid_frame,
                bg=COLOR_EMPTY_CELL,
                highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<Configure>", self.on_canvas_configure)

        # --- PANNEAU FIXE, DÉFILEMENT VERTICAL SI BESOIN (F-029) ---
        sidebar_outer = tk.Frame(body, bg=COLOR_PANEL_BG, width=SIDEBAR_WIDTH)
        sidebar_outer.pack(side=tk.RIGHT, fill=tk.Y)
        sidebar_outer.pack_propagate(False)

        self.sidebar_canvas = tk.Canvas(
                sidebar_outer,
                bg=COLOR_PANEL_BG,
                highlightthickness=0,
                width=SIDEBAR_WIDTH,
        )
        sidebar_scroll = ttk.Scrollbar(
                sidebar_outer,
                orient=tk.VERTICAL,
                command=self.sidebar_canvas.yview,
        )
        sidebar_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.sidebar_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set)

        sidebar = tk.Frame(
                self.sidebar_canvas, bg=COLOR_PANEL_BG, padx=10, pady=10
        )
        sidebar_id = self.sidebar_canvas.create_window(
                (0, 0), window=sidebar, anchor="nw"
        )
        sidebar.bind(
                "<Configure>",
                lambda _event: self.sidebar_canvas.configure(
                        scrollregion=self.sidebar_canvas.bbox("all")
                ),
        )
        self.sidebar_canvas.bind(
                "<Configure>",
                lambda event: self.sidebar_canvas.itemconfig(
                        sidebar_id, width=event.width
                ),
        )

        # Mode Édition
        tk.Label(
                sidebar,
                text="MODES D'ÉDITION",
                font=(self.font_family, 9, "bold"),
                fg=COLOR_TEXT_MUTED,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w", pady=(0, 5))

        btn_frame = tk.Frame(sidebar, bg=COLOR_PANEL_BG)
        btn_frame.pack(fill=tk.X, pady=(0, 15))

        self.btn_obs = self.create_styled_button(
                btn_frame,
                "■ Obstacle",
                command=lambda: self.set_mode("obstacle"),
                active=True,
        )
        # Trois colonnes égales : les trois modes restent visibles (F-035).
        btn_frame.columnconfigure((0, 1, 2), weight=1, uniform="mode")
        self.btn_obs.grid(row=0, column=0, sticky="ew", padx=2)

        self.btn_start = self.create_styled_button(
                btn_frame, "▶ Départ", command=lambda: self.set_mode("start")
        )
        self.btn_start.grid(row=0, column=1, sticky="ew", padx=2)

        self.btn_end = self.create_styled_button(
                btn_frame, "◎ Arrivée", command=lambda: self.set_mode("end")
        )
        self.btn_end.grid(row=0, column=2, sticky="ew", padx=2)

        # Taille des obstacles (F-035) : carré posé par un clic ou par l'aléatoire.
        tk.Label(
                sidebar,
                text="Taille des obstacles (cases) :",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w")
        self.size_slider = tk.Scale(
                sidebar,
                from_=1,
                to=MAX_OBSTACLE_SIZE,
                orient=tk.HORIZONTAL,
                bg=COLOR_PANEL_BG,
                fg=COLOR_TEXT,
                highlightthickness=0,
                troughcolor=COLOR_CARD_BG,
                activebackground=COLOR_ROBOT,
                length=90,
                command=self.update_obstacle_size,
        )
        self.size_slider.set(DEFAULT_OBSTACLE_SIZE)
        self.size_slider.pack(fill=tk.X, pady=(0, 10))

        # Actions
        tk.Label(
                sidebar,
                text="SIMULATION & CONTROLE",
                font=(self.font_family, 9, "bold"),
                fg=COLOR_TEXT_MUTED,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w", pady=(5, 5))

        # Choix de l'algorithme (F-015) : utilisé par le calcul et les recalculs.
        algo_frame = tk.Frame(sidebar, bg=COLOR_PANEL_BG)
        algo_frame.pack(fill=tk.X, pady=(0, 5))
        tk.Label(
                algo_frame,
                text="Algorithme :",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w")
        self.algorithm_var = tk.StringVar(value=self.algorithm)
        self.algo_combo = ttk.Combobox(
                algo_frame,
                textvariable=self.algorithm_var,
                # Seul Anytime est proposé : l'équipe travaille avec cet algorithme.
                values=[DEFAULT_ALGORITHM],
                state="readonly",
                width=10,
        )
        self.algo_combo.pack(fill=tk.X, pady=(2, 0))
        self.algo_combo.bind("<<ComboboxSelected>>", self.on_algorithm_change)

        btn_calc = tk.Button(
                sidebar,
                text=f"Calculer l'itinéraire ({self.algorithm})",
                font=(self.font_family, 10, "bold"),
                bg=COLOR_START,
                fg="#11111B",
                activebackground="#89DCEB",
                relief=tk.FLAT,
                cursor="hand2",
                command=self.calculate_path,
        )
        self.btn_calc = btn_calc
        btn_calc.pack(fill=tk.X, pady=4, ipady=6)

        self.btn_move = tk.Button(
                sidebar,
                text="▶ Lancer l'Animation",
                font=(self.font_family, 10, "bold"),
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
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w")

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
        self.speed_slider.set(DEFAULT_SPEED_SLIDER)
        self.speed_slider.pack(fill=tk.X)

        # Limite de calcul A* (F-003), modifiable à tout moment.
        limit_frame = tk.Frame(sidebar, bg=COLOR_PANEL_BG)
        limit_frame.pack(fill=tk.X, pady=5)
        tk.Label(
                limit_frame,
                text="Limite de calcul (ms) :",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w")

        self.limit_slider = tk.Scale(
                limit_frame,
                from_=0,
                to=1000,
                orient=tk.HORIZONTAL,
                bg=COLOR_PANEL_BG,
                fg=COLOR_TEXT,
                highlightthickness=0,
                troughcolor=COLOR_CARD_BG,
                activebackground=COLOR_ROBOT,
                length=140,
                command=self.update_time_limit,
        )
        self.limit_slider.set(TIME_LIMIT_MS)
        self.limit_slider.pack(fill=tk.X)

        # LOT 17 : réparation locale des chemins bloqués, sinon repli global.
        tk.Checkbutton(
                sidebar,
                text="Réparation locale",
                variable=self.repair_enabled,
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
                selectcolor=COLOR_CARD_BG,
                activebackground=COLOR_PANEL_BG,
                activeforeground=COLOR_TEXT,
                anchor="w",
        ).pack(fill=tk.X, pady=(5, 0))

        # Coloriage des cases explorées (F-037) : compare les algorithmes à l'œil.
        tk.Checkbutton(
                sidebar,
                text="Colorier les cases explorées",
                variable=self.show_explored,
                command=self.toggle_show_explored,
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
                selectcolor=COLOR_CARD_BG,
                activebackground=COLOR_PANEL_BG,
                activeforeground=COLOR_TEXT,
                anchor="w",
        ).pack(fill=tk.X, pady=(5, 0))

        # Obstacles aléatoires (F-006) : cadence indépendante, graine reproductible.
        random_frame = tk.Frame(sidebar, bg=COLOR_PANEL_BG)
        random_frame.pack(fill=tk.X, pady=(5, 0))

        self.chk_random = tk.Checkbutton(
                random_frame,
                text="Obstacles aléatoires",
                variable=self.random_enabled,
                command=self.toggle_random_obstacles,
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
                selectcolor=COLOR_CARD_BG,
                activebackground=COLOR_PANEL_BG,
                activeforeground=COLOR_TEXT,
                anchor="w",
        )
        self.chk_random.pack(fill=tk.X)

        rate_frame = tk.Frame(random_frame, bg=COLOR_PANEL_BG)
        rate_frame.pack(fill=tk.X)
        tk.Label(
                rate_frame,
                text="Cases modifiées / tick :",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w")

        self.rate_slider = tk.Scale(
                rate_frame,
                from_=0,
                to=10,
                orient=tk.HORIZONTAL,
                bg=COLOR_PANEL_BG,
                fg=COLOR_TEXT,
                highlightthickness=0,
                troughcolor=COLOR_CARD_BG,
                activebackground=COLOR_ROBOT,
                length=90,
                command=self.update_random_rate,
        )
        self.rate_slider.set(RANDOM_OBSTACLE_RATE)
        self.rate_slider.pack(fill=tk.X)

        seed_frame = tk.Frame(random_frame, bg=COLOR_PANEL_BG)
        seed_frame.pack(fill=tk.X)
        tk.Label(
                seed_frame,
                text="Graine :",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_PANEL_BG,
        ).pack(side=tk.LEFT)

        self.seed_entry = tk.Entry(
                seed_frame,
                textvariable=self.random_seed_var,
                width=12,
                bg=COLOR_CARD_BG,
                fg=COLOR_TEXT,
                insertbackground=COLOR_TEXT,
                relief=tk.FLAT,
                justify=tk.RIGHT,
        )
        self.seed_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        self.seed_entry.bind("<Return>", lambda _event: self.apply_random_seed())

        tk.Button(
                seed_frame,
                text="↺",
                font=(self.font_family, 9, "bold"),
                bg=COLOR_CARD_BG,
                fg=COLOR_TEXT,
                relief=tk.FLAT,
                cursor="hand2",
                command=self.apply_random_seed,
        ).pack(side=tk.RIGHT, ipadx=4)

        # Scénarios JSON (F-026) : boîte de dialogue standard, format sans Tk.
        tk.Label(
                sidebar,
                text="SCÉNARIOS",
                font=(self.font_family, 9, "bold"),
                fg=COLOR_TEXT_MUTED,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w", pady=(10, 5))

        scenario_frame = tk.Frame(sidebar, bg=COLOR_PANEL_BG)
        scenario_frame.pack(fill=tk.X)
        self.btn_load = self.create_styled_button(
                scenario_frame,
                "Charger…",
                command=self.load_scenario_dialog,
        )
        self.btn_load.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

        self.btn_save = self.create_styled_button(
                scenario_frame,
                "Sauvegarder…",
                command=self.save_scenario_dialog,
        )
        self.btn_save.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)

        # Section Métriques & Statistiques
        tk.Label(
                sidebar,
                text="MÉTRIQUES DE PERFORMANCE",
                font=(self.font_family, 9, "bold"),
                fg=COLOR_TEXT_MUTED,
                bg=COLOR_PANEL_BG,
        ).pack(anchor="w", pady=(15, 5))

        metrics_card = tk.Frame(sidebar, bg=COLOR_CARD_BG, padx=12, pady=12)
        metrics_card.pack(fill=tk.X, pady=5)

        self.lbl_algorithm = tk.Label(
                metrics_card,
                text=f"Algorithme : {self.algorithm}",
                font=(self.font_family, 9, "bold"),
                fg=COLOR_TEXT,
                bg=COLOR_CARD_BG,
                anchor="w",
        )
        self.lbl_algorithm.pack(fill=tk.X, pady=3)

        self.lbl_method = tk.Label(
                metrics_card,
                text="Méthode : -",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_CARD_BG,
                anchor="w",
        )
        self.lbl_method.pack(fill=tk.X, pady=3)

        self.lbl_time = tk.Label(
                metrics_card,
                text="Temps de calcul : 0.000 ms",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_CARD_BG,
                anchor="w",
        )
        self.lbl_time.pack(fill=tk.X, pady=3)

        # F-025 : le temps du calcul seul et la latence du callback complet
        # (calcul + mise à jour de l'affichage) sont deux mesures distinctes.
        self.lbl_latency = tk.Label(
                metrics_card,
                text="Latence callback : 0.000 ms",
                font=(self.font_family, 9),
                fg=COLOR_TEXT_MUTED,
                bg=COLOR_CARD_BG,
                anchor="w",
        )
        self.lbl_latency.pack(fill=tk.X, pady=3)

        # Indicateur F-003 : la dernière recherche a dépassé la limite.
        self.lbl_timeout = tk.Label(
                metrics_card,
                text=" ",
                font=(self.font_family, 9, "bold"),
                fg=COLOR_END,
                bg=COLOR_CARD_BG,
                anchor="w",
        )
        self.lbl_timeout.pack(fill=tk.X, pady=3)

        self.lbl_explored = tk.Label(
                metrics_card,
                text="Nœuds explorés : 0",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_CARD_BG,
                anchor="w",
        )
        self.lbl_explored.pack(fill=tk.X, pady=3)

        self.lbl_length = tk.Label(
                metrics_card,
                text="Longueur du chemin : 0 cases",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_CARD_BG,
                anchor="w",
        )
        self.lbl_length.pack(fill=tk.X, pady=3)

        self.lbl_distance = tk.Label(
                metrics_card,
                text="Distance géométrique : 0.00",
                font=(self.font_family, 9),
                fg=COLOR_TEXT,
                bg=COLOR_CARD_BG,
                anchor="w",
        )
        self.lbl_distance.pack(fill=tk.X, pady=3)

        # Message d'état : aucun chemin trouvé (F-009), sans popup bloquant.
        self.lbl_status = tk.Label(
                sidebar,
                text=" ",
                font=(self.font_family, 9, "bold"),
                fg=COLOR_END,
                bg=COLOR_PANEL_BG,
                anchor="w",
                justify=tk.LEFT,
                wraplength=190,
        )
        self.lbl_status.pack(fill=tk.X, pady=(5, 0))

        # Réinitialisation
        btn_clear = tk.Button(
                sidebar,
                text="Réinitialiser tout",
                font=(self.font_family, 10, "bold"),
                bg=COLOR_END,
                fg="#11111B",
                activebackground="#E5C890",
                relief=tk.FLAT,
                cursor="hand2",
                command=self.reset_grid,
        )
        btn_clear.pack(fill=tk.X, pady=(15, 0), ipady=6)

    def create_styled_button(self, parent, text, command, active=False):
        """Crée un bouton épuré avec état actif/inactif.

        Un `tk.Label` cliquable plutôt qu'un `tk.Button` : sur macOS, le bouton
        natif ignore `bg` (texte clair illisible sur fond blanc) et impose une
        largeur minimale qui faisait sortir « Arrivée » de la barre latérale.
        """
        bg_color = COLOR_CARD_BG if not active else COLOR_ROBOT
        fg_color = COLOR_TEXT if not active else "#11111B"

        btn = tk.Label(
                parent,
                text=text,
                font=(self.font_family, 9, "bold"),
                bg=bg_color,
                fg=fg_color,
                padx=2,
                pady=4,
                cursor="hand2",
        )
        btn.bind("<Button-1>", lambda _event: command())
        return btn

    def _search_runner(self):
        """Algorithme choisi ; si le coloriage est actif, il note ses cases (F-037).

        Le temps mesuré reste celui de la recherche : le dessin se fait après.
        Lors d'une relance (F-034), le dernier essai remplace les précédents.
        """
        runner = runner_for(self.algorithm)
        if not self.show_explored.get():
            return runner

        def recording(grid, start, end, time_limit_ms):
            cells = []
            result = runner(grid, start, end, time_limit_ms, explored_out=cells)
            self._set_explored(cells)
            return result

        return recording

    def _set_explored(self, cells):
        """Remplace les cases coloriées ; ne redessine que celles qui changent."""
        new = set(cells)
        old = self.explored_cells
        self.explored_cells = new
        for r, c in old ^ new:
            self.update_cell(r, c)

    def toggle_show_explored(self):
        """Case décochée : efface le coloriage. Cochée : visible au prochain calcul."""
        if not self.show_explored.get():
            self._set_explored([])

    def update_obstacle_size(self, val):
        """Curseur « taille des obstacles » : lu au prochain clic ou tick (F-035)."""
        self.obstacle_size = max(1, int(float(val)))

    def update_speed(self, val):
        """Curseur de vitesse : pause = 550 − valeur (droite = plus lent)."""
        # Inverser la valeur : plus la valeur du slider est petite, plus c'est rapide
        self.speed_ms = 550 - int(val)

    def update_time_limit(self, val):
        """Curseur « limite de calcul » : lue au prochain appel d'A*."""
        self.time_limit_ms = max(0, int(float(val)))

    def on_algorithm_change(self, _event=None):
        """Change l'algorithme des prochains calculs et recalculs (F-015)."""
        self.algorithm = self.algorithm_var.get()
        self.lbl_algorithm.config(text=f"Algorithme : {self.algorithm}")
        self.btn_calc.config(
                text=f"Calculer l'itinéraire ({self.algorithm})"
        )

    def update_random_rate(self, val):
        """Cases modifiées par tick d'obstacles aléatoires (0 = arrêt des tirages)."""
        self.random_rate = max(0, int(float(val)))

    def apply_random_seed(self):
        """Relit la graine et repart du début de la suite (démo reproductible)."""
        try:
            seed = int(self.random_seed_var.get())
        except ValueError:
            seed = RANDOM_OBSTACLE_SEED
            self.random_seed_var.set(str(seed))
        self.random_rng = random.Random(seed)

    def apply_scenario(self, scenario):
        """Applique un scénario validé à la grille et aux contrôles (F-026).

        Lève `ScenarioError` si le scénario ne peut pas être représenté par cette
        fenêtre (dimensions ou limite hors des curseurs) : l'appelant affiche le
        message, la grille courante n'est pas modifiée.
        """
        rows, cols = scenario["rows"], scenario["cols"]
        if rows != ROWS or cols != COLS:
            raise ScenarioError(
                    f"Dimensions {rows}x{cols} incompatibles avec la grille "
                    f"{ROWS}x{COLS} de l'interface"
            )
        limit = scenario["time_limit_ms"]
        if not 0 <= limit <= 1000:
            raise ScenarioError(
                    f"Limite de calcul {limit} ms hors du curseur (0 à 1000 ms)"
            )

        self.stop_robot()
        if self.random_tick_id:
            self.root.after_cancel(self.random_tick_id)
            self.random_tick_id = None

        self.grid = grid_from_scenario(scenario)
        self.explored_cells = set()  # F-037 : coloriage de l'ancienne grille effacé
        self.start = tuple(scenario["start"])
        self.end = tuple(scenario["end"])
        self.robot_pos = self.start
        self.current_path = []
        self.calc_time = 0.0
        self.explored_nodes = 0
        self.path_length = 0
        self.geometric_length = 0.0
        self.callback_latency = 0.0
        self.repair_stats = {}
        self._set_timed_out(False)

        # Seul Anytime est utilisé, quel que soit l'algorithme du scénario.
        self.algorithm_var.set(DEFAULT_ALGORITHM)
        self.on_algorithm_change()
        self.time_limit_ms = limit
        self.limit_slider.set(limit)

        self.random_seed_var.set(str(scenario["seed"]))
        self.random_rng = random.Random(scenario["seed"])
        self.random_enabled.set(scenario["random_obstacles"])

        self.draw_grid()
        self._update_path_line()
        self.lbl_status.config(text=" ")
        self.update_metrics_display()

        # Le champ du scénario contient déjà ses obstacles : on démarre seulement
        # la cadence, sans regénérer le champ initial.
        if self.random_enabled.get():
            self._random_obstacle_tick()

    def load_scenario_dialog(self):
        """Choisit un fichier JSON et l'applique ; toute erreur reste lisible."""
        filename = filedialog.askopenfilename(
                parent=self.root,
                title="Charger un scénario",
                initialdir=str(SCENARIO_DIR),
                filetypes=(("Scénario JSON", "*.json"), ("Tous les fichiers", "*")),
        )
        if not filename:
            return
        try:
            scenario = load_scenario(filename)
            self.apply_scenario(scenario)
        except ScenarioError as exc:
            messagebox.showerror("Scénario invalide", str(exc), parent=self.root)

    def save_scenario_dialog(self):
        """Écrit l'état courant dans un fichier JSON choisi par l'utilisateur."""
        filename = filedialog.asksaveasfilename(
                parent=self.root,
                title="Sauvegarder le scénario",
                initialdir=str(SCENARIO_DIR),
                defaultextension=".json",
                filetypes=(("Scénario JSON", "*.json"), ("Tous les fichiers", "*")),
        )
        if not filename:
            return
        try:
            seed = int(self.random_seed_var.get())
        except ValueError:
            seed = RANDOM_OBSTACLE_SEED
        scenario = {
                "version": 1,
                "rows": ROWS,
                "cols": COLS,
                "obstacles": obstacles_from_grid(self.grid),
                "start": list(self.start),
                "end": list(self.end),
                "seed": seed,
                "algorithm": self.algorithm,
                "time_limit_ms": self.time_limit_ms,
                "random_obstacles": bool(self.random_enabled.get()),
        }
        try:
            save_scenario(filename, scenario)
        except ScenarioError as exc:
            messagebox.showerror("Sauvegarde impossible", str(exc), parent=self.root)

    def toggle_random_obstacles(self):
        """Active ou coupe la cadence indépendante des obstacles aléatoires."""
        if self.random_tick_id:
            self.root.after_cancel(self.random_tick_id)
            self.random_tick_id = None
        if self.random_enabled.get():
            self.apply_random_seed()
            self._seed_random_obstacles()
            self._random_obstacle_tick()

    def _seed_random_obstacles(self):
        """Première activation sur une grille vide : champ aléatoire de 10 %.

        Ne fait rien si des obstacles existent déjà : les dessins manuels sont
        conservés. La graine déjà appliquée rend le champ reproductible.
        """
        if any(OBSTACLE in row for row in self.grid):
            return
        cells = random_obstacle_field(
                self.grid,
                self.robot_pos,
                self.end,
                self.random_rng,
                RANDOM_OBSTACLE_DENSITY,
                self.obstacle_size,
        )
        for cell in cells:
            self._apply_obstacle_change(cell, True)
        self._after_obstacle_change(set(cells), set())

    def _random_obstacle_tick(self):
        """Un tick : libère, décide du raccourci, bloque, puis recalcule si besoin."""
        self.random_tick_id = None
        if not self.random_enabled.get():
            return

        to_block, to_free = random_obstacle_changes(
                self.grid,
                self.robot_pos,
                self.end,
                self.random_rng,
                self.random_rate,
                self.obstacle_size,
        )
        freed = {cell for cell in to_free if self._apply_obstacle_change(cell, False)}
        blocked = {cell for cell in to_block if self._apply_obstacle_change(cell, True)}
        self._after_obstacle_change(blocked, freed)

        self.random_tick_id = self.root.after(
                RANDOM_TICK_MS, self._random_obstacle_tick
        )

    def _apply_obstacle_change(self, cell, blocked):
        """Écrit une case obstacle/libre et met à jour le canvas (une case)."""
        r, c = cell
        if cell in (self.start, self.end, self.robot_pos):
            return False
        value = OBSTACLE if blocked else EMPTY
        if self.grid[r][c] == value:
            return False
        if self.grid[r][c] not in (EMPTY, OBSTACLE, PATH):
            return False
        self.grid[r][c] = value
        self.update_cell(r, c)
        return True

    def _after_obstacle_change(self, blocked_cells, freed_cells):
        """Invalide ou recalcule une seule fois après un lot de changements.

        F-004/F-005 : un obstacle posé sur le chemin l'invalide (à l'arrêt) ou le
        fait recalculer (en marche). F-033 : toute disparition recalcule dès
        qu'un chemin courant existe, pour retrouver le plus court chemin (N3).
        """
        blocked_path = any(cell in self.current_path for cell in blocked_cells)
        freed = freed_cells_need_replan(self.current_path, freed_cells)
        if freed or (blocked_path and self.is_moving):
            self.recalculate_dynamic_path()
        elif blocked_path:
            self._invalidate_path()

    def set_mode(self, mode):
        """Change le mode d'édition (obstacle, départ, arrivée) et ses boutons."""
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

    def build_canvas(self):
        """(Re)crée les items du canvas à la taille et au décalage courants.

        Appelé au démarrage et après un redimensionnement (F-029). Les états
        affichés sont relus depuis `self.grid` par `draw_grid`, donc obstacles,
        départ, arrivée et robot sont conservés ; la ligne est retracée ensuite
        par `_update_path_line`.
        """
        self.canvas.delete("all")
        self.cell_items = {}
        self.cell_texts = {}
        self.view = {}
        show_symbols = symbols_visible(self.cell_size)
        font = (self.font_family, max(6, self.cell_size - 2))
        for r in range(ROWS):
            for c in range(COLS):
                x1 = self.offset_x + c * self.cell_size
                y1 = self.offset_y + r * self.cell_size
                x2, y2 = x1 + self.cell_size, y1 + self.cell_size
                self.cell_items[(r, c)] = self.canvas.create_rectangle(
                        x1, y1, x2, y2,
                        fill=COLOR_EMPTY_CELL, outline=COLOR_GRID_BORDER, width=1,
                )
                if show_symbols:
                    self.cell_texts[(r, c)] = self.canvas.create_text(
                            x1 + self.cell_size // 2,
                            y1 + self.cell_size // 2,
                            text="",
                            font=font,
                    )
        # UNE seule ligne, mise à jour avec coords() à chaque pas (F-001).
        self.path_line = self.canvas.create_line(
                0,
                0,
                0,
                0,
                fill=COLOR_PATH,
                width=max(2, self.cell_size // 2),
                smooth=False,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND,
                state="hidden",
        )
        self.draw_grid()

    def update_cell(self, r, c):
        """Met à jour une seule case, seulement si l'affichage diffère."""
        value = self.grid[r][c]
        # F-037 : une case vide explorée a sa propre couleur ; la clé du cache
        # inclut ce drapeau pour redessiner quand il change.
        explored = value in (EMPTY, PATH) and (r, c) in getattr(
                self, "explored_cells", ()
        )
        key = (value, explored)
        if self.view.get((r, c)) == key:
            return
        color, symbol = cell_style(value)
        if explored:
            color = COLOR_EXPLORED
        self.canvas.itemconfig(self.cell_items[(r, c)], fill=color)
        text_item = self.cell_texts.get((r, c))
        if text_item is not None:
            if not symbols_visible(self.cell_size):
                symbol = ""
            self.canvas.itemconfig(text_item, text=symbol)
            if symbol:
                # Les marqueurs restent au-dessus de la ligne du chemin.
                self.canvas.tag_raise(text_item)
        self.view[(r, c)] = key

    def draw_grid(self):
        """Recalcule l'affichage de toutes les cases (démarrage, reset, resize)."""
        for r in range(ROWS):
            for c in range(COLS):
                self.update_cell(r, c)

    def on_canvas_configure(self, event):
        """Mémorise la zone disponible et diffère la reconstruction (F-029)."""
        if event.width < 2 or event.height < 2:
            return
        self._pending_canvas_size = (event.width, event.height)
        if self._resize_job is not None:
            self.root.after_cancel(self._resize_job)
        self._resize_job = self.root.after(
                RESIZE_DEBOUNCE_MS, self._apply_resize
        )

    def _apply_resize(self):
        """Reconstruit le canvas si la taille de case ou les marges changent."""
        self._resize_job = None
        if self._pending_canvas_size is None:
            return
        width, height = self._pending_canvas_size
        size, offset_x, offset_y = fit_cells(width, height, ROWS, COLS)
        if (size, offset_x, offset_y) == (
                self.cell_size,
                self.offset_x,
                self.offset_y,
        ):
            return
        self.cell_size = size
        self.offset_x = offset_x
        self.offset_y = offset_y
        started = time.perf_counter()
        self.build_canvas()
        self._update_path_line()
        self.rebuild_ms = (time.perf_counter() - started) * 1000

    def get_cell_from_coord(self, event):
        """Case (ligne, colonne) sous la souris, ou None hors de la grille."""
        return pixel_to_cell(
                event.x,
                event.y,
                self.cell_size,
                self.offset_x,
                self.offset_y,
        )

    def on_click(self, event):
        """Clic simple : applique le mode d'édition courant à la case."""
        cell = self.get_cell_from_coord(event)
        if cell:
            # F-035 : le clic décide une fois pour toutes poser ou effacer ;
            # le glisser qui suit applique la même action.
            self.paint_value = self.grid[cell[0]][cell[1]] != OBSTACLE
            self.modify_cell(cell)

    def on_drag(self, event):
        """Glisser : ne dessine que des obstacles, jamais départ ni arrivée."""
        cell = self.get_cell_from_coord(event)
        if cell and self.mode == "obstacle":
            self.modify_cell(cell)

    def modify_cell(self, cell):
        """Applique le mode courant à une case puis met à jour chemin et rendu."""
        r, c = cell
        changed = set()
        if self.mode == "obstacle":
            # F-035 : un carré de `obstacle_size` cases centré sur le clic.
            blocked = getattr(self, "paint_value", None)
            if blocked is None:
                blocked = self.grid[r][c] != OBSTACLE
            size = getattr(self, "obstacle_size", 1)
            cells = block_cells(cell, size, len(self.grid), len(self.grid[0]))
            # _apply_obstacle_change écarte départ, arrivée et robot.
            done = {
                    other
                    for other in cells
                    if self._apply_obstacle_change(other, blocked)
            }
            # Même chemin que les ticks aléatoires : invalidation ou recalcul.
            if done and blocked:
                self._after_obstacle_change(done, set())
            elif done:
                self._after_obstacle_change(set(), done)

        elif self.mode == "start":
            if (
                    (r, c) != self.end
                    and self.grid[r][c] != END
                    and not self.is_moving
            ):
                old_cell = self.start
                old_robot = self.robot_pos
                self.grid[old_cell[0]][old_cell[1]] = EMPTY
                if old_robot != old_cell:
                    self.grid[old_robot[0]][old_robot[1]] = EMPTY
                    changed.add(old_robot)
                if old_robot == self.end:
                    # Le robot quitte l'arrivée : son marqueur doit rester.
                    self.grid[old_robot[0]][old_robot[1]] = END
                self.start = (r, c)
                self.robot_pos = (r, c)
                self.grid[r][c] = ROBOT
                changed.update({old_cell, (r, c)})
                if not path_matches(self.current_path, self.robot_pos, self.end):
                    self._invalidate_path()
        elif self.mode == "end":
            if (r, c) != self.start and not self.is_moving:
                old_cell = self.end
                old_robot = self.robot_pos
                self.grid[old_cell[0]][old_cell[1]] = EMPTY
                self.end = (r, c)
                self.grid[r][c] = END
                if old_robot == old_cell and old_robot != (r, c):
                    # L'arrivée s'éloigne du robot : il redevient visible.
                    self.grid[old_robot[0]][old_robot[1]] = ROBOT
                changed.update({old_cell, (r, c)})
                if not path_matches(self.current_path, self.robot_pos, self.end):
                    self._invalidate_path()

        for cr, cc in changed:
            self.update_cell(cr, cc)

    def _apply_path(self, path):
        """Seul point d'écriture de l'état du chemin (F-017).

        `current_path` est l'unique source de vérité : la grille ne reçoit plus
        de case PATH. La ligne, la longueur et le statut en découlent.
        """
        self.current_path = list(path or [])
        self.path_length = len(self.current_path)
        self.geometric_length = path_distance(
                self.current_path, self.robot_pos
        )
        self._update_path_line()
        self._update_status(self.current_path)

    def _update_path_line(self):
        """Met à jour l'unique ligne du chemin, ou la masque s'il est vide."""
        points = path_pixels(
                self.current_path,
                self.robot_pos,
                self.cell_size,
                self.offset_x,
                self.offset_y,
        )
        if not points:
            self.canvas.itemconfig(self.path_line, state="hidden")
            return
        flat = [value for point in points for value in point]
        self.canvas.coords(self.path_line, *flat)
        self.canvas.itemconfig(self.path_line, state="normal")

    def _update_status(self, path):
        """Arrivée immédiate (F-014) ou « aucun chemin » après un calcul vide."""
        self.lbl_status.config(
                text=destination_message(self.robot_pos, self.end, path) or " "
        )

    def _set_timed_out(self, timed_out):
        """Indicateur « temps dépassé », sans popup bloquant."""
        self.timed_out = timed_out
        self.lbl_timeout.config(text=timeout_message(timed_out) or " ")

    def _set_latency(self, started):
        """Latence du callback complet en ms : calcul + affichage (F-025)."""
        self.callback_latency = (time.perf_counter() - started) * 1000
        self.lbl_latency.config(
                text=f"Latence callback : {self.callback_latency:.3f} ms"
        )

    def _invalidate_path(self):
        """Chemin périmé : current_path vidé, ligne masquée, statut effacé."""
        self.current_path = []
        self.path_length = 0
        self.geometric_length = 0.0
        self._update_path_line()
        self.lbl_status.config(text=" ")
        self._set_timed_out(False)
        self.callback_latency = 0.0
        self.update_metrics_display()

    def calculate_path(self):
        """Calcule le chemin avec l'algorithme courant et met à jour l'affichage."""
        callback_start = time.perf_counter()
        self.repair_stats = {}
        # Départ = arrivée : arrivée immédiate, sans lancer A* (F-014).
        if at_destination(self.robot_pos, self.end):
            self.current_path = []
            self.path_length = 0
            self.geometric_length = 0.0
            self.calc_time = 0.0
            self.explored_nodes = 0
            self._update_path_line()
            self._set_timed_out(False)
            self._update_status([])
            self.update_metrics_display()
            self._set_latency(callback_start)
            return

        path, elapsed_time, explored, timed_out, used_limit = search_with_retry(
                self.grid,
                self.robot_pos,
                self.end,
                self.time_limit_ms,
                self._search_runner(),
        )
        self.calc_time = elapsed_time
        self.explored_nodes = explored

        if path:
            self._apply_path(path)
        else:
            self._invalidate_path()
            if not timed_out:
                self._update_status(path)
        notice = limit_status(
                self.time_limit_ms, used_limit, path, timed_out
        )
        if notice:
            self.lbl_status.config(text=notice)

        self._set_timed_out(timed_out)
        self.update_metrics_display()
        self._set_latency(callback_start)

    def update_metrics_display(self):
        """Réécrit les libellés de métriques depuis l'état courant."""
        self.lbl_algorithm.config(text=f"Algorithme : {self.algorithm}")
        method = self.repair_stats.get("method", "aucune")
        method_text = {
                "local": "réparation locale",
                "global": "recalcul global",
        }.get(method, "-")
        self.lbl_method.config(text=f"Méthode : {method_text}")
        self.lbl_time.config(text=f"Temps de calcul : {self.calc_time:.3f} ms")
        self.lbl_explored.config(text=f"Nœuds explorés : {self.explored_nodes}")
        self.lbl_length.config(
                text=f"Longueur du chemin : {self.path_length} cases"
        )
        self.lbl_distance.config(
                text=f"Distance géométrique : {self.geometric_length:.2f}"
        )
        self.lbl_latency.config(
                text=f"Latence callback : {self.callback_latency:.3f} ms"
        )

    def toggle_robot_movement(self):
        """Démarre l'animation après vérification du chemin, ou l'arrête."""
        callback_start = time.perf_counter()
        if not self.is_moving:
            if at_destination(self.robot_pos, self.end):
                self._update_status([])
                return
            stats = {}
            path, elapsed, explored, timed_out, replanned, used_limit = (
                    refreshed_path(
                            self.grid,
                            self.robot_pos,
                            self.end,
                            self.current_path,
                            self.time_limit_ms,
                            self._search_runner(),
                            repair=self.repair_enabled.get(),
                            stats=stats,
                    )
            )
            notice = limit_status(
                    self.time_limit_ms, used_limit, path, timed_out
            )
            if replanned:
                self.repair_stats = dict(stats)
                if not path:
                    self._invalidate_path()
                    if notice or not timed_out:
                        self._update_status(path)
                    if notice:
                        self.lbl_status.config(text=notice)
                    self._set_timed_out(timed_out)
                    self._set_latency(callback_start)
                    return
                self.calc_time = elapsed
                self.explored_nodes = explored
                self._apply_path(path)
                status = notice or repair_status_message(stats)
                if status:
                    self.lbl_status.config(text=status)
                self.update_metrics_display()
                self._set_timed_out(timed_out)
                self._set_latency(callback_start)

            self.is_moving = True
            self.btn_move.config(text="■ Arrêter Robot", bg="#FAB387")
            self.move_robot_step()
        else:
            self.stop_robot()

    def stop_robot(self):
        """Arrête l'animation, annule le prochain pas et réarme le bouton."""
        self.is_moving = False
        if self.animation_id:
            self.root.after_cancel(self.animation_id)
            self.animation_id = None
        self.btn_move.config(text="▶ Lancer l'Animation", bg=COLOR_ROBOT)

    def move_robot_step(self):
        """Un pas d'animation : rafraîchit le chemin, avance, replanifie."""
        callback_start = time.perf_counter()
        if not self.is_moving:
            return

        if self.robot_pos == self.end:
            self.stop_robot()
            return

        stats = {}
        path, elapsed, explored, timed_out, replanned, used_limit = (
                refreshed_path(
                        self.grid,
                        self.robot_pos,
                        self.end,
                        self.current_path,
                        self.time_limit_ms,
                        self._search_runner(),
                        repair=self.repair_enabled.get(),
                        stats=stats,
                )
        )
        notice = limit_status(
                self.time_limit_ms, used_limit, path, timed_out
        )
        if replanned:
            self.repair_stats = dict(stats)
            if not path:
                self._invalidate_path()
                if notice or not timed_out:
                    self._update_status(path)
                if notice:
                    self.lbl_status.config(text=notice)
                self._set_timed_out(timed_out)
                self._set_latency(callback_start)
                self.stop_robot()
                return
            self.calc_time = elapsed
            self.explored_nodes = explored
            self._apply_path(path)
            status = notice or repair_status_message(stats)
            if status:
                self.lbl_status.config(text=status)
            self.update_metrics_display()
            self._set_timed_out(timed_out)

        next_step = next_free_step(self.grid, self.current_path)
        if next_step is None:
            self._set_latency(callback_start)
            self.stop_robot()
            return
        self.current_path.pop(0)

        old_r, old_c = self.robot_pos
        if (old_r, old_c) == self.start:
            # Le drapeau revient sur la case de départ libérée (F-018).
            self.grid[old_r][old_c] = START
            self.update_cell(old_r, old_c)
        else:
            self.grid[old_r][old_c] = EMPTY
            self.update_cell(old_r, old_c)

        self.robot_pos = next_step
        if self.robot_pos != self.end:
            self.grid[self.robot_pos[0]][self.robot_pos[1]] = ROBOT
            self.update_cell(*self.robot_pos)
        self._update_path_line()

        self._set_latency(callback_start)
        self.animation_id = self.root.after(self.speed_ms, self.move_robot_step)

    def recalculate_dynamic_path(self):
        """Recalcule le chemin après un changement d'obstacle pendant l'animation."""
        callback_start = time.perf_counter()
        stats = {}
        path, elapsed, explored, timed_out, used_limit = search_with_retry(
                self.grid,
                self.robot_pos,
                self.end,
                self.time_limit_ms,
                self._search_runner(),
        )
        stats.update(method="global", explored=explored, expansions=0)
        self.repair_stats = stats
        self.calc_time = elapsed
        self.explored_nodes = explored

        if path:
            self._apply_path(path)
        else:
            self._invalidate_path()
            if not timed_out:
                self._update_status(path)
            self.stop_robot()
        notice = limit_status(
                self.time_limit_ms, used_limit, path, timed_out
        )
        status = notice or (
                repair_status_message(stats) if path else ""
        )
        if status:
            self.lbl_status.config(text=status)

        self._set_timed_out(timed_out)
        self.update_metrics_display()
        self._set_latency(callback_start)

    def reset_grid(self):
        """Réinitialise grille, robot, métriques et contrôles (F-022)."""
        self.stop_robot()
        if self.random_tick_id:
            self.root.after_cancel(self.random_tick_id)
            self.random_tick_id = None
        self.random_enabled.set(False)
        self.repair_enabled.set(True)
        self.repair_stats = {}
        self.apply_random_seed()
        self.grid = create_grid()
        self.explored_cells = set()  # F-037 : plus de coloriage après reset
        self.start = START_CELL
        self.end = END_CELL
        self.robot_pos = self.start
        self.current_path = []
        self.calc_time = 0.0
        self.explored_nodes = 0
        self.path_length = 0
        self.geometric_length = 0.0
        self.callback_latency = 0.0
        self._set_timed_out(False)
        self.update_metrics_display()
        self.grid[self.start[0]][self.start[1]] = ROBOT
        self.grid[self.end[0]][self.end[1]] = END
        self.set_mode(DEFAULT_MODE)
        self.speed_slider.set(DEFAULT_SPEED_SLIDER)
        self.speed_ms = DEFAULT_SPEED_MS
        self.draw_grid()
        self._update_path_line()
        self.lbl_status.config(text=" ")
