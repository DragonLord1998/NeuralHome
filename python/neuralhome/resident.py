"""Somebody who lives in a home: uses what they are asked to, and finds something to do when left alone.

    resident = Resident(flat, character, load, tell)
    resident.use("sofa", "sit")      walks there, sits down, and gets up again before anything else is done
    resident.walk((x, z))            to a place on the floor
    resident.stop()                  comes to an end with what they do
    resident.live(True)              left alone, they do what there is to do
    resident.visitor = (x, y, z)     the eyes of somebody who visits: now and then they look there

    resident.step(dt)                in every moment, just before the character's own step(dt)

`character` moves the body: docs/character.md lists the few things it has to offer. There is no network and no thread in here: movements come
from `load`, and everything the page has to know goes to `tell`."""

import math
import random

from .day import PAUSE, Day
from .errand import Broken, Errand
from .held import grip_of
from .movements import LATER

ALONE = 6.0  # seconds after the last touch until somebody who lives here goes on with the day
SLEEPS = ("bed_sleep", "sleep_side", "sleep_restless")
DROWSY = 4.0  # seconds until somebody who lies there and is left alone falls asleep
STANDS = 1.5  # seconds until they step out of something they were pushed into
REACH = 2.2  # metres: furniture further away cannot be bumped into
FALLS = 1.8  # metres of floor that somebody needs who is pushed over
SEES = 4.5  # metres: a visitor who is this close is looked at,
IDLE, BUSY = 0.7, 0.25  # so often with nothing else to do, and so often over something,
GLANCE = (2.0, 6.0)  # for so many seconds; then they think again
RISES = 0.4  # metres a second: the floor under the feet after a push in the bath, or out of it


class Resident:
    def __init__(self, flat, character, load, tell=None, missing=(), seed=None):
        """load(wish) gives a movement for one of the wishes in movements.py, None if there is none, or LATER while it is on its way: then it
        is asked again. tell(t=..., ...) hears what happens, docs/character.md says what. missing: (thing, do) of uses nobody has a
        movement for. seed: for the same day again"""
        self.flat, self.character, self.load, self.tell = flat, character, load, tell or (lambda **news: None)
        self.missing, self.day = set(missing), Day(seed)
        self.errand = self.after = None  # what they do now, and what makes the next errand
        self.lift = 0.0  # metres: the floor under the feet is higher than that of the room, in the bath
        self.lowering, self.within = None, None  # where that floor goes to by itself; the use of the bath that they stand in
        self.parts = {}  # (thing, part): 0 to 1, how doors and taps stand. Whoever moves one by hand writes it in here
        self.held = False  # a visitor has a hand on them
        self.visitor = None  # where the eyes of a visitor are, or None; `character.look` is only needed when somebody sets it
        self.eyes = random.Random(seed)  # not the dice of the day: that stays the same, whoever comes
        self.glance, self.meets, self.looks = 0.0, True, False  # seconds until they think again; do they want to look, and do they
        self.evening = self.alive = self.asleep = False
        self.alone = self.stood = self.lies = self.wait = 0.0  # seconds since the last touch, of standing about, of lying in bed, until the next idea
        self.dt, self.moments = 1 / 30, 0

    # ---- what they are asked to do ----
    def use(self, thing, what):
        """thing and what as in the plan: "sofa", "sit"."""
        u = self.flat.use(thing, what)
        if not u or (thing, what) in self.missing:
            raise ValueError("that cannot be done here")
        self.touched()
        self.start(lambda: Errand(self, u))

    def walk(self, at):
        """to the free place closest to (x, z)"""
        x, z = (float(v) for v in self.flat.near(at))
        self.touched()
        self.start(lambda: Errand(self, spot=(x, z)))

    def stop(self):
        self.touched()
        self.start(None)
        if not self.errand and not self.character.busy:
            self.character.play(None)

    def live(self, on):
        self.alive, self.wait = bool(on), 0.5
        if not on and self.errand and self.errand.long is not None:  # what they have begun by themselves
            self.stop()

    def touched(self):
        """somebody asks for something, pushes or holds them: they do not go on by themselves for a while"""
        self.alone = 0.0

    def begin(self):
        """back to where they stand at the beginning, when something is stuck"""
        self.drop()
        self.lift, self.lowering, self.within = 0.0, None, None
        self.character.place(*self.flat.start)

    # ---- errands ----
    def start(self, make):
        """make() gives the next errand, or None for nothing. What goes on now comes to its end first: nobody jumps up from a sofa"""
        self.wait = 0.0
        now = self.errand
        if now and now.sits and not self.character.busy:
            now.leaving, self.after = True, make
            return
        self.drop(quiet=bool(make and getattr(now, "quiet", False)))
        self.after = make

    def drop(self, quiet=False):
        """breaks off what they do"""
        now, self.errand, self.after = self.errand, None, None
        if now:
            now.run.close()
            if not quiet:
                self.tell(t="doing", phase=None)

    def movement(self, wish):
        """for errands: `m = yield from resident.movement(wish)` waits until it is there"""
        while (m := self.load(wish)) is LATER:
            yield
        return m

    @property
    def heard(self):
        """what just happened to the body: [(name, details), ...]"""
        return self.character.events

    @property
    def size(self):
        """metres that one unit of the character's `spot` is long"""
        return getattr(getattr(self.character, "rig", None), "size", 1.0)

    def part(self, thing, part, to, seconds=None):
        """a door, a lamp: moves in the page"""
        self.parts[thing, part] = to
        self.tell(t="part", thing=thing, part=part, to=to, seconds=seconds)

    def act(self, thing, what, phase):
        """whatever moves of a thing while it is used"""
        self.tell(t="act", thing=thing, what=what, phase=phase)

    # ---- a moment ----
    def step(self, dt):
        """dt: seconds"""
        self.dt = dt
        self.alone += dt
        self.moments += 1
        self._tidy()
        self._choose()
        self._go_on()
        if self.lowering is not None:
            self.lift += min(RISES * dt, max(-RISES * dt, self.lowering - self.lift))
            if abs(self.lift - self.lowering) < 1e-3:
                self.lift, self.lowering = self.lowering, None
        if (self.character.busy or self.character.state == "led") and self.moments % 8 == 0:
            self.surround()
        self._rest()
        self._look()

    def _go_on(self):
        """one moment of the errand"""
        if not self.errand and self.after and not self.character.busy:
            make, self.after = self.after, None
            self.errand = make()
        if not self.errand:
            return
        try:
            next(self.errand.run)
            return
        except StopIteration:
            pass
        except Broken as why:
            if str(why):
                self.tell(t="note", text=str(why))
            self.character.then = None
        self.errand = None
        self.wait = self.day.dice.uniform(*PAUSE)
        self.tell(t="doing", phase=None)

    def _tidy(self):
        """After a push they may stand where nobody stands: in the bath, or half in a table. Then they come out by themselves"""
        c = self.character
        x, z, _ = c.place_and_heading
        if self.within and (c.busy or not self.errand):
            out = self._outside(self.flat.things[self.within["thing"]], x, z)
            self.lowering = 0.0 if out else self.within["step"]["y"]
            if out:  # fallen over the edge
                self.within = None
        if self.errand or self.after or self.held or c.busy or c.settling or c.walker.on or c.state != "standing":
            self.stood = 0.0
            return
        self.stood += self.dt
        if self.stood < STANDS:
            return
        near = self.flat.near((x, z))
        if self.within or math.hypot(near[0] - x, near[1] - z) > 0.12:
            if self.within:
                near = self.within["step"]["stand"]
            self.errand = Errand(self, spot=(float(near[0]), float(near[1])))

    @staticmethod
    def _outside(thing, x, z):
        """is this place on the floor beside the thing?"""
        c, s, dx, dz = math.cos(thing["turn"]), math.sin(thing["turn"]), x - thing["at"][0], z - thing["at"][2]
        return abs(c * dx - s * dz) > thing["size"][0] / 2 + 0.1 or abs(s * dx + c * dz) > thing["size"][2] / 2 + 0.1

    def _choose(self):
        """left alone, they do what there is to do"""
        c = self.character
        if not self.alive or self.errand or self.after or c.busy or self.held or self.alone < ALONE:
            return
        self.wait -= self.dt
        if self.wait > 0:
            return
        found = self.day.next(self.possible(), self.evening, self.flat.room_of(c.place_and_heading[:2]))
        if found:
            self.errand = Errand(self, found[0], long=found[1])
        self.wait = 2.0

    def possible(self):
        """what they may do by themselves. Nobody showers in clothes without being asked"""
        return [u for u in self.flat.uses if not u.get("step") and (u["thing"], u["do"]) not in self.missing]

    def _rest(self):
        """falls asleep in bed, and wakes when they get up or are touched"""
        now = self.errand
        in_bed = getattr(now, "phase", None) == "loop" and now.use and now.use["clip"] in SLEEPS
        self.lies = self.lies + self.dt if in_bed else 0.0
        asleep = min(self.lies, self.alone) > DROWSY
        if asleep != self.asleep:
            self.asleep = asleep
            self.tell(t="asleep", on=asleep)

    def _look(self):
        """now and then at the visitor, more often when they have nothing else to do"""
        self.glance -= self.dt
        if self.glance <= 0:
            busy = getattr(self.errand, "phase", None) not in ("go", None)
            self.meets, self.glance = self.eyes.random() < (BUSY if busy else IDLE), self.eyes.uniform(*GLANCE)
        looks = False
        if self.visitor is not None and self.meets and not self.asleep:
            (x, y, z), (px, pz, _) = self.visitor, self.character.place_and_heading
            looks = math.hypot(x - px, z - pz) < SEES
        if looks:
            self.character.look((x, y - self.lift, z))
        elif self.looks:
            self.character.look(None)
        self.looks = looks

    # ---- what they could bump into ----
    @property
    def holding(self):
        """what is in their hands, and the movement it is held for, or None on the way there: for Held.step"""
        e = self.errand
        if not e or not e.holds:
            return None, None
        clip = e.use["clip"]
        if grip_of(self.flat, e.holds, clip).get("taken") == "loop" and e.phase != "loop":
            return None, None
        return e.holds, clip if e.phase in ("in", "loop", "out", "once") else None

    def around(self, at, without=()):
        """boxes close to (x, z), as seen from the floor under their feet: rows of x, y, z, width, height, depth, angle"""
        return self.flat.boxes(at[:2], REACH, True, without)[:, :7] - [0, self.lift, 0, 0, 0, 0, 0]

    def freest(self, ways):
        """Which of these directions (x, y, z) to push them in: where the most floor is free, as far as somebody needs it who falls. Of several
        alike the first"""
        at = self.flat.near(self.character.place_and_heading[:2])
        return max(ways, key=lambda way: self.flat.open_floor(at, (way[0], way[2]), FALLS))

    def surround(self):
        """The character hears what stands around them; call it before a push. What they sit or lie on does not count"""
        x, z, _ = self.character.place_and_heading
        now = self.errand
        without = (now.use["thing"],) if now and now.use and now.sits else ()
        self.character.boxes(self.around((x, z), without))
