"""
configurator.py — graphical configuration editor for DesktopPet.

Run standalone:   python configurator.py
From right-click: from configurator import open_configurator
"""

import json
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import config as _cfg

CONFIG_PATH = Path(__file__).parent / "config.json"

# ─────────────────────────────────────────────────────────────────────────────
# Catppuccin Mocha palette
# ─────────────────────────────────────────────────────────────────────────────
C_BASE     = "#1e1e2e"
C_MANTLE   = "#181825"
C_CRUST    = "#11111b"
C_SURFACE0 = "#313244"
C_SURFACE1 = "#45475a"
C_OVERLAY0 = "#6c7086"
C_OVERLAY1 = "#7f849c"
C_TEXT     = "#cdd6f4"
C_SUBTEXT  = "#a6adc8"
C_BLUE     = "#89b4fa"
C_LAVENDER = "#b4befe"
C_MAUVE    = "#cba6f7"
C_GREEN    = "#a6e3a1"
C_RED      = "#f38ba8"
C_YELLOW   = "#f9e2af"
C_PEACH    = "#fab387"
C_TEAL     = "#94e2d5"

F_TITLE   = ("Segoe UI", 13, "bold")
F_SECTION = ("Segoe UI", 10, "bold")
F_LABEL   = ("Segoe UI", 10, "bold")
F_BODY    = ("Segoe UI", 9)
F_DIM     = ("Segoe UI", 9)
F_BADGE   = ("Segoe UI", 8, "bold")
F_MONO    = ("Consolas", 10)

SECTION_ICON = {
    "Okno i wydajność": "🖥",
    "Fizyka":           "⚡",
    "Animacja":         "🎞",
    "Zachowanie":       "🎲",
    "Detekcja platform":"🔍",
}
SECTION_COLOR = {
    "Okno i wydajność": C_BLUE,
    "Fizyka":           C_PEACH,
    "Animacja":         C_MAUVE,
    "Zachowanie":       C_GREEN,
    "Detekcja platform":C_TEAL,
}

# ─────────────────────────────────────────────────────────────────────────────
# Schema
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Field:
    key:         str
    label:       str
    type_:       type
    min_:        float
    max_:        float
    default:     Any
    step:        float
    description: str
    section:     str


SCHEMA: list[Field] = [
    Field("window_size",  "Rozmiar okna",          int,   64,    512,   128,  8,
          "Rozmiar sprite'a w px. Grafiki skalowane automatycznie.",
          "Okno i wydajność"),
    Field("tick_ms",      "Interwał klatki",        int,   16,    200,   33,   1,
          "Czas między klatkami animacji. 33 ms ≈ 30 FPS, 16 ms ≈ 60 FPS.",
          "Okno i wydajność"),

    Field("gravity_px",       "Grawitacja",         int,   1,  20,  4,   1,
          "Przyspieszenie grawitacyjne (px/klatkę). Wyższe = szybciej spada.",
          "Fizyka"),
    Field("walk_speed_px",    "Prędkość chodzenia", int,   1,  15,  2,   1,
          "Piksele w poziomie na klatkę podczas chodzenia.",
          "Fizyka"),
    Field("climb_speed_px",   "Prędkość wspinaczki",int,   1,  15,  3,   1,
          "Piksele w górę na klatkę podczas wspinaczki na okno.",
          "Fizyka"),
    Field("fall_terminal_px", "Maks. prędkość spadania", int, 5, 50, 18, 1,
          "Limit prędkości pionowej — pet nie spada szybciej niż ta wartość.",
          "Fizyka"),
    Field("platform_snap_px", "Tolerancja platformy", int, 2, 40, 10,  1,
          "Odległość (px) od krawędzi platformy przy zatrzaskiwaniu.",
          "Fizyka"),
    Field("climb_reach_px",   "Zasięg wspinaczki",  int,  10, 300, 80,  5,
          "Maksymalna wysokość okna (px), na które pet się wspina.",
          "Fizyka"),

    Field("crossfade_frames", "Klatki crossfade",   int,   0,  30,  6,   1,
          "Klatki blendowania między stanami animacji. 0 = brak przejścia.",
          "Animacja"),

    Field("behavior_interval_ms", "Interwał zachowań", int, 500, 20000, 4000, 100,
          "Co ile ms losowane jest nowe zachowanie (idle / walk / sit).",
          "Zachowanie"),
    Field("walk_duration_ticks",  "Czas chodzenia",    int,   5,  300,  50,   5,
          "Ile klatek trwa jedna sekwencja chodzenia.",
          "Zachowanie"),
    Field("sit_chance",  "Szansa na siedzenie", float, 0.0, 1.0, 0.30, 0.05,
          "Prawdopodobieństwo (0–1) siedzenia po wejściu na okno.",
          "Zachowanie"),

    Field("min_platform_width", "Min. szerokość platformy", int,  50, 2000, 150, 10,
          "Okna węższe niż ta wartość są ignorowane jako platformy.",
          "Detekcja platform"),
    Field("platform_cache_ttl", "Odświeżanie okien (s)", float, 0.1, 10.0, 0.5, 0.1,
          "Co ile sekund aktualizowana jest lista widocznych okien.",
          "Detekcja platform"),
]

_SECTIONS: list[str] = []
_BY_SECTION: dict[str, list[Field]] = {}
for _f in SCHEMA:
    if _f.section not in _BY_SECTION:
        _SECTIONS.append(_f.section)
        _BY_SECTION[_f.section] = []
    _BY_SECTION[_f.section].append(_f)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _btn(parent, text, cmd, bg, fg, hover_bg, font=F_BODY, padx=10, pady=5):
    """Flat button with mouse-over colour change."""
    b = tk.Button(
        parent, text=text, command=cmd,
        font=font, bg=bg, fg=fg,
        activebackground=hover_bg, activeforeground=fg,
        relief="flat", bd=0, padx=padx, pady=pady,
        cursor="hand2",
    )
    b.bind("<Enter>", lambda _: b.config(bg=hover_bg))
    b.bind("<Leave>", lambda _: b.config(bg=bg))
    return b


# ─────────────────────────────────────────────────────────────────────────────
# Stepper widget  [−]  [ value ]  [+]
# ─────────────────────────────────────────────────────────────────────────────

class _Stepper(tk.Frame):
    def __init__(self, parent, field: Field):
        super().__init__(parent, bg=C_SURFACE0)
        self._f   = field
        self._var = tk.StringVar()

        # Decrement button
        self._btn_dec = tk.Button(
            self, text="−", font=("Segoe UI", 11, "bold"),
            bg=C_SURFACE1, fg=C_SUBTEXT, relief="flat", bd=0,
            padx=8, pady=2, cursor="hand2",
            command=self._dec,
            activebackground=C_OVERLAY0, activeforeground=C_TEXT,
        )
        self._btn_dec.pack(side="left")

        # Entry
        self._entry = tk.Entry(
            self, textvariable=self._var,
            font=F_MONO, width=7,
            bg=C_SURFACE0, fg=C_TEXT,
            insertbackground=C_TEXT,
            relief="flat", bd=0,
            highlightthickness=0,
            justify="center",
        )
        self._entry.pack(side="left", padx=2)

        # Increment button
        self._btn_inc = tk.Button(
            self, text="+", font=("Segoe UI", 11, "bold"),
            bg=C_SURFACE1, fg=C_SUBTEXT, relief="flat", bd=0,
            padx=8, pady=2, cursor="hand2",
            command=self._inc,
            activebackground=C_OVERLAY0, activeforeground=C_TEXT,
        )
        self._btn_inc.pack(side="left")

        # Error label (shown below the stepper by the field builder)
        self.err_var = tk.StringVar()

        # Outline frame (drawn via Canvas trick — just a highlight border)
        self.config(highlightthickness=1, highlightbackground=C_SURFACE1)

        self._var.trace_add("write", self._on_change)
        self._entry.bind("<FocusIn>",  lambda _: self._set_border(C_BLUE))
        self._entry.bind("<FocusOut>", lambda _: self._set_border(C_SURFACE1))

    # ── value access ─────────────────────────────────────────────────────

    def get_raw(self) -> str:
        return self._var.get().strip()

    def set_value(self, v: Any):
        if self._f.type_ is float:
            self._var.set(f"{v:.4g}")
        else:
            self._var.set(str(v))

    # ── stepper buttons ───────────────────────────────────────────────────

    def _parse(self) -> float | None:
        try:
            return float(self._var.get())
        except ValueError:
            return None

    def _inc(self):
        v = self._parse()
        if v is None:
            return
        new = min(v + self._f.step, self._f.max_)
        self.set_value(int(new) if self._f.type_ is int else new)

    def _dec(self):
        v = self._parse()
        if v is None:
            return
        new = max(v - self._f.step, self._f.min_)
        self.set_value(int(new) if self._f.type_ is int else new)

    # ── validation feedback ───────────────────────────────────────────────

    def _on_change(self, *_):
        raw = self._var.get().strip()
        if not raw:
            self._set_err("Pole nie może być puste.")
            return
        try:
            v = int(float(raw)) if self._f.type_ is int else float(raw)
        except ValueError:
            kind = "całkowita" if self._f.type_ is int else "dziesiętna"
            self._set_err(f"Oczekiwana liczba {kind}.")
            return
        if v < self._f.min_:
            self._set_err(f"Min: {'%g' % self._f.min_}")
            return
        if v > self._f.max_:
            self._set_err(f"Max: {'%g' % self._f.max_}")
            return
        self._clear_err()

    def _set_err(self, msg: str):
        self.err_var.set(f"✗  {msg}")
        self._set_border(C_RED)
        self._entry.config(bg="#3a2030")

    def _clear_err(self):
        self.err_var.set("")
        self._set_border(C_SURFACE1)
        self._entry.config(bg=C_SURFACE0)

    def _set_border(self, colour: str):
        self.config(highlightbackground=colour)

    # ── validation result ─────────────────────────────────────────────────

    def validate(self) -> tuple[bool, Any]:
        self._on_change()
        if self.err_var.get():
            return False, None
        raw = self._var.get().strip()
        try:
            v = int(float(raw)) if self._f.type_ is int else float(raw)
            return True, v
        except ValueError:
            return False, None


# ─────────────────────────────────────────────────────────────────────────────
# Scrollable frame
# ─────────────────────────────────────────────────────────────────────────────

class _ScrollFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=C_BASE)
        canvas = tk.Canvas(self, bg=C_BASE, highlightthickness=0, bd=0)
        sb     = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(canvas, bg=C_BASE)
        win = canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>",
                        lambda _: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(win, width=e.width))
        for w in (canvas, self.inner):
            w.bind("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta/120), "units"))
            w.bind("<Button-4>",   lambda _: canvas.yview_scroll(-1, "units"))
            w.bind("<Button-5>",   lambda _: canvas.yview_scroll(1,  "units"))
        self._canvas = canvas

    def scroll_top(self):
        self._canvas.yview_moveto(0)


# ─────────────────────────────────────────────────────────────────────────────
# Toast notification
# ─────────────────────────────────────────────────────────────────────────────

class _Toast(tk.Toplevel):
    """Small floating notification that fades out after a delay."""

    def __init__(self, parent, message: str, colour: str = C_GREEN):
        super().__init__(parent)
        self.overrideredirect(True)
        self.wm_attributes("-topmost", True)
        self.configure(bg=colour)
        tk.Label(
            self, text=message,
            font=("Segoe UI", 10, "bold"),
            bg=colour, fg=C_BASE,
            padx=20, pady=10,
        ).pack()
        self.update_idletasks()
        pw = parent.winfo_rootx()
        py = parent.winfo_rooty()
        ph = parent.winfo_height()
        tw = self.winfo_width()
        self.geometry(f"+{pw + 20}+{py + ph - self.winfo_height() - 20}")
        self.after(1800, self._fade)

    def _fade(self):
        try:
            alpha = self.wm_attributes("-alpha")
            if alpha > 0.05:
                self.wm_attributes("-alpha", alpha - 0.08)
                self.after(30, self._fade)
            else:
                self.destroy()
        except Exception:
            pass


# ─────────────────────────────────────────────────────────────────────────────
# Main configurator window
# ─────────────────────────────────────────────────────────────────────────────

class Configurator(tk.Toplevel):
    def __init__(self, master=None):
        super().__init__(master)
        self.title(f"{_cfg.APP_NAME} — Ustawienia")
        self.resizable(True, True)
        self.minsize(520, 560)
        self.configure(bg=C_BASE)

        self._steppers: dict[str, _Stepper] = {}
        self._build()
        self._load()

        self.update_idletasks()
        w = self.winfo_width()
        h = self.winfo_height()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    # ─────────────────────────────────────────────────────────────────────
    # Build
    # ─────────────────────────────────────────────────────────────────────

    def _build(self):
        self._build_header()
        tk.Frame(self, bg=C_CRUST, height=1).pack(fill="x")
        self._scroll = _ScrollFrame(self)
        self._scroll.pack(fill="both", expand=True)
        for section in _SECTIONS:
            self._build_section(self._scroll.inner, section)
        tk.Frame(self._scroll.inner, height=12, bg=C_BASE).pack()
        tk.Frame(self, bg=C_CRUST, height=1).pack(fill="x")
        self._build_footer()

    # ── Header ───────────────────────────────────────────────────────────

    def _build_header(self):
        bar = tk.Frame(self, bg=C_MANTLE, pady=0)
        bar.pack(fill="x")

        left = tk.Frame(bar, bg=C_MANTLE)
        left.pack(side="left", padx=18, pady=14)

        tk.Label(left, text=f"⚙  {_cfg.APP_NAME}",
                 font=F_TITLE, bg=C_MANTLE, fg=C_TEXT).pack(side="left")

        tk.Label(left, text="  Ustawienia",
                 font=("Segoe UI", 13), bg=C_MANTLE, fg=C_OVERLAY0).pack(side="left")

        # Version badge — right side
        badge = tk.Frame(bar, bg=C_SURFACE0, padx=8, pady=3)
        badge.pack(side="right", padx=18, pady=14)
        tk.Label(badge, text=f"v{_cfg.APP_VERSION}",
                 font=F_BADGE, bg=C_SURFACE0, fg=C_BLUE).pack()

        # Author dim
        tk.Label(bar, text=_cfg.APP_AUTHOR,
                 font=F_DIM, bg=C_MANTLE, fg=C_OVERLAY0).pack(side="right", padx=(0, 8), pady=14)

    # ── Section card ─────────────────────────────────────────────────────

    def _build_section(self, parent: tk.Frame, section: str):
        icon  = SECTION_ICON.get(section, "•")
        color = SECTION_COLOR.get(section, C_BLUE)
        fields = _BY_SECTION[section]

        outer = tk.Frame(parent, bg=C_BASE)
        outer.pack(fill="x", padx=16, pady=(14, 0))

        # Card with left accent border
        card = tk.Frame(outer, bg=C_SURFACE0)
        card.pack(fill="x")

        accent = tk.Frame(card, bg=color, width=3)
        accent.pack(side="left", fill="y")

        body = tk.Frame(card, bg=C_SURFACE0)
        body.pack(side="left", fill="both", expand=True)

        # Section title row
        hdr = tk.Frame(body, bg=C_SURFACE0)
        hdr.pack(fill="x", padx=14, pady=(10, 6))
        tk.Label(hdr, text=f"{icon}  {section}",
                 font=F_SECTION, bg=C_SURFACE0, fg=color).pack(side="left")

        tk.Frame(body, bg=C_SURFACE1, height=1).pack(fill="x", padx=14)

        for f in fields:
            self._build_field(body, f)

        tk.Frame(body, height=8, bg=C_SURFACE0).pack()

    # ── Field row (two columns) ───────────────────────────────────────────

    def _build_field(self, parent: tk.Frame, f: Field):
        row = tk.Frame(parent, bg=C_SURFACE0)
        row.pack(fill="x", padx=14, pady=(10, 0))
        row.columnconfigure(0, weight=1)
        row.columnconfigure(1, weight=0)

        # Left: label + description
        info = tk.Frame(row, bg=C_SURFACE0)
        info.grid(row=0, column=0, sticky="w", padx=(0, 16))

        range_txt = (
            f"  {f.min_}–{f.max_}"
            if f.type_ is int
            else f"  {f.min_:.2g}–{f.max_:.2g}"
        )
        lbl_frame = tk.Frame(info, bg=C_SURFACE0)
        lbl_frame.pack(anchor="w")
        tk.Label(lbl_frame, text=f.label,
                 font=F_LABEL, bg=C_SURFACE0, fg=C_TEXT).pack(side="left")
        tk.Label(lbl_frame, text=range_txt,
                 font=F_DIM, bg=C_SURFACE0, fg=C_OVERLAY0).pack(side="left", pady=1)

        tk.Label(info, text=f.description,
                 font=F_DIM, bg=C_SURFACE0, fg=C_OVERLAY1,
                 anchor="w", justify="left", wraplength=300).pack(anchor="w")

        # Right: stepper
        stepper = _Stepper(row, f)
        stepper.grid(row=0, column=1, sticky="e")
        self._steppers[f.key] = stepper

        # Error label (spans both columns, below)
        err_row = tk.Frame(parent, bg=C_SURFACE0)
        err_row.pack(fill="x", padx=14)
        tk.Label(err_row, textvariable=stepper.err_var,
                 font=F_DIM, bg=C_SURFACE0, fg=C_RED, anchor="w").pack(anchor="w")

        # Propagate mousewheel from stepper children to scroll
        def _bind_scroll(widget):
            widget.bind("<MouseWheel>",
                lambda e, sf=self._scroll: sf._canvas.yview_scroll(int(-e.delta/120), "units"))
            for child in widget.winfo_children():
                _bind_scroll(child)

        row.after(50, lambda w=row: _bind_scroll(w))

    # ── Footer ────────────────────────────────────────────────────────────

    def _build_footer(self):
        bar = tk.Frame(self, bg=C_MANTLE, pady=10)
        bar.pack(fill="x", padx=16)

        _btn(bar, "↺  Przywróć domyślne", self._reset,
             C_SURFACE0, C_OVERLAY1, C_SURFACE1).pack(side="left")

        _btn(bar, "  Zapisz  ", self._save,
             C_BLUE, C_CRUST, C_LAVENDER,
             font=("Segoe UI", 10, "bold"), padx=18, pady=6).pack(side="right")

        _btn(bar, "Zamknij", self.destroy,
             C_SURFACE0, C_OVERLAY1, C_SURFACE1,
             padx=14).pack(side="right", padx=(0, 8))

    # ─────────────────────────────────────────────────────────────────────
    # Data
    # ─────────────────────────────────────────────────────────────────────

    def _load(self):
        data: dict = {}
        if CONFIG_PATH.exists():
            try:
                data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            except Exception:
                pass
        for f in SCHEMA:
            self._steppers[f.key].set_value(data.get(f.key, f.default))

    def _validate_all(self) -> tuple[bool, dict]:
        ok_all, out = True, {}
        for f in SCHEMA:
            ok, val = self._steppers[f.key].validate()
            if ok:
                out[f.key] = val
            else:
                ok_all = False
        return ok_all, out

    def _save(self):
        ok, values = self._validate_all()
        if not ok:
            _Toast(self, "✗  Popraw błędy przed zapisaniem", C_RED)
            return
        try:
            CONFIG_PATH.write_text(
                json.dumps(values, indent=2), encoding="utf-8"
            )
        except OSError as e:
            _Toast(self, f"✗  Błąd zapisu: {e}", C_RED)
            return
        _cfg.reload()
        _Toast(self, "✓  Zapisano — zrestartuj peta", C_GREEN)

    def _reset(self):
        for f in SCHEMA:
            self._steppers[f.key].set_value(f.default)
        _Toast(self, "↺  Przywrócono wartości domyślne", C_YELLOW)


# ─────────────────────────────────────────────────────────────────────────────
# Public helper + standalone entry point
# ─────────────────────────────────────────────────────────────────────────────

def open_configurator(parent: tk.Misc | None = None) -> Configurator:
    win = Configurator(master=parent)
    win.grab_set()
    return win


if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()
    win = Configurator(root)
    win.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
