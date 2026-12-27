"""What a character does at home: it walks to a thing, uses it, and gets up again before it does anything else.

Every errand is a generator: each `yield` waits for the next moment. That reads like a story, from top to bottom, and can be
broken off anywhere; the `finally` blocks then turn off the tap and put the broom down."""

import math

import numpy as np

from .flat import ASIDE
from .movements import LATER, needs, slid

AHEAD = 1.5  # metres: a door on the way opens when it is this close,
EARLY = 2.4  # and one that swings towards whoever comes sooner
LET = 1.2  # seconds it needs for that
BACK = 1.1  # seconds for a step back out of its way
AJAR = 0.25  # the part of its way that a hand moves a door while one stands before it; the rest is for when nobody is in the way
FADE = 0.5  # seconds from standing into a movement
HURRY = 2.0  # so many times quicker a movement comes to the end of its round when somebody wants something else
CLOSE, TURNED = 0.06, 0.15  # metres and radians: near enough to its place to begin there
WIDE, DOWN = 1.3, 0.12  # metres: a bed for two, and how far below its cushions the head comes to lie
BESIDE = 0.6  # metres: further than this from the usual place a movement does not begin
HAND = 0.5  # so far into the movement of taking something the hand is at it
REACHES, LETS_GO = 0.5, 0.4  # seconds before a hand has quite come, and after it begins to leave: the thing is in it, and is out of it again
STEPS = (1.3, 2.7)  # seconds in which the floor rises while one steps over the edge of the bath
GLIDE = 1.0  # seconds in which a chair goes to the table and back


class Broken(Exception):
    """somebody or something came between: it fell, was held, or cannot get there"""


def level_turn(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Errand:
    quiet = False  # when something else comes at once, it is told that this one is over

    def __init__(self, resident, use=None, spot=None, long=None):
        """resident: who does it, see resident.py. use: one of the flat's uses; spot: only a place on the floor, (x, z) or (x, z, angle).
        long: seconds, None: until it is asked to stop"""
        self.r, self.use, self.spot, self.long = resident, use, spot, long
        self.leaving = False  # somebody wants something else
        self.sits = False  # it cannot walk away at once
        self.phase, self.holds = None, None
        self.tool = None  # what they take in the hand for this movement alone
        self.run = self.story()

    # ---- the story ----
    def story(self):
        r, u = self.r, self.use
        if r.within:
            yield from self.climb_out(r.within)
        if u is None:
            yield from self.go(self.spot)
            return
        moves = dict(needs(u))
        for q in moves.values():
            r.load(q)  # they can come while it walks there
        thing, name = u["thing"], u.get("holds")
        if name == "blanket" and any(p["id"] == "blanket" for p in r.flat.things[thing]["parts"]):
            name = None  # the one on this bed moves by itself; the thing of that name lies on the sofa
        if "take" in moves:
            yield from self.go(u["fetch"], on=True)
            yield from self.once(moves["take"], u["fetch"], half=lambda: self.hold(name))
        try:
            if "over" in moves:
                yield from self.go(u["step"]["stand"], on=True)
                r.within = u
                yield from self.over(moves["over"], u["step"]["stand"], 0.0, u["step"]["y"])
                yield from self.inside(*u["stand"])  # whoever lies down turns first
                yield from self.main(u, moves["main"])
                yield from self.climb_out(u)
            elif any(a[:2] == [thing, "leaf"] for a in u.get("acts", ())) and (clear := self.clear(thing, u["stand"])):
                yield from self.door(u, moves["main"], [*clear, u["stand"][2]])
            else:
                u = dict(u, stand=(yield from self.fitting(u["stand"], moves["main"])))
                yield from self.go(u["stand"], on=True)
                self.tool = name if "take" not in moves else None
                yield from self.main(u, moves["main"])
            if "take" in moves and not self.leaving:
                yield from self.go(u["fetch"], on=True)
                yield from self.once(moves["take"], u["fetch"], half=lambda: self.hold(None))
        finally:
            self.hold(None)
            r.tell(t="after", thing=thing)

    def fitting(self, stand, wish):
        """Where a movement that was made for another seat has to begin so that it ends on this one. For one made to measure that is the
        place itself"""
        r, waited = self.r, 0.0
        while (m := r.load(wish)) is LATER and waited < 1.0:  # if it takes longer we go ahead
            waited += r.dt
            yield
        m = None if m is LATER else m
        lies, on = self.use.get("lie") and self.use["seat"], [a[0] for a in self.use.get("acts", ()) if a[1] == "blanket"] or [self.use["thing"]]
        t = r.flat.things[on[0]]  # a book is read in the bed whose blanket moves
        if lies and t["kind"] == "bed" and t["size"][0] > WIDE:  # two cushions stand on the pillows, so one lies a little further down
            stand = [stand[0] - DOWN * math.sin(lies[3]), stand[1] - DOWN * math.cos(lies[3]), stand[2]]
        want, have = wish.get("seat"), m and m.about.get("seat")
        if want is None and "touch" in wish and m and m.about.get("touch"):
            want, have = wish["touch"], m.about["touch"][0]["at"]
        if not want or not have:
            return stand
        left, ahead, a = want[0] - have[0], want[2] - have[2], stand[2]
        x, z = stand[0] + left * math.cos(a) + ahead * math.sin(a), stand[1] - left * math.sin(a) + ahead * math.cos(a)
        near = r.flat.near((x, z))
        if math.hypot(left, ahead) > BESIDE or math.hypot(near[0] - x, near[1] - z) > 0.05:  # no room to stand there
            return stand
        return [x, z, a]

    def climb_out(self, u):
        """over the edge of the bath, back to the floor of the room"""
        r = self.r
        stand, high = u["step"]["stand"], u["step"]["y"]
        x, z, a = stand[0] + 0.65 * math.sin(stand[2]), stand[1] + 0.65 * math.cos(stand[2]), stand[2]
        yield from self.inside(x, z, a)
        yield from self.over(dict(needs(u))["back"], [x, z, a], high, 0.0)
        r.within = None

    def inside(self, x, z, a):
        """to a place in the bath, if they are not there; no way leads through it"""
        e = self.r.character
        yield from self.wait_up()
        at = e.place_and_heading
        if math.hypot(at[0] - x, at[1] - z) > 0.1 or abs(level_turn(at[2] - a)) > 0.2:
            e.boxes([])
            e.walk([[x, z]], a)
            yield
            while e.walker.on:
                yield

    def clear(self, door, at):
        """where one stands while this door swings, if it swings towards this place"""
        return self.r.flat.aside(door, at[:2])

    # ---- on the way ----
    def go(self, stand, on=False):
        """To a place on the floor, through doors that open in time. on: a movement begins there, so nobody waits until the feet stand side
        by side; the fade into it does that"""
        r, e = self.r, self.r.character
        self.say("go")
        tries = 0
        while True:
            x, z, a = e.place_and_heading
            to = [float(v) for v in stand[:2]]
            face = stand[2] if len(stand) > 2 else None
            if math.hypot(to[0] - x, to[1] - z) < 0.04 and (face is None or abs(level_turn(face - a)) < 0.12) and not e.busy:
                return
            way = r.flat.way((x, z), to)
            if way is None:
                raise Broken(f"There is no way to {self.name()}")
            doors = self.ahead(way)
            yield from self.wait_up()
            if late := [d for d in doors if d[2] and math.hypot(x - d[1][0], z - d[1][1]) < EARLY]:
                yield from self.make_room(late[0][0], (x, z))
                continue
            e.boxes([])  # the way leads round everything already
            e.walk(way[1:] if len(way) > 1 else way, face)
            while True:
                yield
                x, z, a = e.place_and_heading
                if on and math.hypot(to[0] - x, to[1] - z) < CLOSE and abs(level_turn(face - a)) < TURNED and not e.busy:
                    return
                for d in list(doors):
                    if math.hypot(x - d[1][0], z - d[1][1]) < (EARLY if d[2] else AHEAD):
                        r.part(d[0], "leaf", 1.0, 1.0)
                        doors.remove(d)
                heard = dict(r.heard)
                if "arrived" in heard:
                    if heard["arrived"]["short"] < 0.2:
                        return
                    break
                if "interrupted" in heard or e.busy:
                    yield from self.wait_up()
                    break
                if e.state == "led":
                    raise Broken
            tries += 1
            if tries > 6:
                raise Broken(f"It does not get to {self.name()}")

    def wait_up(self):
        """until it stands on its own feet"""
        e = self.r.character
        while e.busy or e.settling:
            yield

    def rest(self, seconds):
        """stands and waits"""
        t = 0.0
        while t < seconds:
            t += self.r.dt
            yield

    def ahead(self, way):
        """the shut doors across a way: [name, where it is, does it swing towards us?]"""
        r, out = self.r, []
        for t in r.flat.things.values():
            if not any(p["id"] == "leaf" for p in t["parts"]) or r.parts.get((t["id"], "leaf"), 0.0) > 0.9:
                continue
            at = np.array([t["at"][0], t["at"][2]])
            for p, q in zip(way, way[1:]):
                d = q - p
                s = np.clip((at - p) @ d / max(d @ d, 1e-9), 0, 1)
                if np.hypot(*(p + d * s - at)) < 0.6:
                    out.append((t["id"], at, r.flat.swings(t["id"], way[0]) is not None))
                    break
        return out

    def make_room(self, door, at):
        """it swings towards us, and we are close: a step back if we stand in its way, and then we wait for it"""
        r, e = self.r, self.r.character
        (px, pz), wide = r.flat.swings(door, at)
        back = self.clear(door, at)
        if back and math.hypot(at[0] - px, at[1] - pz) < wide + ASIDE - 0.05:
            e.walk([back], None)
            while e.walker.on:
                yield
        r.part(door, "leaf", 1.0, 1.0)
        yield from self.rest(LET)

    def door(self, u, wish, clear):
        """Opens or shuts a door that swings towards whoever stands there. With the hand on it, it only moves a little; the rest of its way
        it goes while nobody stands in its arc. clear: a place outside of it"""
        r, e, stand, thing = self.r, self.r.character, u["stand"], u["thing"]
        _, _, _, begin, end, to = next(a for a in u["acts"] if a[1] == "leaf")
        if to < 0.5 and r.parts.get((thing, "leaf"), 0.0) > AJAR:
            yield from self.go(clear)
            r.part(thing, "leaf", AJAR, LET)
            yield from self.rest(LET)
        yield from self.go(stand, on=True)
        _, now = yield from self.play(wish, stand)
        self.say("once")
        t = 0.0
        while e.now is now:
            if begin is not None and now.t > begin:
                r.part(thing, "leaf", AJAR if to > 0.5 else 0.0, 0.6 * (end - begin))
                begin = None
            yield from self.watch(now, t)
            t += r.dt
        if to > 0.5:
            way = self.go(clear)
            for t, _ in enumerate(way):
                if t == round(BACK / r.dt):  # it follows whoever steps back
                    r.part(thing, "leaf", 1.0, LET)
                yield
            r.part(thing, "leaf", 1.0, LET)

    # ---- at the thing ----
    def play(self, wish, stand, fade=FADE):
        """a movement made to measure begins here"""
        r, e = self.r, self.r.character
        m = yield from r.movement(wish)
        if m is None:
            raise Broken(f"The movement for {self.name()} is not there")
        e.play(m, fade=fade)
        size, begun = r.size, e.spot
        aim = (stand[0] / size, stand[1] / size, begun[2] + level_turn(stand[2] - begun[2]))
        self.home = lambda t: tuple(a + (b - a) * ease(t / 0.5) for a, b in zip(begun, aim))  # the last centimetres
        return m, e.now

    def watch(self, now, t):
        """one moment of a movement"""
        r, e = self.r, self.r.character
        if t <= 0.6:
            e.spot = self.home(t)
        yield
        ended = e.now is now or now.leaving or any(name == "done" for name, _ in r.heard)
        if e.busy or not ended or e.walker.on:
            e.then = None  # it does not go on by itself with half a movement
            raise Broken

    def once(self, wish, stand, half=None):
        """a movement from its beginning to its end; `half` is called when the hand is there"""
        r, e = self.r, self.r.character
        m, now = yield from self.play(wish, stand)
        t, long = 0.0, m.seconds
        while e.now is now:
            if half and now.t > HAND * long:
                half()
                half = None
            yield from self.watch(now, t)
            t += r.dt
        if half:
            half()

    def over(self, wish, stand, a, b):
        """over the edge of the bath: the floor there is higher"""
        r, e = self.r, self.r.character
        self.sits = True
        _, now = yield from self.play(wish, stand, fade=0.3)
        t = 0.0
        while e.now is now:
            u = ease((now.t - STEPS[0]) / (STEPS[1] - STEPS[0]))
            r.lift = a + (b - a) * u
            yield from self.watch(now, t)
            t += r.dt
        r.lift = b
        self.sits = b > 0

    def main(self, u, wish):
        """in, round and round, out"""
        r, e = self.r, self.r.character
        stand, thing, do = u["stand"], u["thing"], u["do"]
        high = self.sits
        e.boxes(r.around(stand, without=(thing,)))
        m, now = yield from self.play(wish, stand)
        parts, fps, t, spent = m.parts, m.fps, 0.0, 0.0
        if any(a[2] == "once" for a in u.get("acts", ())):
            r.act(thing, do, "once")
        lies = self.tool in r.flat.things  # it stands there and is taken when the hand has come; a pen comes out of a pocket
        if "loop" not in parts:
            self.say("once")
            touch = (m.about.get("touch") or [{}])[0]
            a, b = touch.get("start", 0.0) if do == "take" else 0.0, m.seconds if do == "take" else touch.get("end", m.seconds)
            while e.now is now:
                if self.tool:
                    self.hold(self.tool if a <= now.t <= b else None)
                yield from self.watch(now, t)
                t += r.dt
            return
        a, b = (k / fps for k in parts["loop"])
        self.sits = True
        self.say("in")
        r.act(thing, do, "in")
        table = u["seat"] if u.get("seat0") and u.get("seat") else None
        out = False
        try:
            while now.t < a and not (now.leaving and self.leaving):
                if self.tool and (not lies or now.t > a - REACHES):
                    self.hold(self.tool)
                yield from self.watch(now, t)
                t += r.dt
                if self.leaving and not u.get("seat") and now.t < 0.6:
                    now.leaving = True
            if self.tool:
                self.hold(self.tool)
            self.say("loop")
            r.act(thing, do, "loop")
            if table:
                yield from self.slide(now, stand, u["seat0"], table, 0.0, 1.0)
            while not self.leaving and (self.long is None or spent < self.long):
                yield from self.watch(now, 9.0)
                spent += r.dt
            self.say("out")
            r.act(thing, do, "out")
            out = True
            for _ in range(round(self.covered(u) / r.dt)):  # first the blanket, then the legs
                yield from self.watch(now, 9.0)
            if table:
                yield from self.slide(now, stand, u["seat0"], table, 1.0, 0.0)
            e.play(None)
            while e.now is now:
                if now.t < b:  # nobody waits for the end of a long round
                    now.t = min(b, now.t + HURRY * r.dt)
                if self.tool and lies and now.t > b + LETS_GO:
                    self.hold(None)
                yield from self.watch(now, 9.0)
        finally:
            if not out:
                r.act(thing, do, "out")
            self.sits = high

    def covered(self, u):
        """seconds until a blanket is out of the way"""
        return max((end for _, part, phase, _, end, _ in u.get("acts", ()) if part == "blanket" and phase == "out"), default=0.0)

    def slide(self, now, stand, seat0, seat, a, b):
        """the chair goes to the table with whoever sits on it: the feet stand as they stood to the seat"""
        r, e = self.r, self.r.character
        size, t = r.size, 0.0
        begin = e.spot[2] - slid(stand, seat0, seat, a)[2]
        while t < GLIDE:
            t += r.dt
            x, z, way = slid(stand, seat0, seat, a + (b - a) * ease(t / GLIDE))
            e.spot = (x / size, z / size, begin + way)
            yield from self.watch(now, 9.0)

    # ---- for the page ----
    def hold(self, name):
        self.holds = name

    def name(self):
        u = self.use
        return "this place" if u is None else self.r.flat.things[u["thing"]]["name"].lower()

    def say(self, phase):
        self.phase = phase
        u = self.use
        self.r.tell(t="doing", phase=phase, thing=u and u["thing"], what=u and u["do"], label=u and u["label"])
