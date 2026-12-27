"""Writes home/<layout>.json from the layout: rooms, walls, the walking grid, things, what can be done with them, collision boxes,
windows and water. Everything in the file is in metres, y up, the origin where the layout puts it (SHIFT). docs/format.md explains it.

    python tools/plan.py [folder] [--show]        --show prints the walking grid: . free, , free but out of reach, # blocked, o a place to stand
"""

import base64
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

import layout as L
from layouts.grips import GRIPS

NAME = os.environ.get("LAYOUT", "flat")
CELL = 0.1

NOTES = {
    "angles": "0 looks along +z, growing towards +x; a hinge turns right-handed round its axis",
    "stand": "[x, z, angle] of the feet before it starts",
    "seat": "[x, y, z, angle]: lowest point of the hips and the way one looks; with lie: the middle of the back and the way from feet to head",
    "seat0": "only chairs: where one sits down, the chair drawn out and turned to the free side; chair and person then go to seat together",
    "touch": "[x, y, z] where the hand goes; fetch: [x, z, angle] where one gets the tool named in holds",
    "acts": "[thing, part, phase, from s, to s, where it is then or null for the other way round]: what moves during the clip",
    "walk": "bit iz*nx+ix, lowest bit of a byte first; 1 = the middle of the cell is free for the radius given, doors open",
    "boxes": "[x, y, z, w, h, d, angle, rounding]: boxes for collisions; w lies across the angle, d along it",
}


def r(v):
    return round(float(v), 4) + 0.0


def place(u, v):
    return r(u - L.SHIFT[0]), r(v - L.SHIFT[1])


def stand(s):
    return None if s is None else [*place(s[0], s[1]), r(s[2])]


def seat(s):
    if s is None:
        return None
    x, z = place(s[0], s[2])
    return [x, r(s[1]), z, r(s[3])]


def spot(p):
    if p is None:
        return None
    x, z = place(p[0], p[2])
    return [x, r(p[1]), z]


def pieces(wall):
    """a wall without its openings: what stands on the floor beside them"""
    name, a, b, thick = wall
    along = 0 if abs(b[0] - a[0]) > abs(b[1] - a[1]) else 1
    holes = sorted((m - w / 2, m + w / 2, sill) for _, on, m, w, sill, *_ in L.OPENINGS if on == name)
    at, end, parts = a[along], b[along], []
    for lo, hi, sill in holes:
        parts.append((at, lo, L.CEILING))
        if sill > 0:
            parts.append((lo, hi, sill))
        at = hi
    parts.append((at, end, L.CEILING))
    for lo, hi, high in parts:
        p, q = list(a), list(b)
        p[along], q[along] = lo, hi
        yield p, q, high, thick


def rectangle(u, v, turn, w, d):
    """middle, half sizes and the two directions of a footprint"""
    across = np.array([math.cos(turn), -math.sin(turn)])
    front = np.array([math.sin(turn), math.cos(turn)])
    return np.array([u, v]), w / 2, d / 2, across, front


def far(p, box):
    """distance of the points p from a footprint"""
    middle, w, d, across, front = box
    q = p - middle
    a = np.maximum(np.abs(q @ across) - w, 0)
    b = np.maximum(np.abs(q @ front) - d, 0)
    return np.hypot(a, b)


def obstacles():
    """(name, footprint) of everything one has to walk round"""
    for wall in L.WALLS:
        for p, q, high, thick in pieces(wall):
            size = (abs(q[0] - p[0]) or thick, abs(q[1] - p[1]) or thick)
            yield "wall " + wall[0], rectangle((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0, *size)
    for t in L.THINGS:
        if t["block"]:
            yield t["id"], rectangle(*t["at"], t["turn"], t["size"][0], t["size"][2])
    for name, _, room, hinge, angle, s, handle in L.DOORS:
        o = next(o for o in L.OPENINGS if o[0] == name)
        way = closed_way(o, hinge) + angle
        wide = o[3] - 0.05
        yield name, rectangle(hinge[0] + math.sin(way) * wide / 2, hinge[1] + math.cos(way) * wide / 2, way, 0.04, wide)

    for name, *_ in L.SLIDERS:  # of three wings the middle one slides, the others stay where they are
        o, middle, wall, flat = opening(name)
        for k in (-1, 1):
            off, wing = k * (o[3] - 0.036) / 3, (o[3] - 0.036) / 3 + 0.03
            at = (middle[0] + off, middle[1]) if flat else (middle[0], middle[1] + off)
            yield name, rectangle(*at, 0 if flat else math.pi / 2, wing, 0.10)


def closed_way(opening, hinge):
    """the angle in which a closed door leaf points away from its hinge"""
    wall = next(w for w in L.WALLS if w[0] == opening[1])
    if wall[1][1] == wall[2][1]:
        return L.EAST if opening[2] > hinge[0] else L.WEST
    return L.SOUTH if opening[2] > hinge[1] else L.NORTH


def grid():
    boxes = np.array([b for _, _, b in L.ROOMS])
    u0, v0, u1, v1 = *boxes[:, :2].min(0), *boxes[:, 2:].max(0)
    nx, nz = round((u1 - u0) / CELL), round((v1 - v0) / CELL)
    u, v = np.meshgrid(u0 + (np.arange(nx) + 0.5) * CELL, v0 + (np.arange(nz) + 0.5) * CELL)
    p = np.stack([u.ravel(), v.ravel()], 1)
    free = np.ones(len(p), bool)
    for name, box in obstacles():
        free &= far(p, box) >= L.RADIUS - 0.005
    # nothing outside of the rooms
    inside = np.zeros(len(p), bool)
    for i, name, b in L.ROOMS:
        inside |= (p[:, 0] > b[0] - 0.15) & (p[:, 0] < b[2] + 0.15) & (p[:, 1] > b[1] - 0.3) & (p[:, 1] < b[3])
    free &= inside
    x0, z0 = place(u0, v0)
    return dict(cell=CELL, x0=x0, z0=z0, nx=nx, nz=nz, radius=L.RADIUS), free.reshape(nz, nx)


def reachable(free, start):
    """the cells one can get to from there"""
    seen = np.zeros_like(free)
    todo = [start]
    seen[start] = free[start]
    while todo:
        z, x = todo.pop()
        for a, b in ((z + 1, x), (z - 1, x), (z, x + 1), (z, x - 1)):
            if 0 <= a < free.shape[0] and 0 <= b < free.shape[1] and free[a, b] and not seen[a, b]:
                seen[a, b] = True
                todo.append((a, b))
    return seen


def own_boxes(t):
    """boxes in the frame of the thing: those of the layout, or else what follows from its size"""
    w, h, d = t["size"]
    if t["proxy"]:
        yield from t["proxy"]
    elif t["kind"] in ("table", "desk"):  # one can sit with the legs under it
        yield 0, h - 0.02, 0, w, 0.04, d, 0.01
        for x in (-1, 1):
            for z in (-1, 1):
                yield x * (w / 2 - 0.05), h / 2 - 0.02, z * (d / 2 - 0.05), 0.05, h - 0.04, 0.05, 0.01
    elif t["kind"] == "plant" and t["block"]:  # leaves give way, the pot does not, and neither does the trunk of a small tree
        yield 0, 0.18, 0, 0.6 * w, 0.36, 0.6 * d, 0.03
        if h > 1:
            yield 0, 0.18 + 0.425 * h, 0, 0.05, 0.85 * h - 0.36, 0.05, 0.01
    elif t["block"] or t["kind"] == "cupboard":
        yield 0, h / 2, 0, w, h, d, 0.01


def boxes(t):
    _, _, _, across, front = rectangle(*t["at"], t["turn"], 1, 1)
    for x, y, z, w, h, d, round_ in own_boxes(t):
        u, v = np.array(t["at"]) + across * x + front * z
        px, pz = place(u, v)
        yield [px, r(t["y"] + y), pz, r(w), r(h), r(d), r(t["turn"]), r(round_)]


def one_use(s):
    o = dict(do=s["do"], label=s["label"], stand=stand(s["stand"]), clip=s["clip"])
    if s["seat"]:
        o["seat"] = seat(s["seat"])
    if s["seat0"]:
        o["seat0"] = seat(s["seat0"])
    if s["lie"]:
        o["lie"] = True
    if s["touch"]:
        o["touch"] = spot(s["touch"])
    if s["fetch"]:
        o["fetch"] = stand(s["fetch"])
    if s["holds"]:
        o["holds"] = s["holds"]
    if s.get("step"):
        o["step"] = dict(clip=s["step"]["clip"], stand=stand(s["step"]["stand"]), y=s["step"]["y"])
    return o


def acts(thing, do, clip):
    """what moves meanwhile: [thing, part, phase, from s, to s, where it is then or null for the other way round]"""
    if clip not in L.ACTS:
        return []
    owner, parts = thing["id"], [p["id"] for p in thing["parts"]]
    both = [(owner, q) for q in ("left", "right") if q in parts] if clip.startswith("window_") else []
    if clip.startswith("curtains"):
        both = [(t["id"], "draw") for t in L.THINGS if t["kind"] == "curtain" and t["room"] == thing["room"]]
    name = L.PARTS.get((owner, do))
    if isinstance(name, tuple):  # it moves a part of something else
        owner, name = name
        parts = [p["id"] for p in next(t for t in L.THINGS if t["id"] == owner)["parts"]]
    if not both:
        name = name or next((q for q in ("light", "tap", "leaf", "power", "blanket", "draw") if q in parts), None)
        both = [(owner, name)] if name else []
    out = []
    for t, p in both:
        for a in L.ACTS[clip]:
            other = a[4] if len(a) > 4 else p
            if "." in other:  # "thing.part": a part of something else again
                out.append([*other.split("."), *a[:4]])
            elif other == p or other in parts:
                out.append([t, other, *a[:4]])
    return out


def one_part(t, p):
    name = L.PART_NAMES.get((t["id"], p["id"]))
    o = dict(id=p["id"], kind=p["kind"], **(dict(name=name) if name else {}), pivot=spot(p["pivot"]), labels=list(p["label"]))
    if p["axis"]:
        o["axis"] = list(p["axis"])
    o["from"], o["to"] = r(p["a"]), r(p["b"])
    if p["back"]:
        o["back"] = p["back"]
    return o


def things():
    for t in L.THINGS:
        x, z = place(*t["at"])
        o = dict(id=t["id"], name=t["name"], kind=t["kind"], room=t["room"], at=[x, r(t["y"]), z], turn=r(t["turn"]), size=list(t["size"]))
        if t["on"]:
            o["on"] = t["on"]
        if t["small"]:
            o["small"] = True
        o["parts"] = [one_part(t, p) for p in t["parts"]]
        if t["id"] in L.SWITCHES:
            o["lamps"] = list(L.SWITCHES[t["id"]])
        o["uses"] = [one_use(s) for s in t["uses"]]
        for u in o["uses"]:
            moves = acts(t, u["do"], u["clip"])
            if moves:
                u["acts"] = moves
        if t["cover"]:
            o["cover"] = t["cover"]
        solid = list(boxes(t))
        if solid:
            o["boxes"] = solid
        yield o
    for name, title, room, hinge, angle, s, handle in L.DOORS:
        o, middle, wall, flat = opening(name)
        hx, hz = place(*hinge)
        x, z = place(*middle)
        doing = lambda do, label, clip: dict(
            do=do, label=label, stand=stand(s), clip=clip, touch=spot(handle), acts=[[name, "leaf", *a] for a in L.ACTS[clip]]
        )
        leaf = {"id": "leaf", "kind": "hinge", "pivot": [hx, 0.0, hz], "labels": ["Open", "Close"], "axis": [0, 1, 0], "from": 0.0, "to": r(angle)}
        yield dict(
            id=name,
            name=title,
            kind="door",
            room=room,
            at=[x, 0.0, z],
            turn=r(L.SOUTH if flat else L.EAST),
            size=[o[3], o[5], wall[3]],
            parts=[leaf],
            uses=[doing("open", "Open the door", "door_open"), doing("close", "Close the door", "door_close")],
        )
    for name, title, room, far_, s, handle, out in L.SLIDERS:
        o, middle, wall, flat = opening(name)
        x, z = place(*middle)
        acts_ = [[name, "leaf", *a] for a in L.ACTS["door_slide"]]
        axis = [1, 0, 0] if flat else [0, 0, 1]
        yield dict(
            id=name,
            name=title,
            kind="slider",
            room=room,
            at=[x, 0.0, z],
            turn=r(L.SOUTH if flat else L.EAST),
            size=[o[3], o[5], wall[3]],
            parts=[{"id": "leaf", "kind": "slide", "pivot": [x, 1.1, z], "labels": ["Open", "Close"], "axis": axis, "from": 0.0, "to": far_}],
            uses=[
                dict(do="open", label="Open the " + title.lower(), stand=stand(s), clip="door_slide", touch=spot(handle), acts=acts_),
                dict(do="look", label="Look out", stand=stand(out), clip="window_look"),
            ],
        )


def opening(name):
    """an opening, its middle in the plan, its wall, and whether that runs from west to east"""
    o = next(q for q in L.OPENINGS if q[0] == name)
    wall = next(w for w in L.WALLS if w[0] == o[1])
    flat = wall[1][1] == wall[2][1]
    return o, (o[2], wall[1][1]) if flat else (wall[1][0], o[2]), wall, flat


def openings():
    for name, _, _, wide, sill, top, kind, _ in L.OPENINGS:
        _, middle, wall, flat = opening(name)
        yield dict(id=name, kind=kind, at=list(place(*middle)), along="x" if flat else "z", wide=wide, sill=sill, top=top, thick=wall[3])
    for k, (a, b) in enumerate(L.WIDE):
        flat, middle = a[1] == b[1], ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        long = r(math.dist(a, b))
        yield dict(
            id=f"wide_{k}", kind="wide", at=list(place(*middle)), along="x" if flat else "z", wide=long, sill=0.0, top=L.WIDE_TOP, thick=L.INNER
        )


def rooms():
    names = [p[0] for p in L.PORTALS]
    for i, name, b in L.ROOMS:
        look = L.LOOK[i]
        o = dict(id=i, name=name, box=[*place(b[0], b[1]), *place(b[2], b[3])], lights=list(look.get("lights", ())))
        if look.get("window"):
            o["window"] = names.index(look["window"])
        if i in L.OUTDOOR:
            o["outdoor"] = True
        yield o


def windows():
    """the openings daylight comes through: middle, half its width as a vector, half its height"""
    for name, u, y, v, wide, high, axis, _ in L.PORTALS:
        x, z = place(u, v)
        yield dict(id=name, at=[x, y, z], half=[wide, 0, 0] if axis == "u" else [0, 0, wide], high=high)


def water():
    W, out = L.WATER, {}
    out["taps"] = [dict(thing=t, part=p, at=spot(at), low=low, warmth=warmth) for t, p, at, low, warmth in W.get("taps", ())]
    if W.get("shower"):
        t, p, at, wide, warmth = W["shower"]
        out["shower"] = dict(thing=t, part=p, at=spot(at), wide=wide, warmth=warmth)
    if W.get("bath"):
        out["bath"] = dict(W["bath"], at=list(place(*W["bath"]["at"])))
    if W.get("towel"):
        out["towel"] = dict(W["towel"], at=list(W["towel"]["at"]))
    return out


def grips():
    """how the things are held that somebody holds here"""
    held = {s["holds"] for t in L.THINGS for s in t["uses"] if s["holds"]}
    names = held | {t["kind"] for t in L.THINGS if t["id"] in held}
    clips = {s["clip"] for t in L.THINGS for s in t["uses"]}
    return {k: g for k, g in GRIPS.items() if k.split()[0] in names and set(k.split()[1:]) <= clips}


def made():
    head, free = grid()
    head["free"] = base64.b64encode(np.packbits(free.ravel(), bitorder="little").tobytes()).decode()
    walls = [[*place(*p), *place(*q), r(high), r(thick)] for w in L.WALLS for p, q, high, thick in pieces(w)]
    x, z = place(*L.START)
    return dict(
        format="neural-home 1",
        notes=NOTES,
        mesh=NAME + ".bin",
        ceiling=L.CEILING,
        start=[x, z, r(L.START_TURN)],
        first=L.AT_FIRST,
        rooms=list(rooms()),
        windows=list(windows()),
        water=water(),
        grips=grips(),
        walls=walls,
        openings=list(openings()),
        walk=head,
        things=list(things()),
    )


def picture(free, seen):
    """the walking grid in letters, for a quick look"""
    marks = {}
    for t in things():
        for s in t["uses"]:
            (x, z), (u, v) = s["stand"][:2], np.array([b for _, _, b in L.ROOMS])[:, :2].min(0)
            marks[int((z + L.SHIFT[1] - v) / CELL), int((x + L.SHIFT[0] - u) / CELL)] = "o"
    for z in range(free.shape[0]):
        print("".join(marks.get((z, x)) or ("." if seen[z, x] else "," if free[z, x] else "#") for x in range(free.shape[1])))


def main(folder, show=False):
    data, file = made(), Path(folder) / (NAME + ".json")
    file.parent.mkdir(exist_ok=True)
    text = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace('{"id":', '\n{"id":')
    for k in list(data)[1:]:
        text = text.replace(f'"{k}":', f'\n"{k}":', 1)
    file.write_text(text + "\n")
    _, free = grid()
    u, v = (int((a - b) / CELL) for a, b in zip(L.START, np.array([b for _, _, b in L.ROOMS])[:, :2].min(0)))
    seen = reachable(free, (v, u))
    if show:
        picture(free, seen)
    uses = sum(len(t["uses"]) for t in data["things"])
    print(len(data["things"]), "things,", uses, "uses,", int((free & ~seen).sum()), "free cells nobody can get to,", file.stat().st_size, "bytes")


if __name__ == "__main__":
    words = [w for w in sys.argv[1:] if w != "--show"]
    main(words[0] if words else Path(__file__).parents[1] / "home", "--show" in sys.argv)
