"""Bedroom, study, bathroom, plants and lamps: {part: Shape} in the thing's own frame, "" is what does not move.
`soft` pieces give way: mattress and pillows under somebody, cushions in their arms, and everything of cloth when it is carried. The duvets
are made on the page."""

import math

import numpy as np

import shapes as S
from furnish_hall import BOOKS, BRASS, INK, OAK, bulb, coat, leg, lying_books, paint, picture_frame, row_of_books, shade, vase
from furnish_kitchen import CREAM, ball, bar, bottle, jar, knobs, tap, towels
from shapes import Shape, lathe, plate, rbox, rod, slab, soft_box, tube

SHEET, CLAY, SAGE = "#f3eee4", "#b4694a", "#87977f"


# ---------------------------------------------------------------- beds
def pillow(w, d, seed, colour, m="linen"):
    s = S.cushion(w, d, 0.17, m, seed, 18, piping=None).turned("x", -math.pi / 2)
    return paint(s, colour)


def upright(seed, colour):
    """a cushion that leans on the head of the bed; its middle is above the origin"""
    return pillow(0.60, 0.40, seed, colour).turned("x", 1.02).moved(0, 0.205, 0)


def bed_cushion(t):
    return {"": upright(10, CLAY)}


def bed(t):
    w, high, d = t["size"]
    double, top = w > 1.2, 0.52
    s = Shape()
    frame = 0.055
    for x in (-1, 1):
        s += rbox(frame, 0.15, d - 0.06, 0.008, OAK, (x * (w - frame) / 2, 0.235, 0.03), grain="z", cell=0.12)
    s += rbox(w - 2 * frame, 0.15, frame, 0.008, OAK, (0, 0.235, d / 2 - frame / 2), grain="x", cell=0.12)
    for x in (-1, 1):
        for z in (d / 2 - 0.10, -d / 2 + 0.14):
            s += leg(x * (w / 2 - 0.09), z, 0.165, r0=0.021, r1=0.015, lean=0.12)
    s += rbox(w - 0.10, 0.02, d - 0.10, 0, OAK, (0, 0.245, 0.02), only="-y+y")
    # head: upholstered fields between oak, or plain oak for the narrow one
    if double:
        n, field = 4, (w - 0.02) / 4
        for k in range(n):
            s += soft_box(field - 0.004, high - 0.30, 0.075, "boucle", 0.03, 0.05, 0.012, 40 + k, wrinkle=0.001).moved(
                (k - 1.5) * field, 0.30 + (high - 0.30) / 2, -d / 2 + 0.045
            )
        s += rbox(w, 0.035, 0.09, 0.010, OAK, (0, 0.285, -d / 2 + 0.045), grain="x")
    else:
        for x in (-1, 1):
            s += tube([(x * (w / 2 - 0.025), 0, -d / 2 + 0.03), (x * (w / 2 - 0.025), high, -d / 2 + 0.03)], 0.020, OAK, 14)
        s += rbox(w - 0.09, 0.30, 0.022, 0.006, OAK, (0, high - 0.18, -d / 2 + 0.03), grain="x")
    # mattress with its sheet
    long = d - 0.13
    m = soft_box(w - 0.115, top - 0.255, long, "linen", 0.055, 0.035, 0.010, 7, wrinkle=0.0022, seg=4).moved(
        0, 0.255 + (top - 0.255) / 2 - 0.005, 0.035
    )
    soft = paint(m, SHEET).flag(soft=1.0)
    rows = [(-0.40, "#ffffff"), (0.40, "#ffffff")] if double else [(0, "#ffffff")]
    for k, (x, c) in enumerate(rows):
        soft += pillow(0.66 if double else 0.62, 0.44, 3 + k, c).turned("x", 0.16).moved(x, top + 0.075, -d / 2 + 0.34).flag(soft=0.6)
        if double and not k:  # the other one can be taken
            soft += upright(9, "#d8b99a").flag(soft=0.6).moved(x * 1.02, top, -d / 2 + 0.245)
    return {"": s, "soft": soft}


def bedside(t):
    w, h, d = t["size"]
    s = Shape()
    for x in (-1, 1):
        s += rbox(0.018, 0.24, d, 0.003, OAK, (x * (w - 0.018) / 2, h - 0.12, 0), cell=0.10)
    for y in (h - 0.009, h - 0.231):
        s += rbox(w - 0.036, 0.018, d, 0.003, OAK, (0, y, 0), grain="x", cell=0.10)
    s += rbox(w - 0.036, 0.22, 0.006, 0, OAK, (0, h - 0.12, -d / 2 + 0.006), only="+z").flag(inner=True)
    for x in (-1, 1):
        for z in (-1, 1):
            s += leg(x * (w / 2 - 0.05), z * (d / 2 - 0.05), h - 0.24, r0=0.014, r1=0.009, lean=0.10)
    dw, dh, z = w - 0.042, 0.15, d / 2
    q = rbox(dw, dh, 0.016, 0.003, OAK, (0, h - 0.14, z - 0.010), grain="x") + knobs().moved(0, h - 0.14, z - 0.002)
    q += (
        rbox(dw - 0.03, 0.008, d - 0.05, 0, OAK, (0, h - 0.200, -0.02), only="+y")
        + rbox(dw - 0.03, 0.09, 0.008, 0, OAK, (0, h - 0.155, -d / 2 + 0.02), grain="x")
    ).flag(inner=True)
    for x in (-1, 1):
        q += rbox(0.010, 0.09, d - 0.05, 0.001, OAK, (x * (dw - 0.04) / 2, h - 0.155, -0.02), grain="z").flag(inner=True)
    q += (
        lying_books(1, 3, 0.11, 0.17).moved(-0.06, h - 0.196, -0.02)
        + paint(rbox(0.07, 0.02, 0.05, 0.006, "plastic", (0.09, h - 0.186, 0.04)), "#87977f")
        + jar(0.022, 0.04, "#f1ebe0").moved(0.10, h - 0.196, -0.06)
    ).flag(inner=True)
    return {"": s, "drawer": q}


def bedside_lamp(t):
    s = paint(
        lathe(
            [(0, 0), (0.050, 0), (0.055, 0.010), (0.062, 0.055), (0.048, 0.105), (0.018, 0.135), (0.010, 0.150), (0.010, 0.215), (0, 0.215)],
            "ceramic",
            36,
        ),
        CLAY if t["id"].endswith("n") else SAGE,
    )
    s += shade(0.092, 0.066, 0.155, 0.215) + bulb(0.022, 0.275)
    return {"": s}


def alarm(t):
    r = 0.043
    s = paint(
        lathe([(0, -0.022), (r, -0.022), (r + 0.003, -0.018), (r + 0.003, 0.020), (r, 0.024), (r - 0.004, 0.020), (0, 0.019)], "paint", 32)
        .turned("x", math.pi / 2)
        .moved(0, 0.058, 0),
        "#2f4a4f",
    )
    s += plate(0.001, 0.001, "paper", (0, 0.058, 0.020), up=(0, 0, 1)) + paint(
        rod(r - 0.005, 0.0008, "paper", 32).turned("x", math.pi / 2).moved(0, 0.058, 0.0195), "#f4efe2"
    )
    for a, l in ((0.7, 0.020), (-1.9, 0.030)):
        s += paint(rbox(0.0022, l, 0.001, 0, "black", (0, l / 2, 0)).turned("z", a).moved(0, 0.058, 0.0212), INK)
    for x in (-1, 1):
        s += paint(
            lathe([(0.016, 0), (0.014, 0.008), (0.006, 0.013), (0, 0.014)], "brass", 16).turned("z", -x * 0.5).moved(x * 0.026, 0.098, 0), BRASS
        )
        s += paint(tube([(x * 0.022, 0.022, 0), (x * 0.032, 0, 0.006)], 0.004, "brass", 8), BRASS)
    return {"": s}


def wardrobe(t):
    w, h, d = t["size"]
    side, z = 0.024, d / 2
    s = Shape()
    for x in (-1, 1):
        s += rbox(side, h, d, 0.003, OAK, (x * (w - side) / 2, h / 2, 0), cell=0.15)
    for y in (h - 0.012, 0.07):
        s += rbox(w - 2 * side, 0.024, d - 0.01, 0.002, OAK, (0, y, -0.005), grain="x", cell=0.15)
    s += rbox(w - 2 * side, 0.058, 0.016, 0, OAK, (0, 0.029, z - 0.05), only="+z", grain="x")
    back = rbox(w - 2 * side, h - 0.10, 0.006, 0, OAK, (0, h / 2 + 0.03, -z + 0.006), only="+z", cell=0.15)
    back += rbox(0.020, h - 0.10, d - 0.10, 0, OAK, (0.12, h / 2 + 0.03, -0.05), only="+x-x+z", cell=0.15) + rbox(
        w - 2 * side, 0.020, d - 0.10, 0, OAK, (0, 1.90, -0.05), only="+y-y+z", grain="x", cell=0.15
    )
    for y in (0.45, 0.82, 1.19, 1.54):
        back += rbox(w / 2 - 0.12 - side, 0.018, d - 0.12, 0, OAK, ((w / 2 - side + 0.12) / 2, y, -0.05), only="+y-y+z", grain="x", cell=0.15)
    back += paint(tube([(-w / 2 + side, 1.80, -0.04), (0.11, 1.80, -0.04)], 0.012, "brass", 12), BRASS)
    # clothes on hangers, folded ones on the boards, boxes above
    colours = ("#2f4a4f", "#e6dcc8", "#b4694a", "#35506b", "#d9a441", "#f1ebe0", "#6d5b4b", "#87977f", "#4b3b47", "#c9b7a0", "#8a3b2e")
    for k, c in enumerate(colours):
        long = (0.95, 1.15, 0.72, 0.80, 1.05, 0.70)[k % 6]
        back += (
            coat(0.40, long, c, 50 + k)
            .scaled(1, 1, 0.45)
            .turned("y", math.pi / 2 + (k % 3 - 1) * 0.07)
            .moved(-w / 2 + 0.10 + k * 0.082, 1.795 - long - 0.02, -0.04)
        )
    for k, y in enumerate((0.08, 0.46, 0.83, 1.20, 1.55)):
        back += towels(w / 2 - 0.20, 0.42, [colours[(k * 3 + j) % 11] for j in range(2)]).moved((w / 2 - side + 0.12) / 2, y + 0.001, -0.06)
    for x, c in ((-0.55, CREAM), (0.02, "#c9a880"), (0.55, CREAM)):
        back += (
            S.rbox(0.44, 0.20, 0.36, 0.01, "jute", (x, 2.01, -0.06), seg=2, cell=0.10)
            if c != CREAM
            else paint(rbox(0.44, 0.19, 0.36, 0.006, "matt", (x, 2.006, -0.06)), c)
        )
    back += plate(w - 0.3, 0.03, "bulb", (0, 1.885, z - 0.10), up=(0, -1, 0))
    s += back.flag(inner=True)

    def door(x, zz, wide):
        q = rbox(wide, h - 0.13, 0.022, 0.003, OAK, (x, h / 2 + 0.03, zz), cell=0.15)
        for k in range(24):
            q += rbox(0.012, h - 0.15, 0.010, 0.003, OAK, (x - wide / 2 + 0.03 + k * (wide - 0.06) / 23, h / 2 + 0.03, zz + 0.015), only="+z+x-x")
        return q

    wide = w / 2 - side + 0.03
    for zz in (z - 0.015, z - 0.045):
        s += rbox(w - 2 * side, 0.012, 0.004, 0, "black", (0, h - 0.03, zz + 0.012), c=INK)
    grip = lambda x, zz: paint(rbox(0.022, 0.30, 0.008, 0.004, "brass", (x, 1.05, zz + 0.022), seg=2), BRASS)
    return {
        "": s,
        "left": door(-w / 4 + side / 2, z - 0.045, wide) + grip(-w / 2 + side + 0.06, z - 0.045),
        "right": door(w / 4 - side / 2, z - 0.013, wide) + grip(w / 2 - side - 0.06, z - 0.013),
    }


def mirror(t):
    """leans at the wall"""
    w, h, d = t["size"]
    b = 0.035
    s = Shape()
    o = S.outline(w - b, h - b, 0.30, 14)
    ring = np.stack([o[:, 0], o[:, 1] + h / 2, 0 * o[:, 0]], 1)
    s += tube(ring, 0.016, OAK, 10, closed=True)
    c = np.concatenate([[[0, h / 2, 0]], ring])
    n = len(ring)
    fan = np.array([[0, j + 1, (j + 1) % n + 1] for j in range(n)])
    q = np.cross(c[fan[0, 1]] - c[0], c[fan[0, 2]] - c[0])
    s += S.piece(c + [0, 0, 0.004], np.tile([0, 0, 1.0], (n + 1, 1)), c[:, :2], fan if q[2] > 0 else fan[:, ::-1], "mirror")
    s += S.piece(c - [0, 0, 0.006], np.tile([0, 0, -1.0], (n + 1, 1)), c[:, :2], fan[:, ::-1] if q[2] > 0 else fan, "matt", c="#6b5a48")
    return {"": s.turned("x", -0.035).moved(0, 0, 0.02)}


def mirror_bath(t):
    w, h, d = t["size"]
    s = rbox(w, h, 0.018, 0.003, OAK, (0, h / 2, 0), grain="x") + plate(w - 0.04, h - 0.04, "mirror", (0, h / 2, 0.0095), up=(0, 0, 1))
    return {
        "": s
        + rbox(w - 0.1, 0.02, 0.05, 0.004, "brass", (0, h + 0.03, 0.03), c=BRASS)
        + plate(w - 0.12, 0.03, "bulb", (0, h + 0.019, 0.03), up=(0, -1, 0))
    }


# ---------------------------------------------------------------- plants
def leaf_mesh(base, along, side, long, wide, m=5, droop=0.3, split=0):
    """one leaf from its base in the direction `along`, bent down towards the tip"""
    along, side = along / np.linalg.norm(along), side / np.linalg.norm(side)
    up = np.cross(side, along)
    up *= 1 if up[1] >= 0 else -1
    v, n, f = [], [], []
    for i in range(m + 1):
        a = i / m
        mid = base + along * long * a - np.array([0, 1, 0]) * droop * long * a * a
        half = wide / 2 * math.sin(math.pi * min(1, a * 0.92 + 0.06) ** 0.75) * (1 if not split or i % 2 == 0 else 1 - split)
        v += [mid - side * half + up * half * 0.22, mid, mid + side * half + up * half * 0.22]
        n += [up - side * 0.25, up, up + side * 0.25]
        if i:
            k = 3 * i
            f += [[k - 3, k - 2, k + 1], [k - 3, k + 1, k], [k - 2, k - 1, k + 2], [k - 2, k + 2, k + 1]]
    return np.array(v), np.array(n), np.array(f)


def leaves(items, colour):
    v, n, f, k = [], [], [], 0
    for a, b, c in items:
        v.append(a)
        n.append(b)
        f.append(c + k)
        k += len(a)
    v = np.concatenate(v)
    n = np.concatenate(n)
    return S.piece(v, n / np.linalg.norm(n, axis=1, keepdims=True), v[:, [0, 1]], np.concatenate(f), "leaf", c=colour, two=True)


def clay_pot(r, h, colour, m="matt"):
    s = paint(
        lathe(
            [(0, 0), (r * 0.72, 0), (r * 0.76, 0.01), (r, h - 0.03), (r * 1.05, h - 0.03), (r * 1.05, h), (r * 0.94, h), (r * 0.92, h - 0.03)],
            m,
            40,
            sharp=[3, 4],
        ),
        colour,
    )
    return s + paint(lathe([(r * 0.93, h - 0.035), (r * 0.5, h - 0.025), (0, h - 0.02)], "matt", 24), "#3a2c22")


def plant(t):
    w, h, d = t["size"]
    rng = np.random.default_rng(sum(map(ord, t["id"])))
    items, s = [], Shape()
    if t["id"] in ("plant_big", "plant_balcony"):  # a small tree
        olive = t["id"] == "plant_balcony"
        r, ph = (0.17, 0.30) if olive else (0.18, 0.34)
        s += clay_pot(r, ph, "#c08a63" if olive else CREAM, "matt")
        trunk = S.curve([(0, ph - 0.03, 0), (0.02, ph + 0.25, 0.01), (-0.01, h * 0.62, -0.01), (0.015, h * 0.85, 0.0)], 6)
        s += paint(tube(trunk, np.linspace(0.015, 0.007, len(trunk)), "matt", 9), "#7a6248")
        for k in range(26 if olive else 0):
            a, y = k * 2.4, h * rng.uniform(0.52, 0.86)
            tip = np.array([math.sin(a) * rng.uniform(0.12, 0.24), y + rng.uniform(0.02, 0.16), math.cos(a) * rng.uniform(0.12, 0.24)])
            q = S.curve([(0, y - 0.04, 0), tip * [0.5, 1, 0.5] + [0, -0.02, 0], tip], 4)
            s += paint(tube(q, 0.003, "matt", 5, caps=False), "#8a7a62")
            for j in range(14):
                p = q[min(len(q) - 1, 2 + j % (len(q) - 2))] + rng.normal(0, 0.006, 3)
                b = rng.uniform(0, S.TAU)
                al = np.array([math.sin(b), rng.uniform(-0.1, 0.7), math.cos(b)])
                items.append(leaf_mesh(p, al, np.cross(al, [0, 1.0, 0]) + 1e-6, rng.uniform(0.035, 0.055), 0.011, 2, 0.05))
        if not olive:
            for k in range(34):
                y = np.interp(k / 33, [0, 1], [h * 0.42, h * 0.90])
                a = k * 2.399
                p = np.array([np.interp(y, trunk[:, 1], trunk[:, 0]), y, np.interp(y, trunk[:, 1], trunk[:, 2])])
                al = np.array([math.sin(a), 0.35 + 0.7 * (k / 33), math.cos(a)])
                items.append(leaf_mesh(p + al * 0.02, al, np.cross(al, [0, 1.0, 0]), rng.uniform(0.18, 0.25), rng.uniform(0.12, 0.16), 6, 0.30))
        s += leaves(items, "#7d8f6b" if olive else "#3f6b3c")
    elif t["id"] == "plant_shelf":  # trailing leaves
        s += clay_pot(0.075, 0.13, SAGE, "ceramic")
        for k in range(15):
            a, long = k * 2.4, rng.uniform(0.10, 0.30)
            out = np.array([math.sin(a), 0, math.cos(a)])
            q = S.curve(
                [
                    (0, 0.12, 0),
                    out * 0.06 + [0, 0.20, 0],
                    out * 0.12 + [0, 0.19, 0],
                    out * (0.13 + long * 0.1) + [0, max(0.02, 0.19 - long * 0.6), 0],
                ],
                5,
            )
            s += paint(tube(q, 0.0016, "matt", 4, caps=False), "#6f8a4d")
            for j in range(3, len(q), 2):
                b = a + rng.uniform(-1.2, 1.2)
                al = np.array([math.sin(b), rng.uniform(-0.3, 0.4), math.cos(b)])
                items.append(leaf_mesh(q[j], al, np.cross(al, [0, 1.0, 0]), 0.045, 0.036, 3, 0.25))
        s += leaves(items, "#5b8f4c")
    else:  # wide leaves with slits on long stems
        s += clay_pot(0.16, 0.28, "#b9704f")
        for k in range(15):
            a, high = k * 2.4, rng.uniform(0.45, 1) * (h - 0.28)
            out = np.array([math.sin(a), 0, math.cos(a)])
            tip = out * rng.uniform(0.10, 0.19) + [0, 0.26 + high, 0]
            q = S.curve([(0, 0.25, 0), tip * [0.35, 0.75, 0.35] + [0, 0.05, 0], tip], 5)
            s += paint(tube(q, 0.0045, "matt", 6, caps=False), "#5a8048")
            al = out + [0, 0.15, 0]
            items.append(leaf_mesh(tip, al, np.cross(al, [0, 1.0, 0]), rng.uniform(0.17, 0.23), rng.uniform(0.17, 0.22), 8, 0.45, split=0.38))
        s += leaves(items, "#4b7d45")
    return {"": s}


# ---------------------------------------------------------------- lamps
def ceiling_lamp(t):
    """a shallow paper drum under the ceiling"""
    w, h, _ = t["size"]
    s = shade(w / 2, w / 2, h - 0.03, 0) + paint(rod(0.05, 0.03, "brass", 28, (0, h - 0.03, 0)), BRASS)
    s += paint(lathe([(0, 0.012), (w / 2 - 0.004, 0.010)], "shade", 40), "#f8efe0") + bulb(0.03, 0.07)
    return {"": s}


def dining_lamp(t):
    """woven dome on a cord"""
    w, h, _ = t["size"]
    r = w / 2
    s = Shape()
    form = [(r * math.sin(a), 0.03 + 0.23 * (math.cos(a) - math.cos(1.45))) for a in np.linspace(1.45, 0.16, 12)]
    s += paint(lathe(form, "shade", 48) + lathe(form[::-1], "shade", 48).scaled(0.985, 1, 0.985), "#d9b98c")
    for k in range(0, 48):
        a = k * S.TAU / 48
        s += paint(
            tube([(q[0] * math.sin(a) * 1.004, q[1], q[0] * math.cos(a) * 1.004) for q in form[::2]], 0.0018, "matt", 4, caps=False), "#b88f5c"
        )
    s += (
        paint(tube([(0, 0.26, 0), (0, h, 0)], 0.003, "black", 6), INK)
        + paint(rod(0.022, 0.05, "brass", 18, (0, 0.235, 0)), BRASS)
        + paint(rod(0.05, 0.02, "brass", 28, (0, h - 0.02, 0)), BRASS)
    )
    return {"": s + bulb(0.032, 0.13)}


def lamp_desk(t):
    s = paint(lathe([(0, 0), (0.075, 0), (0.08, 0.006), (0.08, 0.016), (0.01, 0.020), (0, 0.020)], "brass", 36), BRASS)
    a, b, c = np.array([0, 0.02, -0.0]), np.array([0, 0.26, -0.12]), np.array([0, 0.42, 0.08])
    s += paint(
        tube([a, b], 0.006, "brass", 10)
        + tube([b, c], 0.006, "brass", 10)
        + ball(0.011, BRASS, "brass", 1, tuple(b - [0, 0.011, 0]))
        + ball(0.010, BRASS, "brass", 1, tuple(c - [0, 0.01, 0])),
        BRASS,
    )
    head = lathe([(0.060, 0), (0.052, 0.035), (0.022, 0.075), (0.010, 0.080), (0, 0.081)], "paint", 32) + lathe(
        [(0.020, 0.073), (0.050, 0.034), (0.058, 0)], "white", 32, c="#ffffff"
    )
    s += (paint(head, SAGE) + bulb(0.018, 0.028)).turned("x", -0.55).moved(0, 0.345, 0.135)
    return {"": s}


# ---------------------------------------------------------------- study
def desk(t):
    w, h, d = t["size"]
    s = slab(w, d, 0.026, 0.03, OAK, (0, h - 0.026, 0), 6, 0.004, top_flat=0.012)
    for x in (-1, 1):
        for z in (-1, 1):
            s += leg(x * (w / 2 - 0.06), z * (d / 2 - 0.06), h - 0.026, r0=0.020, r1=0.013, lean=0.05)
    s += rbox(w - 0.16, 0.09, 0.018, 0.002, OAK, (0, h - 0.072, -d / 2 + 0.07), grain="x")
    x0 = -0.45  # the drawer hangs under the top on the right of whoever sits there
    for x in (-1, 1):
        s += rbox(0.014, 0.11, d - 0.14, 0.002, OAK, (x0 + x * 0.22, h - 0.081, 0.0), grain="z")
    s += rbox(0.43, 0.010, d - 0.14, 0, OAK, (x0, h - 0.131, 0), only="-y")
    z = d / 2 - 0.055
    q = rbox(0.42, 0.092, 0.016, 0.003, OAK, (x0, h - 0.078, z), grain="x") + bar(0.12).moved(x0, h - 0.078, z + 0.008)
    q += (
        rbox(0.40, 0.008, d - 0.20, 0, OAK, (x0, h - 0.118, -0.02), only="+y")
        + paint(rbox(0.10, 0.012, 0.15, 0.002, "matt", (x0 - 0.10, h - 0.108, 0)), CLAY)
    ).flag(inner=True)
    for k in range(5):
        q += paint(tube([(x0 + 0.02 + k * 0.016, h - 0.110, -0.08), (x0 + 0.03 + k * 0.016, h - 0.110, 0.09)], 0.0035, "matt", 6), BOOKS[k * 2]).flag(
            inner=True
        )
    for x in (-1, 1):
        q += rbox(0.010, 0.05, d - 0.20, 0.001, OAK, (x0 + x * 0.20, h - 0.095, -0.02), grain="z").flag(inner=True)
    s += (paint(rod(0.036, 0.10, "ceramic", 28), CREAM)).moved(0.56, h, -0.18)
    for k in range(6):
        a = k * 1.05
        s += paint(
            tube(
                [
                    (0.56 + math.sin(a) * 0.015, h + 0.01, -0.18 + math.cos(a) * 0.015),
                    (0.56 + math.sin(a) * 0.032, h + 0.155 + k % 3 * 0.012, -0.18 + math.cos(a) * 0.032),
                ],
                0.0034,
                "matt",
                6,
            ),
            BOOKS[(k * 3) % 16],
        )
    s += lying_books(3, 17).turned("y", math.pi / 2 + 0.1).moved(0.52, h, 0.10)
    return {"": s, "drawer": q}


def desk_chair(t):
    w, h, d = t["size"]
    s = soft_box(0.48, 0.07, 0.47, "wool", 0.03, 0.04, 0.010, 3, wrinkle=0.001).moved(0, 0.43, 0.02).flag(c=SAGE)
    back = slab(0.42, 0.32, 0.024, 0.10, OAK, (0, 0, 0), 8, 0.008, cell=None).turned("x", math.pi / 2).moved(0, 0.72, -0.21)
    s += back.bent(lambda v: v + np.stack([0 * v[:, 0], 0 * v[:, 0], (v[:, 0] / 0.21) ** 2 * 0.035], 1))
    for x in (-1, 1):
        s += paint(tube([(x * 0.12, 0.40, -0.17), (x * 0.12, 0.55, -0.225), (x * 0.10, 0.72, -0.215)], 0.009, "black", 8), INK)
    s += paint(rod(0.022, 0.32, "black", 16, (0, 0.085, 0)), INK)
    for k in range(5):
        a = k * S.TAU / 5
        e = np.array([math.sin(a) * 0.25, 0.065, math.cos(a) * 0.25])
        s += paint(tube([(0, 0.10, 0), e], [0.018, 0.011], "black", 8), INK) + paint(
            rod(0.024, 0.022, "rubber", 16).turned("x", math.pi / 2).moved(e[0], 0.026, e[2] - 0.011), "#2a2a2a"
        )
    return {"draw": s}


def laptop(t):
    w, h, d = t["size"]
    base = rbox(w, 0.012, d, 0.005, "steel", (0, 0.006, 0), c="#c3c6ca", seg=2) + rbox(
        w - 0.04, 0.0006, d * 0.48, 0, "black", (0, 0.0122, -0.035), only="+y", c="#26282b"
    )
    for r in range(5):
        for k in range(12):
            base += rbox(0.0195, 0.0012, 0.0165, 0.0004, "black", (-w / 2 + 0.038 + k * 0.0222, 0.0128, -0.082 + r * 0.0205), only="+y", c="#33363a")
    base += rbox(0.10, 0.0004, 0.065, 0, "steel", (0, 0.0122, 0.066), only="+y", c="#aeb2b7")
    lid = rbox(w, 0.007, d, 0.003, "steel", (0, 0.0165, 0), c="#c3c6ca", seg=2) + plate(w - 0.012, d - 0.016, "laptop", (0, 0.0128, 0), up=(0, -1, 0))
    p = lid.pieces[-1]
    q = p["v"]
    p["uv"] = np.stack([q[:, 0] / (w - 0.012) + 0.5, 0.5 - q[:, 2] / (d - 0.016)], 1)  # seen when it stands open: its front edge becomes the top
    return {"": base, "lid": lid}


def shelf_study(t):
    w, h, d = t["size"]
    s = Shape()
    levels = [0.10, 0.46, 0.82, 1.18, h - 0.001]
    for x in (-1, 1):
        for z in (-1, 1):
            s += paint(rbox(0.018, h, 0.018, 0.003, "black", (x * (w - 0.018) / 2, h / 2, z * (d - 0.018) / 2)), INK)
    for y in levels:
        s += rbox(w - 0.036, 0.024, d, 0.003, OAK, (0, y - 0.012, 0), grain="x", cell=0.08)
    put = lambda q, x, k, z=0.0: q.moved(x, levels[k] + 0.0005, z)
    s += (
        put(row_of_books(0.94, 0.34, 31, fill=0.95), 0, 2)
        + put(row_of_books(0.55, 0.34, 32, fill=1), -0.22, 3)
        + put(vase(2, CLAY, "matt"), 0.22, 3)
        + put(lying_books(3, 33), 0.40, 3)
    )
    s += (
        put(row_of_books(0.40, 0.34, 34, fill=1), 0.30, 1)
        + put(lying_books(5, 35).turned("y", 1.5), -0.05, 1)
        + put(paint(rbox(0.30, 0.22, 0.26, 0.008, "matt", (0, 0.11, 0)), SAGE), -0.33, 1)
    )
    for x in (-0.26, 0.26):
        s += put(rbox(0.46, 0.26, 0.28, 0.02, "jute", (0, 0.13, 0), seg=2, cell=0.08), x, 0)
    s += (
        put(globe(), -0.34, 4)
        + put(row_of_books(0.30, 0.30, 36, fill=1), 0.05, 4)
        + put(picture_frame(0.20, 0.26, "art", (0.333, 0, 0.667, 1.0)).turned("x", -0.12), 0.36, 4)
    )
    return {"": s}


def globe():
    s = paint(rod(0.05, 0.012, "walnut", 28), "#ffffff") + paint(rod(0.006, 0.03, "brass", 10, (0, 0.012, 0)), BRASS)
    a = np.linspace(-0.35, math.pi + 0.1, 24)
    s += paint(tube(np.stack([0.098 * np.sin(a + 0.4), 0.145 - 0.098 * np.cos(a + 0.4), 0 * a], 1), 0.004, "brass", 8), BRASS)
    s += ball(0.085, "#5f8794", "paint", 1, (0, 0.06, 0))
    rng = np.random.default_rng(4)
    for k in range(9):
        b, c = rng.uniform(0, S.TAU), rng.uniform(0.6, 2.4)
        s += paint(
            lathe([(0, 0.0862), (0.018 + 0.012 * (k % 3), 0.0845)][::-1], "matt", 9).turned("x", c).turned("y", b).moved(0, 0.145, 0), "#cdb58c"
        )
    return s


def ukulele(t):
    """stands against the wall"""
    o = []
    for y, r in (
        (0, 0.0),
        (0.006, 0.045),
        (0.03, 0.078),
        (0.07, 0.092),
        (0.11, 0.082),
        (0.135, 0.064),
        (0.155, 0.060),
        (0.18, 0.068),
        (0.21, 0.070),
        (0.235, 0.050),
        (0.245, 0.02),
    ):
        o.append((r, y))
    o = np.array(o)
    side = np.concatenate([np.stack([o[:, 0], o[:, 1]], 1), np.stack([-o[::-1, 0], o[::-1, 1]], 1)[1:-1]])
    ring = lambda z, k=1.0: np.stack([side[:, 0] * k, (side[:, 1] - 0.12) * k + 0.12, np.full(len(side), z)], 1)
    q = [ring(-0.03, 0.97), ring(-0.027), ring(0.027), ring(0.03, 0.97)]
    s = S.loft([r[:, [0, 2, 1]] * [1, 1, 1] for r in q], "walnut").turned("x", 0)
    s = Shape([dict(p, v=p["v"][:, [0, 2, 1]], n=p["n"][:, [0, 2, 1]], f=p["f"][:, ::-1]) for p in s.pieces])
    s += paint(rod(0.024, 0.001, "matt", 24).turned("x", math.pi / 2).moved(0, 0.158, 0.0302), "#1f1712") + rbox(
        0.055, 0.008, 0.008, 0.002, "walnut", (0, 0.075, 0.034), grain="x"
    )
    s += rbox(0.034, 0.30, 0.016, 0.004, "walnut", (0, 0.375, 0.030)) + rbox(0.048, 0.085, 0.012, 0.005, "walnut", (0, 0.555, 0.026)).turned(
        "x", -0.10, (0, 0.52, 0.026)
    )
    for k in range(4):
        s += paint(tube([((k - 1.5) * 0.010, 0.075, 0.040), ((k - 1.5) * 0.0075, 0.52, 0.042)], 0.0006, "matt", 4, caps=False), "#f4f0e6")
        s += paint(
            rod(0.005, 0.016, "ceramic", 10)
            .turned("z", math.pi / 2 * (1 if k % 2 else -1))
            .moved((0.024 if k % 2 == 0 else -0.024), 0.54 + (k // 2) * 0.032, 0.022),
            CREAM,
        )
    return {"": s.turned("x", -0.10).moved(0, 0, 0.06)}


# ---------------------------------------------------------------- bathroom
def bathtub(t):
    w, h, d = t["size"]
    rim, white = 0.055, "#f8f7f3"
    o = lambda a, b, y, r=0.12: np.stack([S.outline(a, b, r, 7)[:, 0], np.full(32, y), S.outline(a, b, r, 7)[:, 1]], 1)
    s = Shape()
    # the apron in tiles, the rim, the hollow
    s += rbox(w, h - 0.03, d, 0, "wall_tiles", (0, (h - 0.03) / 2, 0), only="+z+x", cell=0.2)
    inner = [
        o(w - 2 * rim, d - 2 * rim, h),
        o(w - 2 * rim - 0.02, d - 2 * rim - 0.02, h - 0.012),
        o(w - 2 * rim - 0.10, d - 2 * rim - 0.06, h - 0.22),
        o(w - 2 * rim - 0.20, d - 2 * rim - 0.10, 0.16),
        o(w - 2 * rim - 0.34, d - 2 * rim - 0.22, 0.125, 0.10),
    ]
    tub = S.loft(inner, "ceramic", cap=(False, False), closed=False)
    tub = Shape([dict(p, n=-p["n"], f=p["f"][:, ::-1]) for p in tub.pieces])
    e = inner[-1]
    fan = np.array([[0, j + 1, (j + 1) % 32 + 1] for j in range(32)])
    c = np.concatenate([[e.mean(0)], e])
    q = np.cross(c[fan[0, 1]] - c[0], c[fan[0, 2]] - c[0])
    tub += S.piece(c, np.tile([0, 1.0, 0], (33, 1)), c[:, [0, 2]], fan if q[1] > 0 else fan[:, ::-1], "ceramic")
    ring = np.concatenate([S.outline(w, d, 0.004, 7), S.outline(w - 2 * rim, d - 2 * rim, 0.12, 7)])
    v = np.stack([ring[:, 0], np.full(64, h), ring[:, 1]], 1)
    f = np.array([t for k in range(32) for t in ([k, (k + 1) % 32, 32 + (k + 1) % 32], [k, 32 + (k + 1) % 32, 32 + k])])
    q = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
    tub += S.piece(v, np.tile([0, 1.0, 0], (64, 1)), v[:, [0, 2]], f if q[1] > 0 else f[:, ::-1], "ceramic")
    tub += rbox(w, 0.032, 0.004, 0.001, "ceramic", (0, h - 0.016, d / 2 + 0.001), only="+z-y") + rbox(
        0.004, 0.032, d, 0.001, "ceramic", (w / 2 + 0.001, h - 0.016, 0), only="+x-y"
    )
    s += paint(tub, white) + paint(rod(0.022, 0.004, "chrome", 20, (-w / 2 + 0.32, 0.1255, 0)), "#cfd3d6")
    x = -w / 2
    s += paint(
        rod(0.030, 0.012, "brass", 24).turned("z", -math.pi / 2).moved(x, 0.75, 0)
        + tube([(x, 0.75, 0), (x + 0.06, 0.75, 0), (x + 0.13, 0.745, 0), (x + 0.145, 0.715, 0)], 0.013, "brass", 12),
        BRASS,
    )
    # the shower comes from the ceiling, above the place where one stands
    s += paint(
        tube([(-0.02, 2.60, 0), (-0.02, 2.10, 0)], 0.009, "brass", 12)
        + lathe([(0, 0.012), (0.12, 0.012), (0.125, 0.008), (0.125, 0), (0, 0)], "brass", 40, (-0.02, 2.09, 0))
        + rod(0.03, 0.012, "brass", 24, (-0.02, 2.588, 0)),
        BRASS,
    )
    screen = (
        plate(0.50, 1.42, "glass", (-w / 2 + 0.27, h + 0.715, d / 2 - 0.03), up=(0, 0, 1), two=True)
        + paint(rbox(0.012, 1.42, 0.018, 0.002, "brass", (-w / 2 + 0.014, h + 0.715, d / 2 - 0.03)), BRASS)
        + paint(rbox(0.50, 0.012, 0.018, 0.002, "brass", (-w / 2 + 0.27, h + 1.43, d / 2 - 0.03), grain="x"), BRASS)
    )
    s += (
        (bottle(0.17, 0.028, SAGE) + bottle(0.19, 0.030, CREAM).moved(0.075, 0, 0.0) + soap().moved(0.16, 0, 0.0))
        .moved(w / 2 - 0.45, h, -d / 2 + 0.028)
        .scaled(1, 1, 1)
    )
    lever = lambda y: paint(
        tube([(x + 0.012, y, 0.07), (x + 0.035, y, 0.07), (x + 0.045, y + 0.008, 0.07), (x + 0.05, y + 0.055, 0.07)], 0.006, "brass", 8)
        + rod(0.016, 0.012, "brass", 18).turned("z", -math.pi / 2).moved(x, y, 0.07),
        BRASS,
    )
    return {"": s, "screen": screen, "tap": lever(0.75), "shower": lever(1.02)}


def soap():
    return soft_box(0.075, 0.026, 0.048, "paint", 0.011, 0.02, 0.004, 2, seg=2).moved(0, 0.013, 0).flag(c="#d8b99a")


def toilet(t):
    w, h, d = t["size"]
    white = "#f8f7f3"
    egg = lambda k, y, back=-0.20, front=0.27, half=0.180: np.array(
        [
            (half * k * math.sin(a) * (1 if math.cos(a) > 0 else 0.96), y, (front * k if math.cos(a) > 0 else -back * k) * math.cos(a))
            for a in np.linspace(0, S.TAU, 40, endpoint=False)
        ]
    )
    s = S.loft(
        [egg(0.55, 0.13, -0.20, 0.16), egg(0.80, 0.20, -0.21, 0.22), egg(0.97, 0.33), egg(1, 0.385), egg(0.99, 0.395)], "ceramic", cap=(True, False)
    )
    s += Shape(
        [
            dict(p, n=-p["n"], f=p["f"][:, ::-1])
            for p in S.loft([egg(0.72, 0.395), egg(0.68, 0.37), egg(0.55, 0.27), egg(0.25, 0.20)], "ceramic", cap=(False, False)).pieces
        ]
    )
    a, b = egg(0.99, 0.395), egg(0.72, 0.395)
    v, f = np.concatenate([a, b]), np.array([q for k in range(40) for q in ([k, (k + 1) % 40, 40 + (k + 1) % 40], [k, 40 + (k + 1) % 40, 40 + k])])
    q = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
    s += S.piece(v, np.tile([0, 1.0, 0], (80, 1)), v[:, [0, 2]], f if q[1] > 0 else f[:, ::-1], "ceramic")
    s += rbox(0.30, 0.28, 0.05, 0.01, "ceramic", (0, 0.27, -0.245), seg=2)
    s = paint(s, white)
    s += S.piece(egg(0.50, 0.235), np.tile([0, 1.0, 0], (40, 1)), egg(0.50, 0)[:, [0, 2]], [[0, k, k + 1] for k in range(1, 39)], "water", two=True)
    ring = lambda y0, y1, k0: S.loft(
        [egg(k0 * 0.74, y1), egg(k0 * 0.74, y0), egg(k0, y0), egg(k0, y1 - 0.004), egg(k0 * 0.985, y1), egg(k0 * 0.74, y1)],
        "plastic",
        cap=(False, False),
    )
    s += paint(ring(0.398, 0.412, 1.0), white)
    s += paint(rbox(0.24, 0.16, 0.010, 0.003, "white", (0, 1.0, -d / 2 + 0.010), seg=2), "#fbfaf6")
    lid = paint(S.loft([egg(1.0, 0.415), egg(1.0, 0.424), egg(0.96, 0.431)], "plastic"), white)
    flush = paint(
        rbox(0.105, 0.11, 0.008, 0.003, "white", (-0.055, 1.0, -d / 2 + 0.018), seg=2)
        + rbox(0.095, 0.11, 0.008, 0.003, "white", (0.052, 1.0, -d / 2 + 0.018), seg=2),
        "#ffffff",
    )
    roll = paint(rod(0.052, 0.10, "paper", 28).turned("z", math.pi / 2).moved(0.05, 0.72, 0), "#fbf9f4") + paint(
        tube([(-0.07, 0.76, -0.05), (-0.07, 0.72, 0), (0.06, 0.72, 0)], 0.005, "brass", 8), BRASS
    )
    s += roll.turned("y", 0).moved(-0.34, 0, -d / 2 + 0.07) + plate(
        0.10, 0.13, "paper", (-0.34, 0.66, -d / 2 + 0.122), up=(0, 0, 1), c="#fbf9f4", two=True
    )
    return {"": s, "lid": lid, "flush": flush}


def basin(t):
    w, h, d = t["size"]
    z = d / 2
    s = Shape()
    for x in (-1, 1):
        s += rbox(0.020, 0.42, d - 0.02, 0.002, OAK, (x * (w - 0.02) / 2, 0.54, -0.01), cell=0.12)
    s += rbox(w - 0.04, 0.018, d - 0.02, 0, OAK, (0, 0.34, -0.01), only="-y+y+z", grain="x") + slab(
        w, d, 0.028, 0.012, "stone", (0, 0.75, 0), 4, 0.003
    )
    s += rbox(w - 0.04, 0.40, 0.006, 0, OAK, (0, 0.54, -z + 0.01), only="+z", grain="x").flag(inner=True)
    s += rbox(w - 0.04, 0.024, 0.016, 0.002, OAK, (0, 0.735, z - 0.012), grain="x")
    dish = (
        lathe([(0, 0.0), (0.12, 0.0), (0.19, 0.055), (0.205, 0.085), (0.198, 0.085), (0.18, 0.055), (0.11, 0.014), (0, 0.012)], "ceramic", 48)
        .scaled(1.12, 1, 0.92)
        .moved(0, 0.778, 0.025)
    )
    s += paint(dish, "#f8f7f3") + paint(rod(0.018, 0.003, "chrome", 18, (0, 0.790, 0.025)), "#cfd3d6")
    body, lever = tap(0.24, 0.14)
    s += body.moved(0, 0.778, -0.175)
    q = rbox(w - 0.048, 0.36, 0.018, 0.003, OAK, (0, 0.54, z - 0.012), grain="x", cell=0.15) + bar(0.22).moved(0, 0.67, z - 0.003)
    q += (
        rbox(w - 0.09, 0.010, d - 0.10, 0, OAK, (0, 0.39, -0.03), only="+y")
        + towels(w - 0.16, 0.34, ("#ffffff", CLAY, SAGE, CREAM)).moved(0, 0.395, -0.03)
    ).flag(inner=True)
    for x in (-1, 1):
        q += rbox(0.012, 0.20, d - 0.10, 0.001, OAK, (x * (w - 0.10) / 2, 0.485, -0.03), grain="z").flag(inner=True)
    mug = paint(lathe([(0, 0), (0.032, 0), (0.035, 0.095), (0.031, 0.095), (0.029, 0.008), (0, 0.006)], "ceramic", 28), SAGE)
    brushes = []
    for k, c in enumerate(("#e9e2d3", "#35506b")):
        x = -0.012 + k * 0.024
        brushes.append(
            paint(tube([(x, 0.01, 0), (x * 2.2, 0.165, 0.006)], 0.0035, "plastic", 8), c)
            + paint(rbox(0.011, 0.026, 0.010, 0.002, "matt", (x * 2.3, 0.175, 0.010)), "#ffffff")
        )
    s += (mug + brushes[0]).moved(-0.30, 0.778, -0.12) + soap().moved(0.29, 0.778, -0.10) + bottle(0.16, 0.030, CLAY).moved(0.36, 0.778, -0.13)
    return {"": s, "tap": lever.moved(0, 0.778, -0.175), "drawer": q, "toothbrush": brushes[1].moved(-0.30, 0.778, -0.12)}


def towel_rail(t):
    """a short brass rail beside the basin"""
    rail = tube([(-0.13, 0, 0), (-0.13, 0, 0.07), (0.13, 0, 0.07), (0.13, 0, 0)], 0.007, "brass", 10)
    return {"": paint(rail, BRASS).moved(0, 0, -t["size"][2] / 2)}


def towel(t):
    """it hangs over the rail"""
    a, b = np.meshgrid(np.linspace(-0.105, 0.105, 12), np.linspace(-1, 1, 40))
    a, b = a.ravel(), b.ravel()
    y = np.where(abs(b) < 0.06, 0.011, 0.011 - (abs(b) - 0.06) * 0.50 * np.where(b > 0, 1, 0.82))
    z = 0.07 + np.where(abs(b) < 0.06, b / 0.06 * 0.012, np.sign(b) * (0.012 + 0.004 * np.sin(a * 40 + b * 3)))
    v = np.stack([a * (1 + 0.03 * np.sin(b * 5)), y, z], 1)
    f = S.grid(12, 40)[:, ::-1]  # its light is worked out for the side that one sees
    return {"": S.piece(v, S.smooth(v, f), np.stack([a, b * 0.55], 1), f, "terry", c=CREAM, two=True, soft=1.0).moved(0, 0.52, -0.05)}


def towel_open():
    """the same towel over somebody's hair: between two palms, which are at (-0.12, 0, 0) and (0.12, 0, 0)"""
    n, k = 45, 17
    half = [(-0.128, -0.17), (-0.126, -0.08), (-0.120, 0.0), (-0.090, 0.045)]
    path = np.array(S.curve([(x, y, 0) for x, y in half] + [(0, 0.066, 0)] + [(-x, y, 0) for x, y in half[::-1]], 12))
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    s, z = np.meshgrid(np.linspace(0, far[-1], n), np.linspace(-0.13, 0.11, k))
    s, z = s.ravel(), z.ravel()
    x, y = (np.interp(s, far, path[:, i]) for i in (0, 1))
    top = np.clip(1 - np.abs(s / far[-1] - 0.5) * 3, 0, 1)  # it lies on the head there, and hangs in folds further down
    y = y - 3.6 * z**2 * top + 0.003 * np.sin(z * 70 + s * 9)
    x = x * (1 + (1 - top) * 0.05 * np.sin(z * 55 + s * 7))
    v, f = np.stack([x, y, z], 1), S.grid(n, k)[:, ::-1]
    return S.piece(v, S.smooth(v, f), np.stack([s, z], 1), f, "terry", c=CREAM, two=True, soft=1.0)


def washer(t):
    w, h, d = t["size"]
    z, white = d / 2, "#f4f4f1"
    s = rbox(w, h, d - 0.02, 0.008, "paint", (0, h / 2, -0.01), seg=2, only="+x-x+y-y", c=white)
    o = np.linspace(0, S.TAU, 48, endpoint=False)
    r, cy = 0.175, 0.42
    # the front with its round hole
    sq = lambda a: np.array(
        [
            np.clip(1.6 * np.sin(a), -1, 1) * (w / 2 - 0.004),
            np.where(np.cos(a) > 0, np.clip(1.6 * np.cos(a), -1, 1) * (h - cy - 0.004), np.clip(1.6 * np.cos(a), -1, 1) * (cy - 0.004)) + cy,
        ]
    )
    v = np.concatenate([np.stack([r * np.sin(o), cy + r * np.cos(o), np.full(48, z - 0.02)], 1), np.stack([*sq(o), np.full(48, z - 0.02)], 1)])
    f = np.array([q for k in range(48) for q in ([k, 48 + k, 48 + (k + 1) % 48], [k, 48 + (k + 1) % 48, (k + 1) % 48])])
    q = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
    s += S.piece(v, np.tile([0, 0, 1.0], (96, 1)), v[:, :2], f if q[2] > 0 else f[:, ::-1], "paint", c=white)
    drum = lathe([(0, -0.30), (r + 0.02, -0.30), (r + 0.03, -0.05), (r - 0.005, -0.02), (r, 0)], "steel", 40)
    drum = Shape([dict(p, n=-p["n"], f=p["f"][:, ::-1]) for p in drum.pieces]).turned("x", math.pi / 2).moved(0, cy, z - 0.02)
    s += paint(drum, "#c3c7ca").flag(inner=True)
    for k, c in enumerate((CLAY, SAGE, CREAM)):
        s += (
            soft_box(0.16, 0.07, 0.13, "terry", 0.03, 0.03, 0.02, 60 + k, wrinkle=0.012, seg=2)
            .moved((k - 1) * 0.075, cy - 0.125 + (k % 2) * 0.035, z - 0.17)
            .flag(c=c, inner=True)
        )
    s += rbox(w - 0.008, 0.11, 0.006, 0.002, "paint", (0, h - 0.065, z - 0.018), c="#e6e6e1") + paint(
        rod(0.026, 0.018, "steel", 28).turned("x", math.pi / 2).moved(0.10, h - 0.065, z - 0.016), "#d5d8da"
    )
    s += plate(0.10, 0.034, "black", (-0.05, h - 0.065, z - 0.0145), up=(0, 0, 1), c="#17181a") + rbox(
        0.12, 0.05, 0.005, 0.002, "paint", (-0.20, h - 0.065, z - 0.015), c=white
    )
    s += slab(w + 0.01, d + 0.01, 0.024, 0.008, OAK, (0, h, 0), 3, 0.003)  # a board on top, with a basket and towels
    s += towels(0.44, 0.30, (CREAM, "#ffffff")).moved(-0.05, h + 0.024, -0.02)
    ring = lathe([(r - 0.045, 0), (r + 0.028, 0), (r + 0.034, 0.010), (r + 0.028, 0.030), (r - 0.03, 0.034), (r - 0.045, 0.020)], "plastic", 48)
    door = paint(ring.turned("x", math.pi / 2).moved(0, cy, z - 0.018), "#e2e3e0") + lathe(
        [(r - 0.045, 0.018), (0.08, -0.035), (0, -0.045)], "glass", 32
    ).turned("x", math.pi / 2).moved(0, cy, z - 0.018)
    door += paint(rbox(0.022, 0.07, 0.012, 0.004, "plastic", (-r - 0.008, cy, z + 0.016), seg=2), "#b9bcbc")
    return {"": s, "door": door, "run": paint(rod(0.011, 0.008, "chrome", 20).turned("x", math.pi / 2).moved(0.20, h - 0.065, z - 0.016), "#ffffff")}


def basket(t):
    w, h, d = t["size"]
    s = lathe(
        [(0, 0.004), (0.10, 0.004), (0.125, 0.28), (0.131, 0.29), (0.131, 0.30), (0.119, 0.30), (0.115, 0.28), (0.092, 0.012), (0, 0.010)], "jute", 40
    )
    return {"": s + soft_box(0.18, 0.09, 0.18, "terry", 0.04, 0.03, 0.02, 71, wrinkle=0.014, seg=2).moved(0.0, 0.265, 0).flag(c="#ffffff")}


def duck(t):
    y = "#f0c23a"
    s = ball(0.036, y, "paint", 0.82, (0, 0, 0)).scaled(1, 1, 1.25) + ball(0.024, y, "paint", 1, (0, 0.040, 0.020))
    s += S.soft_box(0.020, 0.007, 0.018, "paint", 0.003, 0.01, 0.001, 1, seg=1).moved(0, 0.060, 0.046).flag(c="#dd7a2a")
    for x in (-1, 1):
        s += ball(0.0036, INK, "glossy", 1, (x * 0.012, 0.066, 0.039))
    return {"": s + ball(0.012, y, "paint", 1, (0, 0.036, -0.045)).scaled(1, 1, 1.2)}


# ---------------------------------------------------------------- hall: what was still missing
def armchair(t):
    """an oak frame with two loose cushions"""
    w, h, d = t["size"]
    s = Shape()
    for x in (-1, 1):
        q = x * (w / 2 - 0.025)
        s += tube([(q, 0, d / 2 - 0.06), (q, 0.30, d / 2 - 0.075), (q, 0.565, d / 2 - 0.10)], [0.013, 0.018, 0.016], OAK, 12)
        s += tube([(q, 0, -d / 2 + 0.03), (q, 0.30, -d / 2 + 0.10), (q, 0.60, -d / 2 + 0.13)], [0.013, 0.018, 0.015], OAK, 12)
        arm = S.slab(0.058, d - 0.12, 0.022, 0.026, OAK, (q, 0.565, 0.0), 6, 0.006)
        s += arm.bent(lambda v: v + np.stack([0 * v[:, 0], 0.02 * (v[:, 2] / 0.3) ** 2, 0 * v[:, 0]], 1))
        s += rbox(0.022, 0.05, d - 0.22, 0.004, OAK, (q, 0.27, 0.0), grain="z")
    for z in (d / 2 - 0.10, -d / 2 + 0.16):
        s += rbox(w - 0.08, 0.055, 0.022, 0.004, OAK, (0, 0.275, z), grain="x")
    s += paint(soft_box(w - 0.10, 0.135, 0.66, "velvet", 0.05, 0.045, 0.014, 81).turned("x", -0.05).moved(0, 0.355, 0.04), CLAY).flag(soft=0.5)
    s += paint(
        soft_box(w - 0.11, 0.54, 0.15, "velvet", 0.06, 0.045, 0.014, 82, wrinkle=0.004).turned("x", -0.24).moved(0, 0.68, -d / 2 + 0.17), CLAY
    ).flag(soft=0.5)
    for k in range(5):
        s += rbox(0.030, 0.50, 0.012, 0.004, OAK, ((k - 2) * 0.13, 0.62, -d / 2 + 0.05)).turned("x", -0.22, (0, 0.40, -d / 2 + 0.05))
    return {"": s}


def tv_board(t):
    w, h, d = t["size"]
    s = slab(w, d, 0.024, 0.012, OAK, (0, h - 0.024, 0), 4, 0.003, top_flat=0.012)
    s += rbox(w - 0.02, 0.020, d - 0.01, 0.002, OAK, (0, 0.15, 0), only="-y+z", grain="x")
    for x in (-1, 1):
        s += rbox(0.022, h - 0.16, d - 0.008, 0.002, OAK, (x * (w - 0.024) / 2, 0.14 + (h - 0.16) / 2, 0), only="+x-x+z", cell=0.1)
        for z in (-1, 1):
            s += leg(x * (w / 2 - 0.16), z * (d / 2 - 0.07), 0.145, r0=0.016, r1=0.010, lean=0.12)
    z, n = d / 2 - 0.012, 3
    wide = (w - 0.05) / n
    for k in range(n):
        x = (k - 1) * wide
        if k == 1:  # an open field with player and books
            s += rbox(wide, h - 0.19, 0.004, 0, OAK, (x, 0.16 + (h - 0.19) / 2, -d / 2 + 0.02), only="+z", grain="x")
            s += paint(rbox(0.36, 0.05, 0.24, 0.006, "black", (x - 0.06, 0.19, -0.02), seg=2), INK) + lying_books(4, 13).moved(x + 0.20, 0.161, -0.01)
            continue
        for j in range(26):
            s += rbox(
                0.014, h - 0.20, 0.012, 0.005, OAK, (x - wide / 2 + 0.02 + j * (wide - 0.04) / 25, 0.16 + (h - 0.20) / 2, z + 0.002), only="+z+x-x"
            )
        s += rbox(wide - 0.01, h - 0.19, 0.012, 0, OAK, (x, 0.16 + (h - 0.19) / 2, z - 0.008), only="+z")
        s += paint(rbox(0.012, 0.09, 0.010, 0.003, "brass", (x + (wide / 2 - 0.03) * (1 if k == 0 else -1), 0.33, z + 0.012)), BRASS)
    s += vase(2, "#2f4a4f", "matt").moved(0.70, h, -0.02) + dry_stems_low().moved(0.70, h + 0.02, -0.02)
    return {"": s}


def dry_stems_low():
    from furnish_hall import dry_stems

    return dry_stems(12, 0.42, 12)


# ---------------------------------------------------------------- what is held in a hand; the palm lies at the origin, fingers along -y
def props():
    """What somebody has in the hand and what lies nowhere, each in its own frame. "name.open": how a thing of the home looks while it is
    used, a book that is read"""
    from furnish_hall import BOUND, book, open_book

    p = {}
    v, f = np.meshgrid(np.linspace(-0.09, 0.09, 14), np.linspace(-0.09, 0.09, 14))
    a, b = v.ravel(), f.ravel()
    q = np.stack([a, b, 0.004 * np.sin(a * 60) * np.cos(b * 47) + 0.006], 1)
    g = S.grid(14, 14)
    p["cloth"] = S.piece(q, S.smooth(q, g), np.stack([a, b], 1), g, "waffle", c="#d9a441", two=True, soft=1.0)
    p["spoon"] = tube([(0, 0.10, 0.02), (0, -0.16, 0.03)], 0.006, OAK, 10) + soft_box(0.045, 0.065, 0.009, OAK, 0.004, 0.02, 0.001, 1, seg=1).moved(
        0, -0.185, 0.03
    )
    p["knife"] = paint(rbox(0.022, 0.11, 0.016, 0.006, "black", (0, 0.02, 0.02), seg=2), INK) + paint(
        rbox(0.034, 0.17, 0.0018, 0.0006, "steel", (0, -0.115, 0.02)), "#d0d3d6"
    )
    p["pen"] = paint(tube([(0, 0.09, 0.03), (0, -0.045, 0.02), (0, -0.055, 0.019)], [0.004, 0.004, 0.001], "plastic", 8), "#35506b")
    p["phone"] = rbox(0.072, 0.148, 0.008, 0.004, "black", (0, -0.03, 0.012), c=INK, seg=2) + plate(
        0.066, 0.142, "screen", (0, -0.03, 0.0165), up=(0, 0, 1)
    )
    p["remote"] = rbox(0.042, 0.15, 0.016, 0.005, "black", (0, -0.03, 0.014), c=INK, seg=2)
    p["plate"] = lathe([(0, 0.004), (0.08, 0.004), (0.125, 0.016), (0.125, 0.018), (0.08, 0.007), (0.07, 0), (0, 0)], "ceramic", 32, c=CREAM)
    p["toothbrush"] = paint(tube([(0, 0.08, 0.02), (0, -0.09, 0.02)], 0.0038, "plastic", 8), "#35506b") + paint(
        rbox(0.010, 0.026, 0.011, 0.002, "matt", (0, -0.088, 0.028)), "#ffffff"
    )
    p["brush"] = (
        tube([(0, 0.09, 0.02), (0, -0.02, 0.02)], [0.008, 0.010], "walnut", 12)
        + soft_box(0.055, 0.10, 0.018, "walnut", 0.008, 0.02, 0.002, 1, seg=2).moved(0, -0.07, 0.02)
        + paint(rbox(0.042, 0.085, 0.012, 0.002, "matt", (0, -0.07, 0.034)), INK)
    )
    p["apple"] = ball(0.036, "#c8452e", "paint", 0.94, (0, -0.036, 0.035)) + paint(
        tube([(0, 0.028, 0.035), (0.004, 0.042, 0.035)], 0.0014, "matt", 5), "#5a4030"
    )
    p["box"] = rbox(0.30, 0.24, 0.30, 0.004, "paper", (0, 0, 0.15), c="#c4a57c")
    p["shirt"] = soft_box(0.30, 0.05, 0.24, "linen", 0.015, 0.03, 0.006, 5).flag(c="#87977f", soft=1.0)
    p["towel.open"] = towel_open()
    for name in ("book_hall", "book_bed"):
        p[name + ".open"] = open_book(0.135, 0.20, BOUND[name])
    p["book"] = book(0.022, 0.21, 0.15, CLAY).moved(0, -0.10, 0.03)
    p["mop"] = tube([(0, 0.62, 0), (0, -0.80, 0)], 0.012, OAK, 12)
    return p


def lamp(t):
    if t["id"].startswith("lamp_bed_"):
        return bedside_lamp(t)
    if t["id"] == "lamp_desk":
        return lamp_desk(t)
    if t["id"] == "dining_lamp":
        return dining_lamp(t)
    return ceiling_lamp(t)
