import tkinter as tk
import config


class PetWindow(tk.Tk):
    """
    Transparent, borderless, always-on-top window.

    Transparency is achieved by setting the canvas background to white and
    telling Windows to treat that exact colour as transparent.
    Avoid having pure-white pixels in your sprites — use off-white or any
    other colour for highlights.
    """

    def __init__(self):
        super().__init__()

        self.overrideredirect(True)              # remove title bar and borders
        self.wm_attributes("-topmost",          True)
        self.wm_attributes("-transparentcolor", "white")
        self.config(bg="white")

        # Placeholder geometry; Pet will override this immediately
        self.geometry(f"{config.WINDOW_SIZE}x{config.WINDOW_SIZE}+0+0")

        self.canvas = tk.Canvas(
            self,
            width=config.WINDOW_SIZE,
            height=config.WINDOW_SIZE,
            bg="white",
            highlightthickness=0,
        )
        self.canvas.pack()
