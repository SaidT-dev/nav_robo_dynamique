"""Point d'entrée de l'application.

Lancement : python3 main.py
"""

import tkinter as tk

from ui import ModernPathfindingUI


def main():
    root = tk.Tk()
    app = ModernPathfindingUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
