"""
world.py — detects platforms the pet can stand on.

On Windows: uses ctypes + EnumWindows to find window tops and the work area
            (screen area excluding the taskbar).
On other OS: returns a stub floor so the pet at least has ground to stand on.

Results are cached for PLATFORM_CACHE_TTL seconds to keep CPU usage low.
"""

import sys
import time
from dataclasses import dataclass

import config


@dataclass(frozen=True)
class Platform:
    left: int
    top: int
    right: int

    @property
    def width(self) -> int:
        return self.right - self.left


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------
_cache: list[Platform] = []
_cache_time: float = 0.0


# ---------------------------------------------------------------------------
# Windows implementation
# ---------------------------------------------------------------------------
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _user32 = ctypes.windll.user32
    _SPI_GETWORKAREA = 0x0030
    _SW_SHOWMINIMIZED = 2

    class _WINDOWPLACEMENT(ctypes.Structure):
        _fields_ = [
            ("length",          wintypes.UINT),
            ("flags",           wintypes.UINT),
            ("showCmd",         wintypes.UINT),
            ("ptMinPosition",   wintypes.POINT),
            ("ptMaxPosition",   wintypes.POINT),
            ("rcNormalPosition",wintypes.RECT),
        ]

    def get_work_area() -> tuple[int, int, int, int]:
        """Returns (left, top, right, bottom) of the usable screen area."""
        rect = wintypes.RECT()
        _user32.SystemParametersInfoW(_SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
        return rect.left, rect.top, rect.right, rect.bottom

    def get_platforms() -> list[Platform]:
        """
        Returns all platforms the pet can stand on:
        - Work-area bottom edge (= taskbar top)
        - Top edges of every visible, non-minimised, wide-enough window
        Results are cached for PLATFORM_CACHE_TTL seconds.
        """
        global _cache, _cache_time
        now = time.monotonic()
        if now - _cache_time < config.PLATFORM_CACHE_TTL:
            return _cache

        platforms: list[Platform] = []
        work_left, _, work_right, work_bottom = get_work_area()

        # The taskbar floor
        platforms.append(Platform(work_left, work_bottom, work_right))

        _WNDENUMPROC = ctypes.WINFUNCTYPE(
            ctypes.c_bool, wintypes.HWND, wintypes.LPARAM
        )

        def _callback(hwnd: int, _lp: int) -> bool:
            if not _user32.IsWindowVisible(hwnd):
                return True

            wp = _WINDOWPLACEMENT()
            wp.length = ctypes.sizeof(_WINDOWPLACEMENT)
            _user32.GetWindowPlacement(hwnd, ctypes.byref(wp))
            if wp.showCmd == _SW_SHOWMINIMIZED:
                return True

            r = wintypes.RECT()
            _user32.GetWindowRect(hwnd, ctypes.byref(r))

            # Skip windows that are too narrow, off-screen, or flush with the top
            if (r.right - r.left) < config.MIN_PLATFORM_WIDTH:
                return True
            if r.top < 5 or r.right <= 0 or r.bottom <= 0:
                return True

            platforms.append(Platform(r.left, r.top, r.right))
            return True

        _user32.EnumWindows(_WNDENUMPROC(_callback), 0)

        _cache = platforms
        _cache_time = now
        return platforms

# ---------------------------------------------------------------------------
# Non-Windows stub (development / testing)
# ---------------------------------------------------------------------------
else:
    def get_work_area() -> tuple[int, int, int, int]:
        # Approximate; the real window queries its screen on startup
        return 0, 0, 1920, 1040

    def get_platforms() -> list[Platform]:
        _, _, w, h = get_work_area()
        return [Platform(0, h, w)]
