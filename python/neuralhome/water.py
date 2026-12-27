"""The water of a home as anybody can use it: what runs from where to where, what stands how high, and what rubs somebody dry. The page
does the same (src/water.js); where there is a page, it is right, and this is for those without one.

    water = Water(flat)
    water.step(dt, resident.parts, places)      places: of the joints of whoever is there, by their roles, or None
    water.now()                                 {"streams": [...], "still": [...], "rubs": [...]}, see docs/interface.md"""

import copy
import math

import numpy as np

G = 9.81
TAP = dict(speed=0.9, flow=11.4)  # metres a second where it comes out, litres a minute when it is quite open
SHOWER = dict(speed=2.6, flow=9.0)
WIDER = 0.5  # how much of its radius a shower gets wider in every second it falls
FILLS = 0.011  # metres a second: many times faster than the tap could, nobody has to wait for a bath
RUNS = 0.03  # when somebody lies down in it, and when it runs out
STAYS = 25.0  # seconds until it runs out after the last one has left
BRIM = 0.07  # metres above a full bath: there it runs over
RISES = 0.25  # metres a second at most, so nothing jumps when somebody gets in
ROUND = 0.11  # corners of the bath
SLICES = 5
TOWEL = dict(fills=0.4, rubs=20.0, dries=1800.0)  # part of a towel that one wet person fills, seconds for it, seconds until it is dry again

# somebody as rods between joints: radius as part of the distance from hips to neck. src/person.js has the same
RODS = [("hips", "spine", 0.25), ("spine", "chest", 0.25), ("chest", "neck", 0.2), ("neck", "head", 0.2), ("thigh_l", "thigh_r", 0.24)]
for _s in ("_l", "_r"):
    RODS += [("thigh" + _s, "shin" + _s, 0.16), ("shin" + _s, "foot" + _s, 0.11), ("foot" + _s, "toes" + _s, 0.085)]
    RODS += [("upper_arm" + _s, "forearm" + _s, 0.09), ("forearm" + _s, "hand" + _s, 0.075)]
# what goes on beyond its joint, in the direction from another one: how long, and its radius
HEAD_AND_HANDS = [("head", "neck", 0.2, 0.18), ("hand_l", "forearm_l", 0.28, 0.07), ("hand_r", "forearm_r", 0.28, 0.07)]


def solid(places):
    """[(role, from, to, radius)] of somebody"""
    if not places or "hips" not in places:
        return []
    p = {k: np.asarray(v, float) for k, v in places.items()}
    top = p.get("neck", p.get("head", p["hips"] + [0, 0.5, 0]))
    size = max(0.2, float(np.linalg.norm(top - p["hips"])))
    out = [(a, p[a], p[b], r * size) for a, b, r in RODS if a in p and b in p]
    for a, b, long, r in HEAD_AND_HANDS:
        if a in p and b in p:
            way = p[a] - p[b]
            out.append((a, p[a], p[a] + way / (np.linalg.norm(way) or 1) * long * size, r * size))
    return out


class Water:
    def __init__(self, flat):
        w = flat.plan["water"]
        self.taps, self.shower, self.bath, self.towel = w.get("taps", []), w.get("shower"), w.get("bath"), w.get("towel")
        self.warmth = {(t["thing"], t["part"]): t.get("warmth", 36.0) for t in [*self.taps, self.shower] if t}
        self.level = self.height = self.bath["empty"] if self.bath else 0.0  # of the bath, without and with somebody in it
        self.bathed = self.warmth[self._filler()] if self.bath else 0.0
        self.dry, self.wet = 1.0, 0.0  # the towel, and whoever is there: under water, and not dried since
        self.idle, self.under = 0.0, False
        self.streams, self.used, self.body, self.hips = [], None, [], None

    def _filler(self):
        t = self.taps[self.bath["tap"]]
        return t["thing"], t["part"]

    def warm(self, thing, part, degrees):
        """how warm it comes out of a tap or the shower"""
        self.warmth[thing, part] = degrees

    def step(self, dt, parts, places=None, bathes=None, towel=None):
        """parts: {(thing, part): 0 to 1}, how the taps stand; the tap of a full bath is turned off in there. bathes: the phase of the use of the
        bath that goes on ("in", "loop", "out"), or None. towel: the matrix of a towel (three rows) while somebody rubs themselves with it"""
        self.body, self.used, self.hips = solid(places), towel, (places or {}).get("hips")
        self._fill(dt, parts, bathes)
        self._rise(dt)
        self._run(parts)
        self._rub(dt)
        if self.bath and parts.get(self._filler(), 0) > 0.5 and self.level >= self.bath["full"] - 0.005:
            parts[self._filler()] = 0

    def now(self):
        """everything there is now: metres, litres a minute, degrees Celsius"""
        return copy.deepcopy(dict(streams=self.streams, still=self._still(), rubs=self._rubs()))

    # ---- what runs ----
    def _run(self, parts):
        self.streams = []
        for k, t in enumerate(self.taps):
            on = parts.get((t["thing"], t["part"]), 0)
            deep = max(t["low"], self.height) if self.bath and k == self.bath["tap"] else t["low"]
            if on > 0.02:
                self.streams.append(self._fall(t, on, deep, TAP, lambda v, on=on: math.sqrt(TAP["flow"] * on / 60000 / math.pi / v)))
        t = self.shower
        on = parts.get((t["thing"], t["part"]), 0) if t else 0
        if on > 0.02:
            wide = lambda v: t["wide"] * (1 + WIDER * (v - SHOWER["speed"]) / G)
            self.streams.append(self._fall(t, on, self.height if self.bath else 0.0, SHOWER, wide))

    def _fall(self, t, on, deep, how, wide):
        x, y, z = t["at"]
        low = y + (deep - y) * min(on * 3, 1)  # it takes a moment to get down
        fast = math.sqrt(how["speed"] ** 2 + 2 * G * (y - low))
        row = dict(thing=t["thing"], part=t["part"], to=[x, low, z], radius=[wide(how["speed"]), wide(fast)])
        row["from"] = [x, y, z]
        row.update(flow=how["flow"] * on, speed=how["speed"], warmth=self.warmth[t["thing"], t["part"]], meets=self._meet(x, z, y, low, wide(fast)))
        return row

    def _meet(self, x, z, top, low, wide):
        """the highest place of somebody under it"""
        best = None
        for role, a, b, radius in self.body:
            for k in range(SLICES):
                p = a + (b - a) * (k / (SLICES - 1))
                far = max(0.0, math.hypot(p[0] - x, p[2] - z) - wide)
                if far >= radius:
                    continue
                y = float(p[1]) + math.sqrt(radius**2 - far**2)
                if low < y < top and (best is None or y > best["at"][1]):
                    best = dict(role=role, at=[x, y, z])
        return best

    # ---- what stands ----
    def _fill(self, dt, parts, bathes):
        """the bath fills in half a minute, and empties when nobody has been in it for a while"""
        if not self.bath:
            return
        b, tap = self.bath, self._filler()
        runs, lies = parts.get(tap, 0) > 0.5, bathes == "loop"
        inside = bathes or (self.hips is not None and self._holds(self.hips))
        self.idle = 0.0 if runs or inside else self.idle + dt
        to = b["full"] if runs or lies else b["empty"] if self.idle > STAYS else self.level
        most = dt * (FILLS if runs and not lies else RUNS)
        more = min(max(to - self.level, -most), most)
        self.level += more
        if more > 0:
            self.bathed += (self.warmth[tap] - self.bathed) * more / max(self.level - b["empty"], more)

    def _holds(self, place):
        """is this place above the bath?"""
        (w, d), at = self._half(self.height), self.bath["at"]
        return abs(place[0] - at[0]) < w and abs(place[2] - at[1]) < d

    def _half(self, height):
        (a, b), (low, high) = self.bath["half"], self.bath["high"]
        u = min(max((height - low) / (high - low), 0), 1)
        return [p + (q - p) * u for p, q in zip(a, b)]

    def _rise(self, dt):
        """whoever gets in takes the room of the water"""
        if not self.bath:
            return
        b, (w, d), taken = self.bath, self._half(self.height), 0.0
        for _, p, q, radius in self.body:
            part = math.pi * radius**2 * float(np.linalg.norm(q - p)) / SLICES
            for k in range(SLICES):
                at = p + (q - p) * ((k + 0.5) / SLICES)
                u = min(max((self.height - at[1]) / (2 * radius) + 0.5, 0), 1)  # how much of a round slice is under water
                if self._holds(at):
                    taken += part * u * u * (3 - 2 * u)
        to = self.level
        if self.level > b["empty"] + 0.01:
            to = min(self.level + taken / (4 * w * d), max(b["full"] + BRIM, self.level))
        self.height += min(max(to - self.height, -RISES * dt), RISES * dt)
        self.under = taken > 0.001 and self.height > b["empty"] + 0.02

    def _still(self):
        b = self.bath
        if not b or self.height < b["empty"] + 0.01:
            return []
        (w, d), outline = self._half(self.height), []
        for k, sx, sz in ((0, 1, 1), (1, -1, 1), (2, -1, -1), (3, 1, -1)):
            for i in range(4):
                a = (k + i / 3) * (math.pi / 2)
                outline.append([b["at"][0] + sx * (w - ROUND) + math.cos(a) * ROUND, b["at"][1] + sz * (d - ROUND) + math.sin(a) * ROUND])
        return [dict(thing=b["thing"], height=self.height, floor=b["empty"], outline=outline, warmth=self.bathed)]

    # ---- what rubs ----
    def _rub(self, dt):
        met = self.under or any(s["meets"] and s["part"] == self.shower["part"] for s in self.streams if self.shower)
        rubs = bool(self._rubs())
        if not self.body:
            self.wet = 0.0
        elif met:
            self.wet = min(1.0, self.wet + dt / 3)
        if rubs and self.wet > 0:
            much = min(self.wet, dt / TOWEL["rubs"])
            self.wet -= much
            self.dry = max(0.0, self.dry - much * TOWEL["fills"])
        elif not rubs:
            self.dry = min(1.0, self.dry + dt / TOWEL["dries"])

    def _rubs(self):
        if not self.towel or self.used is None:
            return []
        m = np.asarray(self.used, float).reshape(3, 4)
        return [dict(thing=self.towel["thing"], at=(m[:, :3] @ self.towel["at"] + m[:, 3]).tolist(), reach=self.towel["reach"], dry=self.dry)]
