# --- Window ---
WINDOW_SIZE = 128          # sprite canvas size in pixels
TICK_MS = 33               # ~30 FPS

# --- Physics ---
GRAVITY_PX = 4             # pixels added to vy per tick
WALK_SPEED_PX = 2          # horizontal pixels per tick
CLIMB_SPEED_PX = 3         # vertical pixels per tick while climbing
FALL_TERMINAL_PX = 18      # maximum fall speed
PLATFORM_SNAP_PX = 10      # snap to platform if feet are within this range
CLIMB_REACH_PX = 80        # max height difference to attempt a side-climb

# --- Animation ---
CROSSFADE_FRAMES = 6       # blend frames between state transitions

# --- Behavior ---
BEHAVIOR_INTERVAL_MS = 4000
WALK_DURATION_TICKS = 50   # how many ticks a walk lasts
SIT_CHANCE = 0.30          # probability of sitting after climbing onto a window

# --- World sensor ---
MIN_PLATFORM_WIDTH = 150   # ignore windows narrower than this (px)
PLATFORM_CACHE_TTL = 0.5   # seconds between EnumWindows calls
