"""Where the floor is free, how to get from one place to another, what can be used and how, and boxes for collisions.

Everything comes from home/<name>.json (docs/format.md). Places on the floor are [x, z] in metres; an angle of 0 looks along +z and grows
towards +x. The page finds its ways by the same rules (src/ways.js)."""

import base64
import heapq
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

SHY = 0.30  # metres: closer to a wall than this, beyond the free edge, a way counts as longer
SHYNESS = 1.5  # so many times longer right at the edge
STEP = 0.025  # metres between two looks along a line
ASIDE = 0.24  # metres between somebody and the arc of a door
SIDES = [(a, b) for b in (-1, 0, 1) for a in (-1, 0, 1) if a or b]


class Flat:
    def __init__(self, path):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        assert d["format"] == "neural-home 1", d["format"]
        self.plan = d
        self.things = {t["id"]: t for t in d["things"]}
        self.rooms = {r["id"]: r for r in d["rooms"]}
        self.start = tuple(d["start"])  # x, z, angle
        w = d["walk"]
        self.cell, self.corner = float(w["cell"]), np.array([w["x0"], w["z0"]], float)
        bits = np.unpackbits(np.frombuffer(base64.b64decode(w["free"]), np.uint8), bitorder="little")
        self.free = bits[: w["nz"] * w["nx"]].reshape(w["nz"], w["nx"]).astype(bool)
        self.space = self._space()
        self._search = lru_cache(maxsize=64)(self._search)

    # ---- the things ----
    @property
    def uses(self):
        """everything that can be done here: a list of dicts with thing, do, label, stand (x, z, angle of the feet), clip (name of a movement)
        and, where it applies, seat, lie, touch, fetch, holds, acts (docs/format.md)"""
        return [dict(u, thing=t["id"], room=t["room"]) for t in self.things.values() for u in t["uses"]]

    def use(self, thing, do):
        """one of them, or None"""
        return next((u for u in self.uses if u["thing"] == thing and u["do"] == do), None)

    def room_of(self, p):
        """the room a place on the floor lies in, or None"""
        return next((r["id"] for r in self.plan["rooms"] if r["box"][0] <= p[0] <= r["box"][2] and r["box"][1] <= p[1] <= r["box"][3]), None)

    def boxes(self, near=None, reach=1.5, walls=True, without=()):
        """What can be bumped into, as rows of x, y, z (the middle), width, height, depth, angle, rounding: width lies across the angle, depth
        along it. near, reach: only what is that close to a place on the floor. without: things that do not count, such as the chair one sits on"""
        rows = [b for t in self.things.values() if t["id"] not in without for b in t.get("boxes", ())]
        if walls:
            for x0, z0, x1, z1, high, thick in self.plan["walls"]:
                long, turn = float(np.hypot(x1 - x0, z1 - z0)), float(np.arctan2(z0 - z1, x1 - x0))
                rows.append([(x0 + x1) / 2, high / 2, (z0 + z1) / 2, long, high, thick, turn, 0])
        rows = np.array(rows, float).reshape(-1, 8)
        if near is not None:
            d = np.asarray(near, float) - rows[:, [0, 2]]
            s, c = np.sin(rows[:, 6]), np.cos(rows[:, 6])
            own = np.abs(np.stack([d[:, 0] * c - d[:, 1] * s, d[:, 0] * s + d[:, 1] * c], 1)) - rows[:, [3, 5]] / 2
            far = np.hypot(*np.maximum(own, 0).T)
            rows = rows[far <= reach][np.argsort(far[far <= reach], kind="stable")]
        return rows

    # ---- doors ----
    def swings(self, door, at):
        """(place of the hinge, how wide the door is) if this door opens towards (x, z), else None"""
        t = self.things[door]
        leaf = next((p for p in t["parts"] if p["id"] == "leaf" and p["kind"] == "hinge"), None)
        if not leaf:
            return None
        (px, _, pz), (x, _, z) = leaf["pivot"], t["at"]
        dx, dz = x - px, z - pz
        dx, dz = (math.copysign(1, dx), 0.0) if abs(dx) > abs(dz) else (0.0, math.copysign(1, dz))
        a = leaf["to"]
        ox, oz = dx * math.cos(a) + dz * math.sin(a), dz * math.cos(a) - dx * math.sin(a)  # where the open door points to
        return ((px, pz), t["size"][0]) if ox * (at[0] - px) + oz * (at[1] - pz) > 0.1 else None

    def aside(self, door, at):
        """The closest place next to the arc of a door for somebody at (x, z), where one stands while it swings. None if it opens to the other
        side, or if there is no such place"""
        towards = self.swings(door, at)
        if not towards:
            return None
        (px, pz), wide = towards
        there = []
        for k in range(24):
            for far in (wide + ASIDE, wide + ASIDE + 0.2):
                p = px + far * math.sin(k * math.pi / 12), pz + far * math.cos(k * math.pi / 12)
                if self.swings(door, p) and self.is_free(p):
                    there.append((math.hypot(p[0] - at[0], p[1] - at[1]), *p))
        return min(there)[1:] if there else None

    # ---- the floor ----
    def _space(self):
        """metres from every cell to the next one that is not free, as far as it matters"""
        most = int(np.ceil((SHY + 2 * self.cell) / self.cell))
        nz, nx = self.free.shape
        wide = np.pad(self.free, most)
        out = np.full((nz, nx), float(most))
        for b in range(-most, most + 1):
            for a in range(-most, most + 1):
                blocked = ~wide[most + b : most + b + nz, most + a : most + a + nx]
                out = np.where(blocked, np.minimum(out, np.hypot(a, b)), out)
        return np.where(self.free, out, 0) * self.cell

    def at(self, p):
        """the cell of a place: row and column"""
        x, z = np.floor((np.asarray(p, float) - self.corner) / self.cell).astype(int)
        return int(z), int(x)

    def middle(self, k):
        """the middle of a cell, given by its number"""
        z, x = divmod(int(k), self.free.shape[1])
        return self.corner + (np.array([x, z]) + 0.5) * self.cell

    def is_free(self, p):
        z, x = self.at(p)
        return 0 <= z < self.free.shape[0] and 0 <= x < self.free.shape[1] and bool(self.free[z, x])

    def near(self, p):
        """the free place closest to this one"""
        p = np.asarray(p, float)
        if self.is_free(p):
            return p
        z, x = np.nonzero(self.free)
        c = self.corner + (np.stack((x, z), 1) + 0.5) * self.cell
        half = self.cell / 2 - 1e-3
        c = c + np.clip(p - c, -half, half)  # anywhere in the cell will do
        return c[((c - p) ** 2).sum(1).argmin()]

    def roomy(self, a, b):
        """the least room along a straight line; 0 if it leads through something"""
        a, b = np.asarray(a, float), np.asarray(b, float)
        n = max(2, int(np.ceil(np.hypot(*(b - a)) / STEP)) + 1)
        x, z = np.floor((a + (b - a) * np.linspace(0, 1, n)[:, None] - self.corner) / self.cell).astype(int).T
        if (z < 0).any() or (x < 0).any() or (z >= self.free.shape[0]).any() or (x >= self.free.shape[1]).any():
            return 0.0
        return float(self.space[z, x].min())

    def seen(self, a, b):
        """can one walk straight from a to b"""
        return self.roomy(a, b) > 0

    def open_floor(self, at, way, far):
        """metres one can go from here in this direction (x, z) before something stands there: `far` at most, in steps of 0.1"""
        way = np.asarray(way, float) / max(np.hypot(*way), 1e-6)
        return next((float(d) for d in np.arange(far, 0, -0.1) if self.seen(at, at + d * way)), 0.0)

    def slide(self, a, b):
        """from a towards b, along walls and furniture"""
        a, b = self.near(a), np.asarray(b, float)

        def as_far(p, q):
            q = np.asarray(q, float)
            return next((p + (q - p) * t for t in np.linspace(1, 0, 13)[:-1] if self.seen(p, p + (q - p) * t)), p)

        first = as_far(a, b)
        return min([first, as_far(first, (b[0], first[1])), as_far(first, (first[0], b[1]))], key=lambda e: np.hypot(*(e - b)))

    # ---- the way ----
    def way(self, a, b):
        """places to walk along from a to b as rows of x, z, or None. b itself may lie closer to furniture than one can walk"""
        a, b = np.asarray(a, float)[:2], np.asarray(b, float)[:2]
        first, last = self.near(a), self.near(b)
        if self.seen(first, last):
            return _tidy([a, first, last, b])
        i, k = (z * self.free.shape[1] + x for z, x in (self.at(first), self.at(last)))
        far, back = self._search(i)
        if not np.isfinite(far[k]):
            return None
        cells = [k]
        while cells[-1] != i:
            cells.append(back[cells[-1]])
        points = [first] + [self.middle(c) for c in cells[-2:0:-1]] + [last]
        return _tidy([a, *self._taut(points), b])

    def _search(self, start):
        """Dijkstra: how far it is from this cell to every other, and where one comes from; close to walls it counts longer"""
        nz, nx = self.free.shape
        free = np.pad(self.free, 1).ravel().tolist()  # with a border nobody has to look for the edge
        cost = np.pad(1 + SHYNESS * np.clip(1 - (self.space - self.cell) / SHY, 0, 1), 1).ravel().tolist()
        w = nx + 2
        sides = [(b * w + a, a, b * w, float(np.hypot(a, b)) * self.cell / 2) for a, b in SIDES]
        far, back = [np.inf] * len(free), [-1] * len(free)
        first = (start // nx + 1) * w + start % nx + 1
        far[first], heap = 0.0, [(0.0, first)]
        while heap:
            d, k = heapq.heappop(heap)
            if d > far[k]:
                continue
            for step, a, b, long in sides:
                q = k + step
                if not free[q] or (a and b and not (free[k + a] and free[k + b])):  # not across the corner of something
                    continue
                e = d + (cost[k] + cost[q]) * long
                if e < far[q] - 1e-12:
                    far[q], back[q] = e, k
                    heapq.heappush(heap, (e, q))
        inside = np.arange(len(free)).reshape(nz + 2, w)[1:-1, 1:-1].ravel()
        return np.array(far)[inside], [(q // w - 1) * nx + q % w - 1 if q >= 0 else -1 for q in np.array(back)[inside].tolist()]

    def _taut(self, points):
        """a string through these places, pulled tight, but not tighter to a wall than the places themselves"""
        out, i = [points[0]], 0
        space = [self.space[self.at(p)] for p in points]
        while i < len(points) - 1:
            k = i + 1
            for j in range(len(points) - 1, i + 1, -1):
                if self.roomy(points[i], points[j]) >= min(min(space[i : j + 1]), SHY) - 1e-6:
                    k = j
                    break
            out.append(points[k])
            i = k
        return out


def _tidy(points):
    """without places that are the same"""
    out = [np.asarray(points[0], float)]
    for p in points[1:]:
        if np.hypot(*(p - out[-1])) > 0.02:
            out.append(np.asarray(p, float))
    if len(out) == 1:
        out.append(np.asarray(points[-1], float))
    out[-1] = np.asarray(points[-1], float)
    return np.array(out)


class Track:
    """a way to walk along: one always heads for a place a little ahead on it, which rounds the corners"""

    def __init__(self, points, ahead=0.40):
        self.points = np.asarray(points, float)
        self.upto = np.r_[0, np.cumsum(np.hypot(*np.diff(self.points, axis=0).T))]
        self.ahead, self.done = ahead, 0.0

    @property
    def long(self):
        return float(self.upto[-1])

    def place(self, s):
        """so many metres along the way"""
        return np.array([np.interp(s, self.upto, self.points[:, k]) for k in (0, 1)])

    def next(self, p):
        """where to head for from here"""
        s = np.arange(self.done, min(self.done + 0.6, self.long) + 0.02, 0.02)
        q = np.stack([np.interp(s, self.upto, self.points[:, k]) for k in (0, 1)], 1)
        self.done = float(min(s[((q - np.asarray(p)) ** 2).sum(1).argmin()], self.long))
        return self.place(min(self.done + self.ahead, self.long))

    def left(self, p):
        """metres still to go"""
        return self.long - self.done + float(np.hypot(*(self.place(self.done) - np.asarray(p))))
