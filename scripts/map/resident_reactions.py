"""Which residents and animals react to which passing actor, and how."""

import math
from dataclasses import dataclass, replace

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
    # Gardeners wave to the pilot. The sweeper shades their eyes with
    # the same gesture used when the sailplanes pass.
    **{
        style: {**PEOPLE, "biplane": "lookup" if style == 2 else "wave"}
        for style in range(12)
    },
    **{style: PEOPLE for style in (16, 17, 18, 19)},
    12: WILDLIFE,
    15: WILDLIFE,
}


def fitted_period(preferred, phase_byte=0):
    """Seconds per gesture: `fitWorldPeriod` in map-clock.ts, rounding as JS does."""
    seconds = preferred * (1 + phase_byte / 2048)
    return WORLD_LOOP_SECONDS / max(1, int(WORLD_LOOP_SECONDS / seconds + 0.5))


# Share of a reaction before the pose is fully raised, and where it relaxes.
# Share of a window at which each kind of pose is fully raised and at which
# it starts to relax. People turn to an event and away from it at their
# leisure. An animal is up in an instant and settles warily.
SHAPE = {"wave": (0.18, 0.76), "lookup": (0.18, 0.76), "startle": (0.07, 0.66)}
REACTION_FRAMES = 32


def smooth(value):
    value = min(1.0, max(0.0, value))
    return value * value * (3 - 2 * value)


@dataclass(frozen=True)
class Cue:
    """One instant of a reaction: its kind, where it comes from and how far along."""

    kind: str
    side: int  # -1 the event is to the left on screen, 1 to the right
    t: float  # 0 at the rest pose that opens the window, 1 at the one closing it

    @property
    def raised(self):
        """0 at rest, 1 while the figure attends to the event."""
        rise, relax = SHAPE[self.kind]
        return min(smooth(self.t / rise), smooth((1 - self.t) / (1 - relax)))

    @property
    def swing(self):
        """Side-to-side beat of a greeting hand, still at both ends."""
        rise, relax = SHAPE[self.kind]
        return math.sin(math.tau * 5 * (self.t - rise) / (relax - rise)) * self.raised

    def after(self, delay):
        """The same cue for a companion who notices a moment later."""
        return replace(self, t=max(0.0, (self.t - delay) / (1 - delay)))


def code(kind, side):
    """Row of a reaction sheet and third number of a published window."""
    return 2 * KINDS.index(kind) + (side > 0)


def noticing(cue, hands, *, facing=1, free=(0, 1), lean=0.0, gaze=0.0, reach=1.0):
    """Keywords for `person` so that a figure greets or looks up at a cue.

    `hands` are the pose's own two hands and `free` lists those that may let
    go of their work. Without a cue, or at its first instant, the figure is
    exactly as its gesture left it, so a reaction strip joins without a jump.
    The arm on the event's side rises, or the other one above the head if
    that side is busy. The head turns to the event and the body leans a
    little: towards a greeting, back for a look into the sky. A figure
    beside the edge of its garden keeps the greeting closer with `reach`.
    """
    if cue is None:
        return {"hands": hands, "lean": lean, "gaze": gaze, "turn": 1}
    raised = cue.raised
    towards = cue.side * facing  # the event's side in the figure's own frame
    turn = -1 if towards < 0 and raised > 0.5 else 1
    hands = list(hands)
    if cue.kind == "lookup":
        # Shade the eyes with the hand in front of the face.
        front = turn
        order = (1, 0) if front > 0 else (0, 1)
        target = (0.74 * front, -5.72)
        lean -= 0.34 * raised * cue.side
        gaze -= 0.15 * raised
    else:
        order = (1, 0) if towards > 0 else (0, 1)
        target = None
        lean += 0.14 * raised * cue.side * reach
    index = next((i for i in order if i in free), None)
    if index is not None:
        if target is None:
            out = 1 if index else -1
            if out == towards:
                target = (
                    out * reach * (1.7 + 0.42 * cue.swing),
                    -5.6 + 0.12 * abs(cue.swing),
                )
            else:  # only the far hand is free: wave it above the head
                target = (out * (0.9 - 0.5 * cue.swing), -6.4)
        rest = hands[index]
        hands[index] = tuple(a + (b - a) * raised for a, b in zip(rest, target))
    return {"hands": tuple(hands), "lean": lean, "gaze": gaze, "turn": turn}
