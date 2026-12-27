"""The simplest character that can live in a home (docs/character.md): no body and no balance, only where it stands and what it does."""

import math
from types import SimpleNamespace

PACE, TURNS = 1.3, 4.0  # metres and radians a second
DOWN = 1.5  # seconds after a push until it stands again


def level(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Now:
    """a movement that is going on: once to its end, or round and round in its loop until it is asked to leave"""

    def __init__(self, motion):
        self.motion, self.t, self.leaving = motion, 0.0, False


class Somebody:
    def __init__(self):
        self.x = self.z = self.a = 0.0
        self.now = self.then = None
        self.events, self.coming = [], []
        self.walker = SimpleNamespace(on=False)
        self.way, self.facing = [], None
        self.down, self.settling = 0.0, False
        self.things = None  # the boxes it was told of last
        self.seen = []  # where it was told to look

    # ---- what a Resident asks for ----
    def place(self, x, z, a):
        self.x, self.z, self.a = float(x), float(z), float(a)

    @property
    def place_and_heading(self):
        return self.x, self.z, self.a

    @property
    def spot(self):
        return self.x, self.z, self.a

    @spot.setter
    def spot(self, spot):
        self.place(*spot)

    @property
    def busy(self):
        return self.down > 0

    @property
    def state(self):
        return "falling" if self.busy else "walking" if self.walker.on else "acting" if self.now else "standing"

    def walk(self, points, facing=None):
        self.way, self.facing, self.now = [(float(p[0]), float(p[1])) for p in points], facing, None
        self.walker.on = True

    def boxes(self, rows):
        self.things = rows

    def look(self, at):
        self.seen.append(at)

    def play(self, motion, fade=0.5):
        if motion is not None:
            self.now, self.walker.on = Now(motion), False
        elif self.now:
            self.now.leaving = True

    # ---- a moment ----
    def push(self, dx=0.0, dz=0.0):
        self.x, self.z = self.x + dx, self.z + dz
        self.down, self.now, self.walker.on = DOWN, None, False
        self.coming.append(("interrupted", {}))

    def step(self, dt):
        self.events, self.coming = self.coming, []
        self.settling = 0 < self.down <= dt
        self.down = max(0.0, self.down - dt)
        if self.walker.on:
            self._walk(dt)
        if self.now:
            m, now = self.now.motion, self.now
            now.t += dt
            if "loop" in m.parts and not now.leaving:
                a, b = (k / m.fps for k in m.parts["loop"])
                if now.t >= b:
                    now.t -= b - a
            if now.t >= m.seconds:
                self.now = None
                self.events.append(("done", {}))

    def _walk(self, dt):
        if self.way:
            x, z = self.way[0]
            far, go = math.hypot(x - self.x, z - self.z), PACE * dt
            if far > 1e-6:
                self.a = math.atan2(x - self.x, z - self.z)
            if far > go:
                self.x, self.z = self.x + (x - self.x) * go / far, self.z + (z - self.z) * go / far
                return
            self.x, self.z = x, z
            self.way.pop(0)
            return
        left = 0.0 if self.facing is None else level(self.facing - self.a)
        self.a += max(-TURNS * dt, min(TURNS * dt, left))
        if abs(left) < TURNS * dt:
            self.walker.on = False
            self.events.append(("arrived", {"short": 0.0}))
