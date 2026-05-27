"""
pet.py — the pet's brain.

State machine
─────────────
IDLE   ←→ WALK  ←→ CLIMB → SIT
  ↓          ↓
FALL    ←   FALL
  ↓
LAND → IDLE

CLICK (on press) → FALL (on release)
DRAG  (while dragging)

Behavior scheduler fires every BEHAVIOR_INTERVAL_MS and picks a random
action from {idle, walk left, walk right, sit} weighted toward movement.

Physics
───────
Each tick the pet checks whether it's still grounded and applies gravity
when it isn't.  Walking checks for climbable window edges and attempts
the climb when one is in reach.

Input
─────
Left-click drag  → moves the window; physics resumes on release.
Right-click      → context menu with a Quit option.
"""

import random
import tkinter as tk
from PIL import ImageTk

import config
from states   import State
from animator import Animator
from world    import get_platforms, get_work_area
from physics  import (
    PhysicsState,
    apply_gravity,
    find_platform_below,
    find_climb_target,
)


class Pet:
    def __init__(self, window: tk.Tk, canvas: tk.Canvas):
        self.window = window
        self.canvas = canvas

        self._animator = Animator()
        self._state    = State.IDLE

        # ── Initial position ────────────────────────────────────────────
        _, _, work_right, work_bottom = get_work_area()
        start_x = max(0, work_right  - config.WINDOW_SIZE - 60)
        start_y =        work_bottom - config.WINDOW_SIZE
        self._phys = PhysicsState(x=start_x, y=start_y)

        # ── Walk / climb state ───────────────────────────────────────────
        self._walk_dir:      int       = 1
        self._walk_ticks:    int       = 0
        self._climb_dest_y:  int | None = None   # target y when climbing

        # ── Drag state ───────────────────────────────────────────────────
        self._dragging = False
        self._drag_ox  = 0
        self._drag_oy  = 0

        # ── Canvas image ─────────────────────────────────────────────────
        # Keep reference to PhotoImage to prevent GC
        self._photo: ImageTk.PhotoImage | None = None
        self._img_id = canvas.create_image(
            config.WINDOW_SIZE // 2,
            config.WINDOW_SIZE // 2,
            anchor="center",
        )

        self._bind_events()
        self._apply_position()
        self._schedule_behavior()
        self._tick()

    # ════════════════════════════════════════════════════════════════════
    # Main loop
    # ════════════════════════════════════════════════════════════════════

    def _tick(self):
        self._update()
        self._draw()
        self.window.after(config.TICK_MS, self._tick)

    # ════════════════════════════════════════════════════════════════════
    # Physics / state updates
    # ════════════════════════════════════════════════════════════════════

    def _update(self):
        if self._dragging:
            return

        s = self._state

        if s in (State.CLICK, State.DRAG):
            return

        if s == State.FALL:
            self._update_fall()

        elif s == State.CLIMB:
            self._update_climb()

        elif s == State.WALK:
            self._update_walk()

        elif s in (State.IDLE, State.SIT):
            self._check_grounded()

        # One-shot auto-transitions (check self._state, not the cached s,
        # because _update_fall etc. may have already changed it)
        if self._state == State.LAND and self._animator.finished_loop:
            self._transition(State.IDLE)

        if self._state == State.CLICK and self._animator.finished_loop:
            # click animation finished (e.g. released very quickly)
            self._transition(State.FALL)

    # ── Fall ─────────────────────────────────────────────────────────────

    def _update_fall(self):
        platforms = get_platforms()
        new_phys, landed = apply_gravity(self._phys, platforms)
        self._phys = new_phys
        if landed:
            self._transition(State.LAND)
        self._apply_position()

    # ── Climb ─────────────────────────────────────────────────────────────

    def _update_climb(self):
        if self._climb_dest_y is None:
            self._transition(State.IDLE)
            return

        if self._phys.y > self._climb_dest_y:
            self._phys.y = max(
                self._phys.y - config.CLIMB_SPEED_PX,
                self._climb_dest_y,
            )
            self._apply_position()
        else:
            # Reached the top
            self._climb_dest_y = None
            next_s = State.SIT if random.random() < config.SIT_CHANCE else State.IDLE
            self._transition(next_s)

    # ── Walk ─────────────────────────────────────────────────────────────

    def _update_walk(self):
        platforms = get_platforms()

        # Still on ground?
        if find_platform_below(self._phys.x, self._phys.y, 0, platforms) is None:
            self._transition(State.FALL)
            return

        # Climbable edge ahead?
        target = find_climb_target(
            self._phys.x, self._phys.y, self._walk_dir, platforms
        )
        if target is not None:
            self._climb_dest_y = target.top - config.WINDOW_SIZE
            self._transition(State.CLIMB)
            return

        # Move horizontally
        _, _, work_right, _ = get_work_area()
        new_x = self._phys.x + self._walk_dir * config.WALK_SPEED_PX

        if new_x < 0:
            new_x = 0
            self._walk_dir = 1
        elif new_x + config.WINDOW_SIZE > work_right:
            new_x = work_right - config.WINDOW_SIZE
            self._walk_dir = -1

        self._phys.x = new_x
        self._apply_position()

        self._walk_ticks -= 1
        if self._walk_ticks <= 0:
            self._transition(State.IDLE)

    # ── Idle / Sit groundcheck ────────────────────────────────────────────

    def _check_grounded(self):
        platforms = get_platforms()
        if find_platform_below(self._phys.x, self._phys.y, 0, platforms) is None:
            self._transition(State.FALL)

    # ════════════════════════════════════════════════════════════════════
    # Rendering
    # ════════════════════════════════════════════════════════════════════

    def _draw(self):
        img = self._animator.next_frame()
        self._photo = ImageTk.PhotoImage(img)
        self.canvas.itemconfig(self._img_id, image=self._photo)

    # ════════════════════════════════════════════════════════════════════
    # Random behavior scheduler
    # ════════════════════════════════════════════════════════════════════

    def _schedule_behavior(self):
        self.window.after(config.BEHAVIOR_INTERVAL_MS, self._behavior_tick)

    def _behavior_tick(self):
        # Only interrupt calm states; let physics-driven states resolve naturally
        if self._state in (State.FALL, State.LAND, State.CLIMB, State.CLICK, State.DRAG):
            self.window.after(config.BEHAVIOR_INTERVAL_MS, self._behavior_tick)
            return

        choice = random.choices(
            population=["idle", "walk_left", "walk_right", "sit"],
            weights   =[2,       4,           4,            1],
        )[0]

        if choice == "idle":
            self._transition(State.IDLE)

        elif choice in ("walk_left", "walk_right"):
            self._walk_dir   = -1 if choice == "walk_left" else 1
            self._walk_ticks = config.WALK_DURATION_TICKS
            self._transition(State.WALK)

        elif choice == "sit":
            self._transition(State.SIT)

        self.window.after(config.BEHAVIOR_INTERVAL_MS, self._behavior_tick)

    # ════════════════════════════════════════════════════════════════════
    # State machine
    # ════════════════════════════════════════════════════════════════════

    def _transition(self, new: State):
        if self._state == new:
            return
        self._state = new
        self._animator.set_state(new.value)

    # ════════════════════════════════════════════════════════════════════
    # Input handling
    # ════════════════════════════════════════════════════════════════════

    def _bind_events(self):
        self.canvas.bind("<ButtonPress-1>",   self._on_press)
        self.canvas.bind("<B1-Motion>",       self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>",        self._on_right_click)

    def _on_press(self, event):
        self._dragging = True
        self._drag_ox  = event.x
        self._drag_oy  = event.y
        self._transition(State.CLICK)

    def _on_drag(self, event):
        x = self.window.winfo_x() + event.x - self._drag_ox
        y = self.window.winfo_y() + event.y - self._drag_oy
        self._phys.x = x
        self._phys.y = y
        self.window.geometry(f"{config.WINDOW_SIZE}x{config.WINDOW_SIZE}+{x}+{y}")

    def _on_release(self, event):
        self._dragging  = False
        self._phys.vy   = 0.0
        # Let physics figure out whether the pet is mid-air
        self._transition(State.FALL)

    def _on_right_click(self, event):
        from configurator import open_configurator
        menu = tk.Menu(self.window, tearoff=0)
        menu.add_command(label="⚙  Ustawienia", command=lambda: open_configurator(self.window))
        menu.add_separator()
        menu.add_command(label="Zamknij", command=self.window.destroy)
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # ════════════════════════════════════════════════════════════════════
    # Helpers
    # ════════════════════════════════════════════════════════════════════

    def _apply_position(self):
        self.window.geometry(
            f"{config.WINDOW_SIZE}x{config.WINDOW_SIZE}"
            f"+{self._phys.x}+{self._phys.y}"
        )
