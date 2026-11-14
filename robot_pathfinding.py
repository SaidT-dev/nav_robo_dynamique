"""Ancien point d'entrée, conservé jusqu'à la création de main.py.

L'interface est désormais dans `ui.py`.
"""

import tkinter as tk

from ui import ModernPathfindingUI

if __name__ == "__main__":
    root = tk.Tk()
    app = ModernPathfindingUI(root)
    root.mainloop()
