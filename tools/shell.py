"""The rooms without their furniture: walls, floors, ceilings, skirting, doors and windows, in plan coordinates (u, height, v).
Walls are seen from inside a room only; from outside one looks through them, as into a doll's house."""

import math

import numpy as np

import layout as L
from furnish_hall import BRASS, OAK, paint
from shapes import Shape, plate, rbox, rod, tube

WHITE = "#f4f1ea"
SKIRT = 0.09


def extent():
    """the inner faces of the outer walls"""
    b = np.array([b for i, _, b in L.ROOMS if i not in L.OUTDOOR])
    return (*b[:, :2].min(0), *b[:, 2:].max(0))


def inside(room):
    """the room between the faces of its walls: a wall between two rooms takes half its thickness from each"""
    u0, v0, u1, v1 = next(b for i, _, b in L.ROOMS if i == room)
    if room in L.OUTDOOR:
        return u0, v0, u1, v1
    a, b, c, d = extent()
    half = L.INNER / 2
    return (u0 + (half if u0 > a else 0), v0 + (half if v0 > b else 0), u1 - (half if u1 < c else 0), v1 - (half if v1 < d else 0))


def flat(w, h, m, **k):
    """an upright plate looking to +z with its lower left corner at the origin"""
    s = plate(w, h, m, (w / 2, h / 2, 0), up=(0, 0, 1), flat=0.04, **k)
    return s


def sides(room):
    """(name, place in the room: distance along the wall, height -> plan, length, wall, along): the four walls seen from inside, left to right"""
    u0, v0, u1, v1 = inside(room)
    yield "north", lambda s: s.moved(u0, 0, v0), u1 - u0, lambda a: u0 + a, v0, "v"
    yield "south", lambda s: s.turned("y", math.pi).moved(u1, 0, v1), u1 - u0, lambda a: u1 - a, v1, "v"
    yield "west", lambda s: s.turned("y", math.pi / 2).moved(u0, 0, v1), v1 - v0, lambda a: v1 - a, u0, "u"
    yield "east", lambda s: s.turned("y", -math.pi / 2).moved(u1, 0, v0), v1 - v0, lambda a: v0 + a, u1, "u"


def holes(room, length, along, at, axis):
    """openings in this wall: from, to (along the wall), sill, top, name"""
    out = []
    for name, wall, middle, wide, sill, top, *_ in L.OPENINGS:
        w = next(q for q in L.WALLS if q[0] == wall)
        line = w[1][1] if w[1][1] == w[2][1] else w[1][0]
        if (axis == "v") != (w[1][1] == w[2][1]) or abs(line - at) > w[3] / 2 + 0.01:
            continue
        d = abs(along(0) - middle)
        if (along(length) - along(0)) * (middle - along(0)) < 0 or d > length:
            continue
        out.append((d - wide / 2, d + wide / 2, sill, top, name))
    return sorted(out)


def room_shell(room):
    """walls, floor, ceiling, skirting of one room"""
    u0, v0, u1, v1 = inside(room)
    s = Shape()
    floor = plate(u1 - u0, v1 - v0, L.LOOK[room]["floor"], ((u0 + u1) / 2, 0, (v0 + v1) / 2), flat=0.04)
    s += floor
    if room in L.OUTDOOR:
        s += rbox(u1 - u0, 0.16, 0.04, 0.003, "plaster_out", ((u0 + u1) / 2, -0.082, v1 + 0.02), c="#d9d0c2")
        return s
    s += plate(u1 - u0, v1 - v0, "ceiling", ((u0 + u1) / 2, L.CEILING, (v0 + v1) / 2), up=(0, -1, 0), flat=0.05)
    colour = L.LOOK[room]["wall"]
    for name, put, length, along, at, axis in sides(room):
        cut = holes(room, length, along, at, axis)
        cut += [o for o in wide_openings(length, along, at, axis)]
        cut.sort()
        a = 0
        wall = Shape()
        for lo, hi, sill, top, _ in cut:
            if lo - a > 0.002:
                wall += flat(lo - a, L.CEILING, "wall", c=colour).moved(a, 0, 0)
            if sill > 0:
                wall += flat(hi - lo, sill, "wall", c=colour).moved(lo, 0, 0)
            if top < L.CEILING:
                wall += flat(hi - lo, L.CEILING - top, "wall", c=colour).moved(lo, top, 0)
            a = hi
        if length - a > 0.002:
            wall += flat(length - a, L.CEILING, "wall", c=colour).moved(a, 0, 0)
        a = 0
        for lo, hi, sill, *_ in [c for c in cut if c[2] == 0] + [(length, length, 0)]:
            if lo - a > 0.10:
                wall += paint(
                    rbox(
                        lo - a - 0.06 * (a > 0) - 0.06 * (lo < length),
                        SKIRT,
                        0.014,
                        0.004,
                        "white",
                        ((a + lo) / 2 + 0.03 * (a > 0) - 0.03 * (lo < length), SKIRT / 2, 0.007),
                        only="+z+y",
                        cell=0.4,
                    ),
                    WHITE,
                )
            a = hi
        wall += paint(rbox(length, 0.05, 0.035, 0.012, "white", (length / 2, L.CEILING - 0.025, 0.0175), only="+z-y", seg=2, cell=0.5), WHITE)
        s += put(wall)
    tiled = L.TILED.get(room, {})
    for name, put, length, along, at, axis in sides(room):
        if name in tiled:
            low, high, far, m = tiled[name]
            cut = holes(room, length, along, at, axis)
            s += put(wainscot(length, high, cut, m) if low == 0 else splash(far or length, low, high, cut if far is None else [], m))
    return s


def wainscot(length, high, cut, m):
    """tiles from the floor upwards, left free where a door is; with a rail on top where there is none"""
    s, a = Shape(), 0
    for lo, hi, *_ in cut + [(length, length)]:
        if lo - a > 0.01:
            s += flat(lo - a - 0.06 * (a > 0) - 0.06 * (lo < length), high, m).moved(a + 0.06 * (a > 0), 0, 0.004)
        a = hi
    if high < L.CEILING - 0.1 and not cut:
        s += rbox(length, 0.014, 0.010, 0.003, "ceramic", (length / 2, high, 0.005), only="+z+y", c="#e9e4d8", cell=0.4)
    return s


def splash(length, y0, y1, cut, m="splash"):
    """tiles behind the worktop, left free where a window is"""
    s, a = Shape(), 0
    for lo, hi, sill, *_ in cut + [(length, length, 0)]:
        if lo - a > 0.01:
            s += flat(lo - a, y1 - y0, m).moved(a, y0, 0.004)
        if hi > lo and sill > y0:
            s += flat(hi - lo, sill - y0, m).moved(lo, y0, 0.004)
        a = hi
    return s


def wide_openings(length, along, at, axis):
    """where this side of a room is open towards the next one: no door, only a lintel"""
    ends = sorted((along(0), along(length)))
    for a, b in L.WIDE:
        level = a[1] == b[1]
        if (axis == "v") != level or abs((a[1] if level else a[0]) - at) > L.INNER / 2 + 0.01:
            continue
        lo, hi = sorted((a[0], b[0]) if level else (a[1], b[1]))
        lo, hi = max(lo, ends[0]), min(hi, ends[1])
        if hi - lo > 0.1:
            yield (*sorted((abs(lo - along(0)), abs(hi - along(0)))), 0, L.WIDE_TOP, "wide")


def thresholds():
    """inside the walls: floor and frames of the wide openings"""
    s, outer = Shape(), extent()
    for level in (True, False):
        k = 0 if level else 1
        gaps = [(*sorted((a[k], b[k])), a[1 - k]) for a, b in L.WIDE if (a[1] == b[1]) == level]
        ends, one = (outer[0], outer[2]) if level else (outer[1], outer[3]), Shape()
        for lo, hi, at in gaps:
            one += plate(hi - lo, 0.10, "oak", ((lo + hi) / 2, 0.0005, at), flat=0.04)
            one += paint(rbox(hi - lo, 0.02, 0.13, 0.004, "white", ((lo + hi) / 2, L.WIDE_TOP, at), only="-y+z-z", cell=0.4), WHITE)
        for lo, hi, at in gaps:
            # a board on the end of a wall stands a little in front of it: the walls of the rooms end in the same plane
            for u in [q for q, inner in ((lo - 0.005, lo > ends[0]), (hi + 0.005, hi < ends[1])) if inner]:
                one += paint(rbox(0.016, L.WIDE_TOP, 0.13, 0.004, "white", (u, L.WIDE_TOP / 2, at), only="+x-x+z-z", cell=0.4), WHITE)
        s += one if level else Shape([dict(p, v=p["v"][:, [2, 1, 0]], n=p["n"][:, [2, 1, 0]], f=p["f"][:, ::-1]) for p in one.pieces])
    return s


def outside():
    """the front of the house with holes for its windows and doors, seen from the balcony"""
    s = Shape()
    if not L.FACADE:
        return s
    wall, (u, end), low, high = (L.FACADE[k] for k in ("wall", "ends", "low", "high"))
    at = next(w[1][1] + w[3] / 2 for w in L.WALLS if w[0] == wall)
    piece = lambda a, b, y0, y1: plate(b - a, y1 - y0, "plaster_out", ((a + b) / 2, (y0 + y1) / 2, at), up=(0, 0, 1), flat=0.08)
    for _, _, middle, wide, sill, top, *_ in sorted((o for o in L.OPENINGS if o[1] == wall), key=lambda o: o[2]):
        a, b = middle - wide / 2, middle + wide / 2
        s += piece(u, a, low, high) + piece(a, b, top, high)
        if sill > 0:  # what is under a door is hidden by the balcony
            s += piece(a, b, low, sill)
        u = b
    return s + piece(u, end, low, high)


# ---------------------------------------------------------------- frames, doors, windows; each in its own frame: x along the wall, z to the room it belongs to
def architrave(w, top, thick, sill=None):
    """the lining of an opening and the boards round it on both sides"""
    s = Shape()
    b, t = 0.065, 0.014
    for x in (-1, 1):
        s += rbox(0.018, top - (sill or 0), thick + 0.004, 0.002, "white", (x * (w / 2 - 0.009), (top + (sill or 0)) / 2, 0), only="+x-x", cell=0.4)
    s += rbox(w, 0.018, thick + 0.004, 0.002, "white", (0, top - 0.009, 0), only="-y", cell=0.4)
    if sill:
        s += rbox(w, 0.018, thick + 0.004, 0.002, "white", (0, sill + 0.009, 0), only="+y", cell=0.4)
    for z in (-1, 1):
        for x in (-1, 1):
            s += rbox(
                b,
                top + b - (sill or 0) + (b if sill else 0),
                t,
                0.004,
                "white",
                (x * (w + b) / 2 - x * 0.008, (top + b + (sill or 0) - (b if sill else 0)) / 2, z * (thick + t) / 2),
                cell=0.4,
            )
        s += rbox(w - 0.016, b, t, 0.004, "white", (0, top + b / 2, z * (thick + t) / 2), grain="x", cell=0.4)
        if sill:
            s += rbox(w - 0.016, b, t, 0.004, "white", (0, sill - b / 2, z * (thick + t) / 2), grain="x", cell=0.4)
    return paint(s, WHITE)


def handle(side):
    """a brass lever on both faces; side: where the hinge is not"""
    s = Shape()
    for z in (-1, 1):
        s += rod(0.022, 0.008, "brass", 22).turned("x", z * math.pi / 2).moved(0, 0, z * 0.020)
        s += tube([(0, 0, z * 0.020), (0, 0, z * 0.055), (-side * 0.012, 0, z * 0.060), (-side * 0.115, 0, z * 0.060)], 0.0085, "brass", 10)
    return paint(s, BRASS)


def door(o, front=False):
    """leaf hung at x = -w/2 (or +w/2, see hinge), four fields"""
    _, _, _, w, _, top, *_ = o
    colour = "#2f4a4f" if front else WHITE
    lw, lh = w - 0.044, top - 0.026
    s = rbox(lw, lh, 0.038, 0.003, "white", (0, lh / 2 + 0.006, 0), cell=0.3)
    for y0, y1 in ((0.14, 0.84), (1.00, lh - 0.12)):
        for z in (-1, 1):
            a, b = lw / 2 - 0.11, (y1 - y0) / 2
            for x, y, ww, hh in ((0, y0, 2 * a, 0.022), (0, y1, 2 * a, 0.022), (-a, (y0 + y1) / 2, 0.022, 2 * b), (a, (y0 + y1) / 2, 0.022, 2 * b)):
                s += rbox(ww + 0.022 * (ww > hh), hh, 0.012, 0.005, "white", (x, y, z * 0.021), seg=1)
    return paint(s, colour), lw


def casement(w, h, bar_at=0.62):
    """one wing of a window with its glass: its foot at y = 0, middle at x = 0"""
    b = 0.052
    s = Shape()
    for x in (-1, 1):
        s += rbox(b, h, 0.045, 0.005, "white", (x * (w - b) / 2, h / 2, 0), cell=0.3)
    for y in (b / 2, h - b / 2):
        s += rbox(w - 2 * b, b, 0.045, 0.005, "white", (0, y, 0), grain="x", cell=0.3)
    if h > 1.0:
        s += rbox(w - 2 * b, 0.028, 0.032, 0.004, "white", (0, h * bar_at, 0), grain="x")
    return paint(s, WHITE) + plate(w - 2 * b, h - 2 * b, "glass", (0, h / 2, 0), up=(0, 0, 1), two=True)


def openings():
    """yields (thing, part or "", Shape in plan coordinates)"""
    for o in L.OPENINGS:
        name, wall, middle, w, sill, top, kind, room = o
        q = next(x for x in L.WALLS if x[0] == wall)
        level = q[1][1] == q[2][1]
        thick = q[3]
        # x along the wall; z towards the room it belongs to
        b = next(b for i, _, b in L.ROOMS if i == room)
        ahead = (b[1] + b[3]) / 2 > q[1][1] if level else (b[0] + b[2]) / 2 > q[1][0]
        turn = (0 if ahead else math.pi) if level else (math.pi / 2 if ahead else -math.pi / 2)
        at = (middle, 0, q[1][1]) if level else (q[1][0], 0, middle)
        put = lambda s: s.turned("y", turn).moved(*at)
        yield name, "", put(architrave(w, top, thick, sill if sill else None))
        if kind == "door":
            yield name, "", put(plate(w, thick, "oak", (0, 0.0006, 0), flat=0.04))
            hinge = next(d for d in L.DOORS if d[0] == name)
            leaf, lw = door(o, thick == L.OUTER)
            hu, hv = hinge[3]
            c, s = math.cos(turn), math.sin(turn)
            side = np.sign((hu - at[0]) * c - (hv - at[2]) * s) or 1  # where the hinge is, in the frame of the door
            z = (hu - at[0]) * s + (hv - at[2]) * c
            z = float(np.clip(z, -thick / 2, thick / 2)) - np.sign(z) * 0.021
            yield name, "leaf", put((leaf + handle(-side).moved(-side * (lw / 2 - 0.06), 1.02, 0)).moved(0, 0, z))
        elif kind == "window":
            h, wing = top - sill - 0.036, (w - 0.036) / 2
            for x, part in ((-1, "left"), (1, "right")):
                s = casement(wing - 0.003, h)
                if x == 1:
                    s += paint(
                        rod(0.012, 0.012, "brass", 16).turned("x", math.pi / 2)
                        + tube([(0, 0, 0.012), (0, 0, 0.03), (0, -0.10, 0.034)], 0.007, "brass", 8),
                        BRASS,
                    ).moved(-wing / 2 + 0.026, L.HANDLE - sill - 0.018, 0.022)
                yield name, part, put(s.moved(x * wing / 2, sill + 0.018, thick / 2 - 0.060))
            yield name, "", put(slab_sill(w, sill, thick))
        elif kind == "slider":
            h, wing = top - 0.03, (w - 0.036) / 3
            for k in range(3):
                s = casement(wing + 0.03, h, bar_at=0.36)
                if k == 1:
                    s += paint(rbox(0.024, 0.24, 0.012, 0.004, "brass", (wing / 2 - 0.02, 1.05, 0.030), seg=2), BRASS)
                yield name, "leaf" if k == 1 else "", put(s.moved((k - 1) * wing, 0.012, 0.03 if k == 1 else -0.03))
            yield name, "", put(plate(w, thick, "oak", (0, 0.0006, 0), flat=0.04))


def slab_sill(w, sill, thick):
    """a board of oak in front of the window"""
    return rbox(w + 0.10, 0.028, 0.16, 0.006, OAK, (0, sill - 0.008, thick / 2 + 0.05), grain="x", cell=0.2) if sill > 0.6 else Shape()
