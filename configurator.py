"""
configurator.py — graphical configuration editor for DesktopPet.

Run standalone:
    python configurator.py

Or open programmatically (e.g. from a right-click menu):
    from configurator import open_configurator
    open_configurator(parent_window)

Layout
------
Scrollable window, settings grouped into labelled sections.
Each field shows:
  - Setting name (bold) + allowed range
  - Input widget (Entry)
  - One-line description in grey
  - Inline error message in red (appears on bad input)

Buttons: Przywróć domyślne · Zamknij · Zapisz
"""

import json
import tkinter as tk
from tkinter import ttk, messagebox
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import config as _cfg_module

CONFIG_PATH = Path(__file__).parent / "config.json"


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

@dataclass
class Field:
    key:         str
    label:       str
    type_:       type        # int or float
    min_:        float
    max_:        float
    default:     Any
    description: str
    section:     str


SCHEMA: list[Field] = [
    # ── Okno i wydajność ────────────────────────────────────────────────
    Field("window_size",  "Rozmiar okna",         int,   64,    512,   128,
          "Rozmiar sprite'a w pikselach. Grafiki skalowane automatycznie.",
          "Okno i wydajność"),
    Field("tick_ms",      "Interwał klatki (ms)",  int,   16,    200,   33,
          "Czas między klatkami. 33 ms ≈ 30 FPS · 16 ms ≈ 60 FPS.",
          "Okno i wydajność"),

    # ── Fizyka ──────────────────────────────────────────────────────────
    Field("gravity_px",       "Grawitacja (px/klatkę)",    int,  1,  20,  4,
          "Przyspieszenie grawitacyjne. Wyższe = szybciej spada.",
          "Fizyka"),
    Field("walk_speed_px",    "Prędkość chodzenia (px)",   int,  1,  15,  2,
          "Liczba pikseli w poziomie na klatkę podczas chodzenia.",
          "Fizyka"),
    Field("climb_speed_px",   "Prędkość wspinaczki (px)",  int,  1,  15,  3,
          "Liczba pikseli w górę na klatkę podczas wspinaczki na okno.",
          "Fizyka"),
    Field("fall_terminal_px", "Maks. prędkość spadania",   int,  5,  50,  18,
          "Limit prędkości pionowej — pet nie spada szybciej niż ta wartość.",
          "Fizyka"),
    Field("platform_snap_px", "Tolerancja platformy (px)", int,  2,  40,  10,
          "Odległość od krawędzi okna, z której pet zatrzaskuje się na platformie.",
          "Fizyka"),
    Field("climb_reach_px",   "Zasięg wspinaczki (px)",    int,  10, 300, 80,
          "Maksymalna wysokość okna, na które pet zdecyduje się wspiąć.",
          "Fizyka"),

    # ── Animacja ────────────────────────────────────────────────────────
    Field("crossfade_frames", "Klatki crossfade", int, 0, 30, 6,
          "Liczba klatek blendowania między stanami. 0 = brak przejścia.",
          "Animacja"),

    # ── Zachowanie ──────────────────────────────────────────────────────
    Field("behavior_interval_ms", "Interwał zachowań (ms)", int,   500,  20000, 4000,
          "Co ile milisekund losowane jest nowe zachowanie (idle / walk / sit).",
          "Zachowanie"),
    Field("walk_duration_ticks",  "Czas chodzenia (klatki)", int,   5,    300,   50,
          "Ile klatek trwa jedna sekwencja chodzenia przed zatrzymaniem.",
          "Zachowanie"),
    Field("sit_chance",           "Szansa na siedzenie",     float, 0.0,  1.0,   0.30,
          "Prawdopodobieństwo (0–1) siedzenia po wejściu na okno zamiast idle.",
          "Zachowanie"),

    # ── Detekcja platform ───────────────────────────────────────────────
    Field("min_platform_width", "Min. szerokość platformy (px)", int,   50,  2000, 150,
          "Okna węższe niż ta wartość są ignorowane jako platformy.",
          "Detekcja platform"),
    Field("platform_cache_ttl", "Odświeżanie okien (s)",         float, 0.1, 10.0, 0.5,
          "Co ile sekund aktualizowana jest lista okien (niżej = dokładniej, więcej CPU).",
          "Detekcja platform"),
]

# Group fields by section in order of first appearance
_SECTIONS: list[str] = []
_BY_SECTION: dict[str, list[Field]] = {}
for _f in SCHEMA:
    if _f.section not in _BY_SECTION:
        _SECTIONS.append(_f.section)
        _BY_SECTION[_f.section] = []
    _BY_SECTION[_f.section].append(_f)


# ---------------------------------------------------------------------------
# Colours & fonts (plain tkinter — no theme dependency)
# ---------------------------------------------------------------------------

BG           = "#1e1e2e"
BG_SECTION   = "#27273a"
BG_ENTRY     = "#313145"
BG_ENTRY_ERR = "#4a1e2a"
FG           = "#cdd6f4"
FG_DIM       = "#6c7086"
FG_ERR       = "#f38ba8"
FG_OK        = "#a6e3a1"
ACCENT       = "#89b4fa"
BORDER       = "#45475a"

FONT_BASE    = ("Segoe UI", 10)
FONT_BOLD    = ("Segoe UI", 10, "bold")
FONT_SMALL   = ("Segoe UI", 9)
FONT_SECTION = ("Segoe UI", 11, "bold")
FONT_TITLE   = ("Segoe UI", 14, "bold")


# ---------------------------------------------------------------------------
# Scrollable frame helper
# ---------------------------------------------------------------------------

class _ScrollFrame(tk.Frame):
    """A Frame with a vertical scrollbar and mouse-wheel support."""

    def __init__(self, parent, **kw):
        super().__init__(parent, bg=BG, **kw)

        self._canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self._scrollbar = tk.Scrollbar(
            self, orient="vertical", command=self._canvas.yview
        )
        self._canvas.configure(yscrollcommand=self._scrollbar.set)

        self._scrollbar.pack(side="right", fill="y")
        self._canvas.pack(side="left",  fill="both", expand=True)

        self.inner = tk.Frame(self._canvas, bg=BG)
        self._win_id = self._canvas.create_window(
            (0, 0), window=self.inner, anchor="nw"
        )

        self.inner.bind("<Configure>", self._on_inner_configure)
        self._canvas.bind("<Configure>", self._on_canvas_configure)

        # Mouse-wheel scrolling
        for widget in (self._canvas, self.inner):
            widget.bind("<MouseWheel>",     self._on_mousewheel)
            widget.bind("<Button-4>",       self._on_mousewheel)
            widget.bind("<Button-5>",       self._on_mousewheel)

    def _on_inner_configure(self, _event):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self._canvas.itemconfig(self._win_id, width=event.width)

    def _on_mousewheel(self, event):
        if event.num == 4:
            self._canvas.yview_scroll(-1, "units")
        elif event.num == 5:
            self._canvas.yview_scroll(1, "units")
        else:
            self._canvas.yview_scroll(int(-event.delta / 120), "units")


# ---------------------------------------------------------------------------
# Configurator window
# ---------------------------------------------------------------------------

class Configurator(tk.Toplevel):
    """
    Settings editor window.
    Can be used standalone (Tk root) or as a child of an existing Tk window.
    """

    def __init__(self, master=None):
        super().__init__(master)
        self.title("Ustawienia — DesktopPet")
        self.resizable(True, True)
        self.minsize(460, 500)
        self.configure(bg=BG)

        # Current values (StringVar per field)
        self._vars: dict[str, tk.StringVar] = {}
        # Error labels per field
        self._err_labels: dict[str, tk.Label] = {}
        # Entry widgets (to change bg on error)
        self._entries: dict[str, tk.Entry] = {}

        self._build_ui()
        self._load_values()

        # Center on screen
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    # ──────────────────────────────────────────────────────────────────
    # UI construction
    # ──────────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Title bar
        title_bar = tk.Frame(self, bg=BG, pady=12)
        title_bar.pack(fill="x", padx=20)
        tk.Label(
            title_bar, text="⚙  Ustawienia DesktopPet",
            font=FONT_TITLE, bg=BG, fg=ACCENT,
        ).pack(side="left")

        tk.Label(
            title_bar,
            text="Edytuj config.json",
            font=FONT_SMALL, bg=BG, fg=FG_DIM,
        ).pack(side="right", pady=4)

        # Separator
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")

        # Scrollable content
        scroll = _ScrollFrame(self)
        scroll.pack(fill="both", expand=True, padx=0, pady=0)
        content = scroll.inner

        for section in _SECTIONS:
            self._build_section(content, section, _BY_SECTION[section])

        # Bottom bar
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x")
        self._build_bottom_bar()

    def _build_section(self, parent: tk.Frame, title: str, fields: list[Field]):
        frame = tk.Frame(parent, bg=BG_SECTION, bd=0)
        frame.pack(fill="x", padx=16, pady=(12, 0))

        # Section header
        tk.Label(
            frame, text=title,
            font=FONT_SECTION, bg=BG_SECTION, fg=ACCENT,
            padx=12, pady=8, anchor="w",
        ).pack(fill="x")

        tk.Frame(frame, bg=BORDER, height=1).pack(fill="x", padx=12)

        for field in fields:
            self._build_field(frame, field)

        # Bottom padding
        tk.Frame(frame, bg=BG_SECTION, height=8).pack()

    def _build_field(self, parent: tk.Frame, field: Field):
        row = tk.Frame(parent, bg=BG_SECTION)
        row.pack(fill="x", padx=12, pady=(10, 0))

        # ── Top line: name + range hint ──────────────────────────────
        top = tk.Frame(row, bg=BG_SECTION)
        top.pack(fill="x")

        tk.Label(
            top, text=field.label,
            font=FONT_BOLD, bg=BG_SECTION, fg=FG, anchor="w",
        ).pack(side="left")

        range_text = (
            f"  [{field.min_} – {field.max_}]"
            if field.type_ is int
            else f"  [{field.min_:.1f} – {field.max_:.1f}]"
        )
        tk.Label(
            top, text=range_text,
            font=FONT_SMALL, bg=BG_SECTION, fg=FG_DIM, anchor="w",
        ).pack(side="left", pady=1)

        # ── Entry ────────────────────────────────────────────────────
        var = tk.StringVar()
        self._vars[field.key] = var

        entry = tk.Entry(
            row,
            textvariable=var,
            font=FONT_BASE,
            bg=BG_ENTRY, fg=FG,
            insertbackground=FG,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=ACCENT,
            width=18,
        )
        entry.pack(anchor="w", pady=(4, 0))
        self._entries[field.key] = entry

        # ── Description ──────────────────────────────────────────────
        tk.Label(
            row, text=field.description,
            font=FONT_SMALL, bg=BG_SECTION, fg=FG_DIM,
            anchor="w", justify="left", wraplength=380,
        ).pack(anchor="w", pady=(2, 0))

        # ── Error label (hidden until needed) ────────────────────────
        err = tk.Label(
            row, text="",
            font=FONT_SMALL, bg=BG_SECTION, fg=FG_ERR,
            anchor="w",
        )
        err.pack(anchor="w")
        self._err_labels[field.key] = err

        # Live validation
        var.trace_add("write", lambda *_, k=field.key: self._validate_field(k))

    def _build_bottom_bar(self):
        bar = tk.Frame(self, bg=BG, pady=10)
        bar.pack(fill="x", padx=16)

        # Left side — reset
        tk.Button(
            bar, text="↺  Przywróć domyślne",
            font=FONT_BASE, bg=BG_SECTION, fg=FG_DIM,
            activebackground=BORDER, activeforeground=FG,
            relief="flat", bd=0, padx=12, pady=6, cursor="hand2",
            command=self._reset_defaults,
        ).pack(side="left")

        # Right side — close + save
        tk.Button(
            bar, text="Zamknij",
            font=FONT_BASE, bg=BG_SECTION, fg=FG_DIM,
            activebackground=BORDER, activeforeground=FG,
            relief="flat", bd=0, padx=12, pady=6, cursor="hand2",
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        tk.Button(
            bar, text="  Zapisz  ",
            font=FONT_BOLD, bg=ACCENT, fg=BG,
            activebackground="#74a8e8", activeforeground=BG,
            relief="flat", bd=0, padx=16, pady=6, cursor="hand2",
            command=self._save,
        ).pack(side="right")

    # ──────────────────────────────────────────────────────────────────
    # Load / validate / save
    # ──────────────────────────────────────────────────────────────────

    def _load_values(self):
        """Populate entries from config.json (with defaults fallback)."""
        current: dict = {}
        if CONFIG_PATH.exists():
            try:
                with CONFIG_PATH.open(encoding="utf-8") as f:
                    current = json.load(f)
            except Exception:
                pass

        for field in SCHEMA:
            raw = current.get(field.key, field.default)
            if field.type_ is float:
                self._vars[field.key].set(f"{raw:.4g}")
            else:
                self._vars[field.key].set(str(raw))

    def _validate_field(self, key: str) -> tuple[bool, Any]:
        """
        Validate a single field.
        Returns (is_valid, parsed_value).
        Shows/hides the inline error label and colours the entry accordingly.
        """
        field = next(f for f in SCHEMA if f.key == key)
        raw   = self._vars[key].get().strip()
        entry = self._entries[key]
        err   = self._err_labels[key]

        def _fail(msg: str):
            err.config(text=f"✗  {msg}")
            entry.config(highlightbackground=FG_ERR, bg=BG_ENTRY_ERR)
            return False, None

        def _ok(value):
            err.config(text="")
            entry.config(highlightbackground=BORDER, bg=BG_ENTRY)
            return True, value

        if not raw:
            return _fail("Pole nie może być puste.")

        # Parse
        try:
            if field.type_ is int:
                # Accept "4.0" gracefully
                parsed = int(float(raw))
            else:
                parsed = float(raw)
        except ValueError:
            typ_name = "całkowita" if field.type_ is int else "dziesiętna"
            return _fail(f"Oczekiwana liczba {typ_name}.")

        # Range
        if parsed < field.min_:
            return _fail(
                f"Minimalna wartość to "
                f"{'%g' % field.min_}."
            )
        if parsed > field.max_:
            return _fail(
                f"Maksymalna wartość to "
                f"{'%g' % field.max_}."
            )

        return _ok(parsed)

    def _validate_all(self) -> tuple[bool, dict]:
        """Validate every field. Returns (all_valid, {key: parsed_value})."""
        all_ok  = True
        results = {}
        for field in SCHEMA:
            ok, val = self._validate_field(field.key)
            if ok:
                results[field.key] = val
            else:
                all_ok = False
        return all_ok, results

    def _save(self):
        ok, values = self._validate_all()
        if not ok:
            messagebox.showwarning(
                "Błędy walidacji",
                "Popraw zaznaczone pola przed zapisaniem.",
                parent=self,
            )
            return

        try:
            with CONFIG_PATH.open("w", encoding="utf-8") as f:
                json.dump(values, f, indent=2)
        except OSError as e:
            messagebox.showerror("Błąd zapisu", str(e), parent=self)
            return

        # Reload module-level constants so a running pet picks up changes
        _cfg_module.reload()

        messagebox.showinfo(
            "Zapisano",
            "Ustawienia zostały zapisane.\n"
            "Zrestartuj peta, aby zmiany fizyki i okna weszły w życie.",
            parent=self,
        )

    def _reset_defaults(self):
        if not messagebox.askyesno(
            "Przywróć domyślne",
            "Zastąpić wszystkie wartości ustawieniami domyślnymi?",
            parent=self,
        ):
            return
        for field in SCHEMA:
            if field.type_ is float:
                self._vars[field.key].set(f"{field.default:.4g}")
            else:
                self._vars[field.key].set(str(field.default))


# ---------------------------------------------------------------------------
# Public helper
# ---------------------------------------------------------------------------

def open_configurator(parent: tk.Misc | None = None) -> Configurator:
    """Open the configurator as a child window."""
    win = Configurator(master=parent)
    win.grab_set()
    return win


# ---------------------------------------------------------------------------
# Standalone entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()          # hide the empty root window
    win = Configurator(root)
    win.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()
