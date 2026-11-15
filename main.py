"""Point d'entrée de l'application.

Lancement : python3 main.py
"""

import tkinter as tk

from ui import ModernPathfindingUI


def main():
    """Crée la fenêtre Tk, lance l'application et sa boucle d'événements."""
    root = tk.Tk()
    app = ModernPathfindingUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
