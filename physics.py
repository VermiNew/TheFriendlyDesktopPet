"""
physics.py — simple 2-D physics for the desktop pet.

No rigid-body simulation; just vertical gravity with platform snapping
and a side-climb detector.
"""

from dataclasses import dataclass, field

import config
from world import Platform


@dataclass
class PhysicsState:
    x: int
    y: int
    vy: float = 0.0                    # vertical velocity (px/tick, positive = down)
    platform: Platform | None = None   # platform currently standing on


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _h_overlap(x: int, plat: Platform) -> bool:
    """True when the pet's horizontal span overlaps the platform."""
    return x < plat.right and x + config.WINDOW_SIZE > plat.left


def find_platform_below(
    x: int,
    y: int,
    vy: float,
    platforms: list[Platform],
) -> Platform | None:
    """
    Returns the highest platform the pet is about to land on (or is snapped to).
    "About to land" means the platform top is within the lookahead window:
        [feet_y - SNAP, feet_y + max(|vy|, 1) + SNAP]
    """
    feet_y = y + config.WINDOW_SIZE
    look = max(1, int(abs(vy))) + config.PLATFORM_SNAP_PX

    best: Platform | None = None
    for plat in platforms:
        if not _h_overlap(x, plat):
            continue
        # Platform must be at or just below the feet
        if plat.top < feet_y - config.PLATFORM_SNAP_PX:
            continue
        if plat.top > feet_y + look:
            continue
        if best is None or plat.top < best.top:
            best = plat
    return best


def find_climb_target(
    x: int,
    y: int,
    walk_dir: int,
    platforms: list[Platform],
) -> Platform | None:
    """
    Returns a platform the pet can climb onto from its current side.

    Conditions:
    - The platform's edge is directly ahead of the pet (within a few px).
    - The platform top is above the pet's feet but within CLIMB_REACH_PX.
    """
    feet_y = y + config.WINDOW_SIZE
    margin = config.WALK_SPEED_PX + 4

    # The leading x-coordinate (just beyond the pet's front edge)
    check_x = (x + config.WINDOW_SIZE + margin) if walk_dir > 0 else (x - margin)

    for plat in platforms:
        if check_x < plat.left or check_x > plat.right:
            continue
        if plat.top >= feet_y:
            continue                          # platform is at or below us
        height_diff = feet_y - plat.top
        if height_diff > config.CLIMB_REACH_PX:
            continue                          # too tall to climb
        return plat
    return None


# ---------------------------------------------------------------------------
# Tick
# ---------------------------------------------------------------------------

def apply_gravity(
    state: PhysicsState,
    platforms: list[Platform],
) -> tuple[PhysicsState, bool]:
    """
    Apply one gravity tick.
    Returns (new_state, landed) where landed=True when the pet hits a platform.
    """
    vy = min(state.vy + config.GRAVITY_PX, config.FALL_TERMINAL_PX)
    new_y = state.y + int(vy)

    plat = find_platform_below(state.x, new_y, vy, platforms)
    if plat is not None:
        snapped_y = plat.top - config.WINDOW_SIZE
        return PhysicsState(state.x, snapped_y, 0.0, plat), True

    return PhysicsState(state.x, new_y, vy, None), False
