from enum import Enum


class State(Enum):
    IDLE   = "idle"
    WALK   = "walk"
    FALL   = "fall"
    LAND   = "land"    # one-shot: plays once then → IDLE
    CLIMB  = "climb"
    SIT    = "sit"
    CLICK  = "click"   # one-shot: plays once then → FALL
    DRAG   = "drag"
