"""
config.py — loads settings from config.json next to this file.

All other modules import constants from here (WINDOW_SIZE, TICK_MS, …).
If config.json is missing or broken, built-in defaults are used and the file
is recreated automatically.

Call reload() after the configurator writes new values so a running pet can
pick them up without restarting (optional — most settings take effect on
next launch).
"""

import json
from pathlib import Path

# ---------------------------------------------------------------------------
# App identity
# ---------------------------------------------------------------------------

APP_NAME    = "DesktopPet"
APP_VERSION = "1.0.0"
APP_AUTHOR  = "VermiNew"

_CONFIG_PATH = Path(__file__).parent / "config.json"

# ---------------------------------------------------------------------------
# Defaults — single source of truth; kept in sync with config.json
# ---------------------------------------------------------------------------

DEFAULTS: dict = {
    # Window / performance
    "window_size":          128,
    "tick_ms":              33,
    # Physics
    "gravity_px":           4,
    "walk_speed_px":        2,
    "climb_speed_px":       3,
    "fall_terminal_px":     18,
    "platform_snap_px":     10,
    "climb_reach_px":       80,
    # Animation
    "crossfade_frames":     6,
    # Behavior
    "behavior_interval_ms": 4000,
    "walk_duration_ticks":  50,
    "sit_chance":           0.30,
    # World sensor
    "min_platform_width":   150,
    "platform_cache_ttl":   0.5,
}


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------

def _load() -> dict:
    if _CONFIG_PATH.exists():
        try:
            with _CONFIG_PATH.open(encoding="utf-8") as f:
                data = json.load(f)
            # Unknown keys are ignored; missing keys fall back to defaults
            merged = {**DEFAULTS, **{k: v for k, v in data.items() if k in DEFAULTS}}
            return merged
        except Exception:
            pass
    # File missing or corrupt — write defaults and return them
    _write(DEFAULTS)
    return dict(DEFAULTS)


def _write(values: dict) -> None:
    try:
        with _CONFIG_PATH.open("w", encoding="utf-8") as f:
            json.dump(values, f, indent=2)
    except Exception:
        pass


def reload() -> None:
    """Re-read config.json and update all module-level constants in place."""
    new = _load()
    globals().update({k.upper(): v for k, v in new.items()})


# ---------------------------------------------------------------------------
# Expose constants — populated on first import
# ---------------------------------------------------------------------------

_cfg = _load()

WINDOW_SIZE:          int   = _cfg["window_size"]
TICK_MS:              int   = _cfg["tick_ms"]
GRAVITY_PX:           int   = _cfg["gravity_px"]
WALK_SPEED_PX:        int   = _cfg["walk_speed_px"]
CLIMB_SPEED_PX:       int   = _cfg["climb_speed_px"]
FALL_TERMINAL_PX:     int   = _cfg["fall_terminal_px"]
PLATFORM_SNAP_PX:     int   = _cfg["platform_snap_px"]
CLIMB_REACH_PX:       int   = _cfg["climb_reach_px"]
CROSSFADE_FRAMES:     int   = _cfg["crossfade_frames"]
BEHAVIOR_INTERVAL_MS: int   = _cfg["behavior_interval_ms"]
WALK_DURATION_TICKS:  int   = _cfg["walk_duration_ticks"]
SIT_CHANCE:           float = _cfg["sit_chance"]
MIN_PLATFORM_WIDTH:   int   = _cfg["min_platform_width"]
PLATFORM_CACHE_TTL:   float = _cfg["platform_cache_ttl"]
