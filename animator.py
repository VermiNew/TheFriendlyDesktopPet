"""
animator.py — animation frame management with crossfade transitions.

Supports two asset formats per state (PNG takes priority):
  1. PNG sequence:       assets/<state>/   (sorted alphabetically)  ← preferred
  2. A single GIF file:  assets/<state>.gif                         ← fallback

If neither is found, a simple coloured-circle placeholder is generated.

Crossfade
---------
When changing state, the Animator blends the last displayed frame with the
first frame of the new state over CROSSFADE_FRAMES ticks using Image.blend.
This gives a smooth visual transition regardless of how different the states look.
"""

from pathlib import Path
from PIL import Image, ImageSequence, ImageDraw

import config


# ---------------------------------------------------------------------------
# Asset loading
# ---------------------------------------------------------------------------

def _make_placeholder(n: int = 6) -> list[Image.Image]:
    """Generates a simple bouncing-dot placeholder animation."""
    frames = []
    sz = config.WINDOW_SIZE
    for i in range(n):
        img = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        m = 18
        bob = int(5 * abs((i / (n - 1)) * 2 - 1))
        d.ellipse(
            [m, m + bob, sz - m, sz - m + bob],
            fill=(255, 107, 107, 210),
        )
        frames.append(img)
    return frames


def _load_gif(path: Path) -> list[Image.Image]:
    sz = (config.WINDOW_SIZE, config.WINDOW_SIZE)
    gif = Image.open(path)
    frames: list[Image.Image] = []
    try:
        for f in ImageSequence.Iterator(gif):
            frames.append(
                f.copy().convert("RGBA").resize(sz, Image.LANCZOS)
            )
    except EOFError:
        pass
    return frames or _make_placeholder()


def _load_folder(path: Path) -> list[Image.Image] | None:
    """Load sorted PNGs from a folder. Returns None if the folder is empty."""
    sz = (config.WINDOW_SIZE, config.WINDOW_SIZE)
    pngs = sorted(path.glob("*.png"))
    if not pngs:
        return None
    return [
        Image.open(p).convert("RGBA").resize(sz, Image.LANCZOS)
        for p in pngs
    ]


def load_frames(source: Path) -> list[Image.Image]:
    """
    Load frames for a state.  Priority:
      1. PNG folder  (assets/<state>/)       — preferred
      2. GIF file    (assets/<state>.gif)    — fallback
      3. Placeholder — if neither exists
    """
    # 1. PNG folder
    if source.is_dir():
        frames = _load_folder(source)
        if frames is not None:
            return frames

    # 2. GIF fallback (inferred from folder path sibling)
    gif = source.parent / f"{source.name}.gif"
    if gif.is_file():
        return _load_gif(gif)

    return _make_placeholder()


# ---------------------------------------------------------------------------
# Animator
# ---------------------------------------------------------------------------

class Animator:
    """
    Manages multi-state animation playback with crossfade transitions.

    Usage
    -----
    Call set_state(name) to switch states.
    Call next_frame() every tick — returns the PIL.Image to display.
    Check finished_loop to detect when a one-shot animation has completed.
    """

    STATES = ("idle", "walk", "fall", "land", "climb", "sit", "click")

    def __init__(self, assets_root: str | Path = "assets"):
        root = Path(assets_root)
        self._frames: dict[str, list[Image.Image]] = {}

        for state in self.STATES:
            folder = root / state
            self._frames[state] = load_frames(folder)

        self._state: str = "idle"
        self._idx:   int = 0

        # last displayed PIL image (used as crossfade source)
        self._last: Image.Image = self._frames["idle"][0]

        # crossfade buffer
        self._fade: list[Image.Image] = []
        self._fade_pos: int = 0

        # loop tracking (for one-shot states)
        self._looped: bool = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_state(self, state: str) -> None:
        """Switch to a new state, triggering a crossfade if the state changed."""
        if state == self._state:
            return
        dst = self._frames[state][0]
        n   = config.CROSSFADE_FRAMES
        self._fade = [
            Image.blend(self._last, dst, (i + 1) / (n + 1))
            for i in range(n)
        ]
        self._fade_pos = 0
        self._state  = state
        self._idx    = 0
        self._looped = False

    def next_frame(self) -> Image.Image:
        """Advance by one tick and return the frame to display."""
        # Drain crossfade buffer first
        if self._fade:
            img = self._fade[self._fade_pos]
            self._fade_pos += 1
            if self._fade_pos >= len(self._fade):
                self._fade     = []
                self._fade_pos = 0
            self._last = img
            return img

        # Normal playback
        frames = self._frames[self._state]
        img    = frames[self._idx]

        prev       = self._idx
        self._idx  = (self._idx + 1) % len(frames)
        if self._idx == 0 and prev != 0:
            self._looped = True

        self._last = img
        return img

    @property
    def finished_loop(self) -> bool:
        """
        True once the current state animation has completed at least one
        full loop (and no crossfade is in progress).
        """
        return self._looped and not self._fade
