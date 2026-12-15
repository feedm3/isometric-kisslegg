"""Which residents and animals react to which passing actor, and how."""

from world_time import WORLD_LOOP_SECONDS

# Preferred seconds per gesture, by resident style. The renderer and the cue
# generator fit each one into the world loop with `fitted_period`.
PERIODS = [
    6.8,
    4.7,
    3.8,
    4.8,
    3.3,
    5,
    4.2,
    3.7,
    4.2,
    2.9,
    3.6,
    4.6,
    3.4,
    3,
    5,
    4.5,
    6,
    3.6,
    7.5,
    4.7,
]
KINDS = ["wave", "lookup", "startle"]
PEOPLE = {"train": "wave", "runner": "wave", "walker": "wave", "glider": "lookup"}
WILDLIFE = {
    "train": "startle",
    "runner": "startle",
    "walker": "startle",
    "glider": "startle",
}
# Hare and fox. The butterflies and the grebes out on the water keep to
# themselves.
REACTIONS = {
    **{style: PEOPLE for style in (*range(12), 16, 17, 18, 19)},
    12: WILDLIFE,
    15: WILDLIFE,
}


def fitted_period(preferred, phase_byte=0):
    """Seconds per gesture: `fitWorldPeriod` in map-clock.ts, rounding as JS does."""
    seconds = preferred * (1 + phase_byte / 2048)
    return WORLD_LOOP_SECONDS / max(1, int(WORLD_LOOP_SECONDS / seconds + 0.5))
