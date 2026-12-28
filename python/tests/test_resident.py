"""python -m unittest discover python/tests     Somebody lives in both homes: uses everything, is disturbed, and is left alone."""

import json
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
from neuralhome import LATER, Flat, Resident, needs  # noqa: E402
from neuralhome.movements import seen_from  # noqa: E402
from somebody import Somebody  # noqa: E402

HOME = HERE.parents[2] / "home"
LYING = json.loads((HERE.parents[2] / "tests" / "lying.json").read_text())  # how much room both example characters take
DT = 1 / 30


def movement(wish, once=False):
    """one made to measure: 2 s in, 2 s round and round, 2 s out; or 3 s from beginning to end"""
    about = {"seat": wish.get("seat"), "touch": [{"at": wish["touch"]}] if "touch" in wish else None}
    if once:
        return SimpleNamespace(seconds=3.0, fps=30, parts={}, about=about)
    return SimpleNamespace(seconds=6.0, fps=30, parts={"loop": (60, 120)}, about=about)


class Life:
    """a home with somebody in it, and what was told of them"""

    def __init__(self, home="flat", load=None, **more):
        self.flat, self.body, self.news, self.time = Flat(HOME / f"{home}.json"), Somebody(), [], 0.0
        self.once = {u["clip"] for u in self.flat.uses for a in u.get("acts", ()) if a[2] == "once"} | {"lamp_touch", "pick_up"}
        steps = {u["step"]["clip"] for u in self.flat.uses if u.get("step")}
        make = load or (lambda wish: movement(wish, wish["clip"] in self.once | steps))
        self.r = Resident(self.flat, self.body, make, lambda **m: self.news.append((self.time, m)), **more)
        self.body.place(*self.flat.start)

    def moment(self):
        self.r.step(DT)
        self.body.step(DT)
        self.time += DT

    def until(self, ready, most=60.0):
        """seconds until ready(), or None"""
        begin = self.time
        while self.time < begin + most:
            self.moment()
            if ready():
                return self.time - begin
        return None

    def told(self, kind, key="phase"):
        return [m[key] for _, m in self.news if m["t"] == kind]

    def phase(self):
        return getattr(self.r.errand, "phase", None)

    def idle(self):
        return not self.r.errand and not self.r.after


class Uses(unittest.TestCase):
    def test_everything(self):
        """each use from where the last one ended: it goes there, does it in the right order, ends in time and holds nothing any more"""
        for home in ("flat", "cabin"):
            life = Life(home)
            for u in life.flat.uses:
                with self.subTest(f"{home}: {u['thing']} {u['do']}"):
                    life.news.clear()
                    life.r.use(u["thing"], u["do"])
                    self.assertIsNotNone(life.until(lambda: life.phase() in ("loop", "once"), 60), life.news[-3:])
                    at = life.body.place_and_heading[:2]
                    self.assertLess(math.dist(at, u["seat"][0:3:2] if u.get("seat") else u["stand"][:2]), 1.3)
                    life.until(lambda: False, 1.0)
                    life.r.stop()
                    self.assertIsNotNone(life.until(life.idle, 60))
                    acts, phases = life.told("act"), {a[2] for a in u.get("acts", ()) if a[1] != "leaf"}  # a door is moved by a hand
                    self.assertTrue(phases <= set(acts), (phases, acts))
                    self.assertIn(acts, ([], ["once"], ["in", "loop", "out"]))
                    self.assertEqual(life.told("doing")[-1], None)
                    self.assertFalse(life.told("note", "text"))
                    self.assertEqual((life.r.lift, life.r.within), (0.0, None))
                    self.assertTrue(life.flat.is_free(life.flat.near(life.body.place_and_heading[:2])))

    def test_what_is_needed(self):
        """the wishes: seen from where one stands, and the same for the same use"""
        flat = Flat(HOME / "flat.json")
        for u in flat.uses:
            wishes = needs(u)
            self.assertEqual(wishes, needs(u))
            self.assertEqual(wishes[-1][0], "main")
            self.assertEqual(wishes[-1][1]["clip"], u["clip"])
            if u.get("seat"):
                left, up, ahead = wishes[-1][1]["seat"]
                self.assertLess(math.hypot(left, ahead), 1.6)
                floor = u["step"]["y"] if u.get("step") else 0  # heights count from there
                self.assertAlmostEqual(up, (u.get("seat0") or u["seat"])[1] - floor, delta=0.006)
        self.assertEqual([k for k, _ in needs(flat.use("bathtub", "shower"))][:2], ["over", "back"])

    def test_what_cannot_be_done(self):
        life = Life(missing=[("sofa", "sit")])
        for thing, what in (("sofa", "sit"), ("sofa", "fly"), ("nobody", "sit")):
            with self.assertRaises(ValueError):
                life.r.use(thing, what)
        self.assertTrue(life.idle())

    def test_the_chair_goes_to_the_table(self):
        life = Life()
        u = next(u for u in life.flat.uses if u.get("seat0") and u.get("seat"))
        life.r.use(u["thing"], u["do"])
        life.until(lambda: life.phase() == "loop")
        a = life.body.place_and_heading
        life.until(lambda: False, 1.5)
        b = life.body.place_and_heading
        far = math.hypot(u["seat"][0] - u["seat0"][0], u["seat"][2] - u["seat0"][2])
        self.assertAlmostEqual(math.dist(a[:2], b[:2]), far, delta=0.02 + 0.8 * abs(u["seat"][3] - u["seat0"][3]))
        life.r.stop()
        life.until(life.idle)
        self.assertLess(math.dist(life.body.place_and_heading[:2], u["stand"][:2]), 0.02)

    def test_the_hand_works_at_the_table(self):
        """what is touched from a chair that moves is told as somebody sees it who sits at the table, not as they saw it when they came"""
        for home in ("flat", "cabin"):
            life = Life(home)
            for u in life.flat.uses:
                if not (u.get("seat0") and u.get("seat") and u.get("touch")):
                    continue
                with self.subTest(f"{home}: {u['thing']} {u['do']}"):
                    life.r.use(u["thing"], u["do"])
                    life.until(lambda: life.phase() == "loop")
                    life.until(lambda: False, 1.5)
                    left, up, ahead = touch = dict(needs(u))["main"]["touch"]
                    self.assertLess(math.dist(touch, seen_from(life.body.place_and_heading, u["touch"])), 0.02)
                    self.assertLess(abs(left), 0.3)
                    self.assertTrue(0 < ahead < 0.4, touch)
                    life.r.stop()
                    life.until(life.idle)

    def test_something_is_fetched_and_put_back(self):
        life = Life()
        u = next(u for u in life.flat.uses if u.get("fetch") and u.get("holds"))
        held = set()
        life.r.use(u["thing"], u["do"])
        life.until(lambda: held.add(life.r.errand.holds) or life.phase() == "loop")
        self.assertEqual(life.r.errand.holds, u["holds"])
        life.r.stop()
        life.until(life.idle)
        self.assertEqual(life.told("after", "thing"), [u["thing"]])

    def test_it_is_in_the_hand_only_while_it_is_used(self):
        """a cup stays on the table until the hand has come, and is back there before the hand leaves"""
        life = Life()
        u = next(u for u in life.flat.uses if u.get("holds") in life.flat.things and not u.get("fetch") and u["clip"] not in life.once)
        life.r.use(u["thing"], u["do"])
        self.assertEqual(life.r.holding, (None, None))
        life.until(lambda: life.phase() == "in")
        life.until(lambda: life.r.holding[0])
        self.assertTrue(1.4 < life.body.now.t < 1.7, "half a second before the hand is there")
        self.assertEqual(life.r.holding, (u["holds"], u["clip"]))
        life.r.stop()
        life.until(lambda: life.phase() == "out")
        life.until(lambda: not life.r.holding[0])
        self.assertTrue(life.body.now and 4.3 < life.body.now.t < 4.6)

    def test_what_two_hands_reach_for_waits_until_both_are_there(self):
        """a coat hangs on its hook while the hands come, and again when they leave it: its grip says that it is taken for the loop only"""
        life = Life()
        for do in ("jacket", "pillow"):
            u = next(u for u in life.flat.uses if u["do"] == do)
            with self.subTest(do):
                held = {}
                life.r.use(u["thing"], do)
                look = lambda: held.setdefault(life.phase(), set()).add(life.r.holding)
                life.until(lambda: look() or life.phase() == "loop")
                life.until(look, 1.0)
                life.r.stop()
                life.until(lambda: look() or life.idle())
                self.assertEqual(held.pop("loop") - {(None, None)}, {(u["holds"], u["clip"])})
                self.assertIn("in", held)
                self.assertIn("out", held)
                self.assertEqual(set().union(*held.values()), {(None, None)})

    def test_a_seat_is_behind_whoever_sits_down(self):
        """a movement knows where the seat is, but not that it is turned: only who lies down turns, and who has no movement so far"""
        for home in ("flat", "cabin"):
            for u in Flat(HOME / f"{home}.json").uses:
                seat = u.get("seat0") or u.get("seat")
                if seat and not u.get("lie") and u["clip"] not in ("bed_jump", "bed_bounce"):
                    self.assertAlmostEqual(math.remainder(seat[3] - u["stand"][2], 2 * math.pi), 0, delta=0.01, msg=u["clip"])

    def test_whoever_lies_goes_through_no_wall(self):
        """both example characters in the bath, in every bed and on the sofa: the head is at the end that is meant for it, and the feet are too"""
        clips = set()
        for home in ("flat", "cabin"):
            flat = Flat(HOME / f"{home}.json")
            for u in flat.uses:
                if not u.get("lie") or u["clip"] not in LYING:
                    continue
                clips.add(u["clip"])
                t = flat.things[next((a[0] for a in u.get("acts", ()) if a[1] == "blanket"), u["thing"])]
                (sx, high, sz, to), way = u["seat"], u["stand"][2]
                side = -1 if dict(needs(u))["main"].get("head") == "right" else 1

                def there(left, ahead, sx=sx, sz=sz, way=way, side=side, t=t):
                    """from where they stood to the middle of the thing: along its width and its depth"""
                    x, z = sx + side * left * math.cos(way) + ahead * math.sin(way), sz - side * left * math.sin(way) + ahead * math.cos(way)
                    x, z, a = x - t["at"][0], z - t["at"][2], t["turn"]
                    return x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)

                for who, body in LYING[u["clip"]].items():
                    with self.subTest(f"{home}: {u['thing']} {u['do']}, {who}"):
                        (x, _, z), a = body["head"], way
                        x, z = side * x * math.cos(a) + z * math.sin(a), -side * x * math.sin(a) + z * math.cos(a)
                        self.assertGreater((x * math.sin(to) + z * math.cos(to)) / math.hypot(x, z), 0.9)
                        for low, x0, x1, z0, z1 in body["slices"]:
                            wide, deep = t["size"][0] / 2, t["size"][2] / 2
                            if t["kind"] == "bath":  # an elbow may touch its wall, which is 8 cm thick
                                if high + low > t["size"][1]:
                                    continue
                                half, k = flat.plan["water"]["bath"]["half"], min(1, max(0, (high + low + 0.06 - 0.16) / 0.17))
                                wide, deep = (half[0][i] + (half[1][i] - half[0][i]) * k + (0, 0.035)[i] for i in (0, 1))
                            elif t["kind"] == "bed":
                                wide = 9.0  # there is only air beside it
                            for x, z in (there(x, z) for x in (x0, x1) for z in (z0, z1)):
                                self.assertTrue(abs(x) < wide and abs(z) < deep, (round(high + low, 2), round(x, 2), round(z, 2)))
        self.assertEqual(clips, set(LYING))

    def test_into_the_bath(self):
        """they step in, turn round, and only then lie down, with the hips on its floor; and they come out again"""
        life = Life()
        u = life.flat.use("bathtub", "bathe")
        life.r.use("bathtub", "bathe")
        self.assertIsNotNone(life.until(lambda: life.phase() == "in"))
        self.assertAlmostEqual(life.r.lift, u["step"]["y"])
        life.until(lambda: life.phase() == "loop")
        x, z, a = life.body.place_and_heading
        self.assertLess(math.hypot(x - u["stand"][0], z - u["stand"][1]), 0.02)
        self.assertAlmostEqual(math.remainder(a - u["stand"][2], 2 * math.pi), 0, delta=0.05)
        left, up, ahead = dict(needs(u))["main"]["seat"]
        self.assertEqual((abs(left), abs(up)), (0, 0))
        self.assertLess(ahead, 0)
        life.r.stop()
        self.assertIsNotNone(life.until(life.idle, 30))
        self.assertEqual((life.r.lift, life.r.within), (0, None))

    def test_over_the_edge_of_the_bath(self):
        life, high = Life(), []
        life.r.use("bathtub", "shower")
        life.until(lambda: high.append(life.r.lift) or life.phase() == "loop")
        self.assertAlmostEqual(high[-1], 0.125, 3)
        self.assertLess(max(np.diff(high)), 0.02)  # the floor rises softly
        life.body.push()  # it stands up again in the bath, and climbs out by itself
        self.assertIsNotNone(life.until(lambda: life.r.within is None, 30))
        self.assertIsNotNone(life.until(lambda: life.idle() and life.r.lift == 0, 30))


class Doors(unittest.TestCase):
    def leaf(self, life, name):
        """least distance from somebody to the leaf of this door as it moves"""
        t = life.flat.things[name]
        p = next(p for p in t["parts"] if p["id"] == "leaf")
        if p["kind"] != "hinge":
            return 9.0
        (px, _, pz), dx, dz = p["pivot"], t["at"][0] - p["pivot"][0], t["at"][2] - p["pivot"][2]
        dx, dz = (np.sign(dx), 0.0) if abs(dx) > abs(dz) else (0.0, np.sign(dz))
        a = p["from"] + (p["to"] - p["from"]) * self.open.get(name, 0.0)
        w = np.array([dx * math.cos(a) + dz * math.sin(a), dz * math.cos(a) - dx * math.sin(a)])
        d = np.array(life.body.place_and_heading[:2]) - [px, pz]
        return float(np.hypot(*(d - w * np.clip(d @ w, 0, t["size"][0]))))

    def walk(self, life):
        """plays the page: a door goes where it is told to in its time"""
        going, least, passed = {}, 9.0, set()
        self.open = {}
        for _ in range(int(90 / DT)):
            seen = len(life.news)
            life.moment()
            for _, m in life.news[seen:]:
                if m["t"] == "part" and m["part"] == "leaf":
                    going[m["thing"]] = m["to"], abs(m["to"] - self.open.get(m["thing"], 0.0)) * DT / (m["seconds"] or 0.6)
            for name, (to, step) in going.items():
                now = self.open.get(name, 0.0)
                self.open[name] = now + min(step, max(-step, to - now))
                if (far := self.leaf(life, name)) < 0.6:
                    least = min(least, far)
                    passed.add(name)
            if life.idle():
                return least, passed
        self.fail("it does not arrive")

    def test_they_open_in_time(self):
        """on every way between the rooms, in both directions, no door hits whoever goes through it"""
        flat = Flat(HOME / "flat.json")
        stands = {u["room"]: u["stand"][:2] for u in flat.uses if not u.get("step")}
        opened = set()
        for a in stands.values():
            for b in stands.values():
                if a is b:
                    continue
                life = Life()
                life.body.place(*life.flat.near(a), 0.0)
                life.r.walk(b)
                least, passed = self.walk(life)
                opened |= passed
                self.assertGreater(least, 0.2, (a, b))
                self.assertLess(math.dist(life.body.place_and_heading[:2], life.flat.near(b)), 0.05)
        self.assertEqual(opened, {"door_bath", "door_bedroom", "door_study"})

    def test_beside_the_arc(self):
        flat = Flat(HOME / "flat.json")
        both = 0
        for t in flat.things.values():
            for u in t["uses"]:
                if not any(a[:2] == [t["id"], "leaf"] for a in u.get("acts", ())) or not flat.swings(t["id"], u["stand"][:2]):
                    continue
                (px, pz), wide = flat.swings(t["id"], u["stand"][:2])
                p = flat.aside(t["id"], u["stand"][:2])
                self.assertTrue(flat.is_free(p) and math.hypot(p[0] - px, p[1] - pz) > wide + 0.2)
                both += 1
        self.assertGreater(both, 0)
        self.assertIsNone(flat.swings("sofa", (0, 0)))


class Disturbed(unittest.TestCase):
    def test_something_else(self):
        """whoever sits gets up first; whoever only walks turns round at once"""
        life = Life()
        life.r.use("sofa", "sit")
        life.until(lambda: life.phase() == "loop")
        life.r.use("worktop_e", "cook")
        self.assertIsNotNone(life.until(lambda: life.r.errand and life.r.errand.use["thing"] == "worktop_e"))
        self.assertEqual(life.told("act"), ["in", "loop", "out"])
        self.assertEqual(life.phase(), "go")
        life.r.walk(life.flat.start[:2])
        life.moment()
        self.assertIsNone(life.r.errand.use)

    def test_a_push(self):
        """what was going on comes to its end: the tap is turned off"""
        life = Life()
        u = next(u for u in life.flat.uses if {a[2] for a in u.get("acts", ())} >= {"in", "out"} and not u.get("seat") and not u.get("step"))
        life.r.use(u["thing"], u["do"])
        life.until(lambda: life.phase() == "loop")
        life.body.push(0.1)
        life.until(life.idle, 5)
        self.assertEqual(life.told("act"), ["in", "loop", "out"])
        self.assertEqual(life.told("doing")[-1], None)

    def test_a_push_goes_where_the_floor_is_free(self):
        """of three directions the one in which the next wall or table is furthest away; what is further than a fall is long does not count"""
        life, other = Life(), 0
        for place in ((1.9, 1.7), (0.2, 1.2), (-1.8, -1.2)):
            life.body.place(*place, 0)
            at = life.flat.near(place)
            for a in np.arange(8) * math.pi / 4:
                ways = [np.array([math.sin(a + b), 0.1, math.cos(a + b)]) for b in (0, math.pi / 2, -math.pi / 2)]
                free = []
                for x, _, z in ways:
                    steps = np.arange(0, 1.81, 0.01)[:, None] * np.array([x, z]) + at
                    free.append(next((k for k, p in enumerate(steps) if not life.flat.is_free(p)), 181) / 100)
                best = next(k for k, w in enumerate(ways) if w is life.r.freest(ways))
                self.assertGreater(free[best], max(free) - 0.12, (place, a))
                other += best > 0
                if min(free) > 1.8:
                    self.assertEqual(best, 0)
        self.assertGreater(other, 3)  # the first is not always the best

    def test_out_of_the_furniture(self):
        life = Life()
        t = life.flat.things["dining_table"]
        life.body.place(t["at"][0], t["at"][2], 0)
        self.assertFalse(life.flat.is_free(life.body.place_and_heading[:2]))
        life.r.held = True
        self.assertIsNone(life.until(lambda: life.r.errand, 4))  # not while somebody holds them
        life.r.held = False
        life.until(lambda: life.r.errand, 4)
        life.until(life.idle, 10)
        self.assertTrue(life.flat.is_free(life.body.place_and_heading[:2]))

    def test_movements_that_are_late_or_missing(self):
        life = Life()
        life.r.load = lambda wish: movement(wish) if life.time > 20 else LATER
        life.r.use("sofa", "sit")
        self.assertIsNone(life.until(lambda: life.phase() == "in", 19))
        self.assertIsNotNone(life.until(lambda: life.phase() == "in", 3))
        life.r.stop()
        life.until(life.idle)
        life.r.load = lambda wish: None
        life.r.use("armchair", "sit")
        self.assertIsNotNone(life.until(life.idle, 30))
        self.assertIn("is not there", life.told("note", "text")[-1])

    def test_what_stands_around(self):
        """boxes are seen from the floor under the feet, and what one sits on does not count"""
        life = Life()
        life.r.use("sofa", "sit")
        life.until(lambda: life.phase() == "loop")
        life.r.surround()
        x, z, _ = life.body.place_and_heading
        most, few = (len(life.flat.boxes((x, z), 2.2, True, without)) for without in ((), ("sofa",)))
        self.assertLess(few, most)
        self.assertEqual(life.body.things.shape, (few, 7))
        life.r.lift = 0.1
        self.assertAlmostEqual(float((life.flat.boxes((x, z), 2.2)[:, 1] - life.r.around((x, z))[:, 1]).max()), 0.1)


class Visited(unittest.TestCase):
    @staticmethod
    def seen(life, seconds):
        """how much of this time they look at the visitor, and how often they begin to"""
        now, much, begins, n = life.r.looks, 0, 0, round(seconds / DT)
        for _ in range(n):
            before = now
            life.moment()
            now = bool(life.body.seen) and life.body.seen[-1] is not None
            much, begins = much + now, begins + (now and not before)
        return much / n, begins

    def test_somebody_is_there(self):
        """often when they only stand about, seldom over something they do, and never all the time"""
        life = Life(seed=1)
        self.seen(life, 20)
        self.assertEqual(life.body.seen, [])  # a character without `look` will do as long as nobody comes
        x, z, _ = life.body.place_and_heading
        life.r.visitor = (x + 2, 1.6, z)
        often, begins = self.seen(life, 900)
        self.assertAlmostEqual(often, 0.7, delta=0.1)
        self.assertTrue(20 < begins < 200, begins)
        self.assertEqual({p for p in life.body.seen if p}, {(x + 2, 1.6, z)})
        life.r.use("sofa", "sit")
        life.until(lambda: life.phase() == "loop")
        x, z, _ = life.body.place_and_heading
        life.r.visitor = (x, 1.6, z + 2)
        self.assertAlmostEqual(self.seen(life, 900)[0], 0.25, delta=0.1)

    def test_nobody_to_see(self):
        """too far away, gone, or they sleep: the eyes are let go once, and then nothing more is said"""
        life = Life(seed=1)
        x, z, _ = life.body.place_and_heading
        for away in ((x + 4.6, 1.6, z), None):
            life.r.visitor = (x, 1.6, z + 1)
            self.assertIsNotNone(life.until(lambda: life.r.looks, 60))
            life.r.visitor = away
            life.moment()
            self.assertIsNone(life.body.seen[-1])
            told = len(life.body.seen)
            self.assertEqual(self.seen(life, 30)[0], 0)
            self.assertEqual(len(life.body.seen), told)
        u = next(u for u in life.flat.uses if u["clip"] == "bed_sleep")
        life.r.use(u["thing"], u["do"])
        life.until(lambda: life.r.asleep)
        x, z, _ = life.body.place_and_heading
        life.r.visitor = (x, 1.6, z + 1)
        self.assertEqual(self.seen(life, 60)[0], 0)

    def test_from_the_floor_of_the_bath(self):
        life = Life(seed=1)
        x, z, _ = life.body.place_and_heading
        life.r.lift, life.r.visitor = 0.1, (x, 1.6, z + 1)
        life.until(lambda: life.r.looks, 60)
        self.assertAlmostEqual(life.body.seen[-1][1], 1.5)

    def test_the_day_stays_the_same(self):
        days = []
        for visitor in (None, (0.0, 1.6, 0.0)):
            life = Life(seed=11)
            life.r.visitor = visitor
            life.r.live(True)
            life.until(lambda life=life: False, 120)
            days.append([(round(t, 2), m) for t, m in life.news])
        self.assertTrue(days[0])
        self.assertEqual(*days)


class Alone(unittest.TestCase):
    def test_a_day(self):
        """half an hour alone: many different things, none that nobody has a movement for, no shower"""
        life = Life(seed=4, missing=[("sofa", "sit")])
        life.r.live(True)
        self.assertIsNone(life.until(lambda: not life.idle(), 5.5))
        life.until(lambda: False, 1800)
        done = [(m["thing"], m["what"]) for _, m in life.news if m["t"] == "doing" and m["phase"] in ("loop", "once")]
        self.assertGreater(len(set(done)), 15)
        self.assertFalse([a for a, b in zip(done, done[1:]) if a == b])
        self.assertNotIn(("sofa", "sit"), done)
        self.assertFalse([d for d in done if life.flat.use(*d).get("step")])
        life.r.live(False)
        self.assertIsNotNone(life.until(life.idle))
        self.assertIsNone(life.until(lambda: not life.idle(), 60))

    def test_the_same_day_again(self):
        days = []
        for _ in range(2):
            life = Life(seed=11)
            life.r.evening = True
            life.r.live(True)
            life.until(lambda life=life: False, 200)
            days.append([(round(t, 2), m) for t, m in life.news])
        self.assertEqual(*days)

    def test_sleep(self):
        life = Life()
        u = next(u for u in life.flat.uses if u["clip"] == "bed_sleep")
        life.r.use(u["thing"], u["do"])
        life.until(lambda: life.phase() == "loop")
        self.assertAlmostEqual(life.until(lambda: life.r.asleep, 10), 4.0, delta=0.1)
        life.r.touched()
        life.moment()
        self.assertFalse(life.r.asleep)
        self.assertEqual(life.told("asleep", "on"), [True, False])


if __name__ == "__main__":
    unittest.main()
