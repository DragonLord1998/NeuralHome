"""Living hall, entrance and balcony: what stands there, modelled in the thing's own frame (x across, y up, z to its front).
Every function returns {part: Shape}; "" is what does not move."""

import math

import numpy as np

import shapes as S
from drape import drape
from shapes import Shape, rbox, rod, slab, tube, lathe, soft_box, cushion, plate, picture

OAK, INK, BRASS = "oak", "#22211f", "#c9a35c"
BOOKS = [
    "#8a3b2e",
    "#c46a45",
    "#d9a441",
    "#5f7a63",
    "#2f4a4f",
    "#35506b",
    "#e6dcc8",
    "#b9b2a4",
    "#6d5b4b",
    "#a9553f",
    "#87977f",
    "#1f2b33",
    "#d8c3a5",
    "#4b3b47",
    "#f1ebe0",
    "#7f8fa0",
]


def paint(shape, colour):
    return shape.flag(c=colour)


def leg(x, z, h, m=OAK, r0=0.016, r1=0.011, lean=0.0, at=None):
    """a turned leg that gets thinner downwards and leans outwards"""
    sx, sz = np.sign(x) * lean, np.sign(z) * lean
    return tube([(x + sx * h, 0, z + sz * h), (x + sx * h / 2, h / 2, z + sz * h / 2), (x, h, z)], [r1, (r0 + r1) / 2, r0], m, 12)


BOUND = {"book_hall": "#2f4a4f", "book_bed": "#a9553f", "notebook": "#3a3f45"}


def book(w, h, d, colour, cover="matt"):
    """a closed book standing with its back to +z"""
    s = paint(rbox(w, h, 0.0016, 0, cover, (0, h / 2, d / 2 - 0.0008)), colour)
    for x in (-1, 1):
        s += paint(rbox(0.0022, h, d, 0, cover, (x * (w / 2 - 0.0011), h / 2, 0)), colour)
    return s + paint(rbox(w - 0.004, h - 0.006, d - 0.005, 0, "paper", (0, h / 2, -0.0008)), "#efe7d6")


def open_book(w, h, colour, lean=0.44):
    """an open one: its spine runs up from zero, its pages look to +z, and each half leans by so many radians"""
    s = paint(rbox(0.012, h + 0.006, 0.002, 0, "matt", (0, h / 2, -0.001)), colour)
    for x in (-1, 1):
        half = paint(rbox(w + 0.004, h + 0.006, 0.002, 0, "matt", (x * (w / 2 + 0.004), h / 2, -0.001)), colour)
        half += paint(rbox(w, h, 0.009, 0.003, "paper", (x * (w / 2 + 0.002), h / 2, 0.0045), seg=1), "#efe7d6")
        for k in range(17):  # lines of print, the last one of a paragraph is shorter
            long = (w - 0.034) * (0.55 if k % 6 == 5 else 1)
            at = (x * (w / 2 + 0.004) - (w - 0.034 - long) / 2, h - 0.024 - k * 0.0095, 0.0093)
            half += plate(long, 0.0022, "paper", at, up=(0, 0, 1), c="#8d877c")
        s += half.turned("y", -x * lean)
    return s


def row_of_books(wide, high, seed, deep=0.17, fill=0.8):
    """books beside one another on a board, some leaning, some lying"""
    rng = np.random.default_rng(seed)
    out, x = Shape(), -wide / 2
    hue = rng.permutation(len(BOOKS))
    k = 0
    while x < -wide / 2 + wide * fill:
        t = rng.uniform(0.014, 0.040)
        h = min(high - 0.03, rng.uniform(0.17, 0.27))
        d = min(deep, rng.uniform(0.12, 0.19))
        if x + t > wide / 2:
            break
        out += book(t, h, d, BOOKS[hue[(k // 2) % len(BOOKS)]]).moved(x + t / 2, 0, 0.02 + rng.uniform(-0.006, 0.006))
        x += t + 0.0012
        k += 1
    if wide / 2 - x > 0.06:
        t, h = 0.024, min(high - 0.03, 0.225)
        lean = 0.22
        out += (
            book(t, h, 0.15, BOOKS[hue[k % len(BOOKS)]]).turned("z", lean, (t / 2, 0, 0)).moved(x + t / 2 + h * math.sin(lean) - 0.004, 0.003, 0.02)
        )
    return out


def lying_books(n, seed, w=0.16, d=0.22):
    rng = np.random.default_rng(seed)
    out, y = Shape(), 0.0
    for k in range(n):
        t = rng.uniform(0.018, 0.032)
        q = 1 - 0.07 * k
        b = book(t, w * q, d * q, BOOKS[rng.integers(len(BOOKS))]).turned("z", math.pi / 2)
        lo, hi = b.box()
        out += b.moved(-(lo[0] + hi[0]) / 2, y - lo[1], 0).turned("y", rng.uniform(-0.12, 0.12))
        y += t
    return out


def vase(kind, colour, m="ceramic"):
    forms = [
        [
            (0, 0),
            (0.045, 0),
            (0.062, 0.02),
            (0.070, 0.07),
            (0.055, 0.13),
            (0.026, 0.17),
            (0.022, 0.20),
            (0.030, 0.215),
            (0.026, 0.215),
            (0.018, 0.20),
            (0.018, 0.15),
        ],
        [
            (0, 0),
            (0.040, 0),
            (0.044, 0.01),
            (0.046, 0.11),
            (0.040, 0.15),
            (0.043, 0.16),
            (0.039, 0.16),
            (0.036, 0.15),
            (0.040, 0.11),
            (0.038, 0.02),
            (0, 0.02),
        ],
        [
            (0, 0),
            (0.030, 0),
            (0.075, 0.035),
            (0.085, 0.075),
            (0.070, 0.115),
            (0.040, 0.13),
            (0.040, 0.14),
            (0.034, 0.14),
            (0.034, 0.125),
            (0.06, 0.10),
        ],
    ]
    return paint(lathe(forms[kind], m, 28), colour)


def dry_stems(n, h, seed, colour="#b79d73", head="#cdb58c"):
    """grass stems for a vase"""
    rng = np.random.default_rng(seed)
    out = Shape()
    for _ in range(n):
        a, lean = rng.uniform(0, S.TAU), rng.uniform(0.05, 0.32)
        q = h * rng.uniform(0.75, 1)
        p = np.array([(math.sin(a) * lean * q * t**1.8, q * t, math.cos(a) * lean * q * t**1.8) for t in np.linspace(0, 1, 6)])
        out += paint(tube(p, 0.0013, "matt", 4, caps=False), colour)
        e = p[-1] - p[-2]
        e /= np.linalg.norm(e)
        out += paint(tube([p[-1] + e * t * 0.07 for t in np.linspace(0, 1, 5)], [0.002, 0.007, 0.008, 0.005, 0.001], "matt", 6, caps=False), head)
    return out


def shade(r0, r1, h, y, colour="#f4ead8"):
    """a lamp shade: cloth outside and inside, open above and below"""
    s = lathe([(r0, y), (r1, y + h)], "shade", 40) + lathe([(r1 - 0.002, y + h), (r0 - 0.002, y)], "shade", 40)
    rim = lambda r, q: tube(
        [(r * math.sin(a), q, r * math.cos(a)) for a in np.linspace(0, S.TAU, 40, endpoint=False)], 0.0022, "matt", 5, closed=True
    )
    return paint(s, colour) + paint(rim(r0, y) + rim(r1, y + h), colour)


def bulb(r, y):
    return lathe([(0, y - r)] + [(r * math.sin(a), y - r * math.cos(a)) for a in np.linspace(0.3, math.pi - 0.2, 7)] + [(0, y + r)], "bulb", 16)


# ---------------------------------------------------------------- living hall
def sofa(t):
    w, h, d = t["size"]
    arm, seat_w = 0.19, (2.30 - 0.38) / 2
    s = rbox(w - 0.02, 0.15, d - 0.06, 0.03, "boucle", (0, 0.195, 0), seg=2, cell=0.10)
    for x in (-1, 1):
        s += soft_box(arm, 0.47, d - 0.02, "boucle", 0.065, 0.055, 0.012, 3 + x, wrinkle=0.002).moved(x * (w - arm) / 2, 0.355, 0.01)
        for z in (-1, 1):
            s += rod(0.017, 0.125, "walnut", 14).moved(x * (w / 2 - 0.12), 0, z * (d / 2 - 0.11))
    s += soft_box(w - 0.03, 0.60, 0.20, "boucle", 0.075, 0.06, 0.01, 9, wrinkle=0.002).turned("x", -0.07).moved(0, 0.48, -d / 2 + 0.115)
    for x in (-1, 1):
        s += soft_box(seat_w - 0.008, 0.175, 0.70, "boucle", 0.06, 0.045, 0.020, 20 + x).moved(x * seat_w / 2, 0.335, 0.095).flag(soft=0.5)
        s += (
            soft_box(seat_w - 0.015, 0.40, 0.20, "boucle", 0.085, 0.045, 0.012, 30 + x, wrinkle=0.006)
            .turned("x", -0.20)
            .moved(x * seat_w / 2, 0.60, -0.225)
        )
    return {"": s}


def coffee_table(t):
    w, h, d = t["size"]
    s = slab(w, d, 0.026, 0.20, OAK, (0, h - 0.026, 0), 10, 0.005, top_flat=0.012)
    s += slab(w - 0.22, d - 0.16, 0.018, 0.12, OAK, (0, 0.13, 0), 8, 0.003, top_flat=0.02)
    for x in (-1, 1):
        for z in (-1, 1):
            s += leg(x * (w / 2 - 0.15), z * (d / 2 - 0.10), h - 0.025, r0=0.018, r1=0.012, lean=0.10)
    s += lying_books(3, 8).turned("y", math.pi / 2).moved(-0.22, 0.148, 0.02)
    tray = lathe([(0, 0), (0.13, 0), (0.135, 0.004), (0.135, 0.016), (0.131, 0.016), (0.129, 0.006), (0, 0.006)], "brass", 40)
    s += paint(tray, BRASS).moved(0.02, h, -0.10)
    s += vase(1, "#dcd2c0", "matt").scaled(0.8).moved(0.06, h + 0.006, -0.13)
    s += dry_stems(9, 0.26, 4).moved(0.06, h + 0.02, -0.13)
    return {"": s}


def rug(t, m="rug_hall"):
    w, h, d = t["size"]
    s = picture(w, d, m, flat=0.022).turned("x", -math.pi / 2).moved(0, h, 0)
    rim = S.outline(w, d, 0.006, 2)
    s += S.loft([np.stack([rim[:, 0], np.full(len(rim), y), rim[:, 1]], 1) for y in (0.0005, h)], "matt", cap=(False, False)).flag(c="#d9cfbd")
    if t["id"] == "rug":  # fringe on the two short sides
        for x in (-1, 1):
            z = np.linspace(-d / 2 + 0.01, d / 2 - 0.01, 150)
            v = np.concatenate(
                [
                    np.stack([np.full(150, x * w / 2), np.full(150, h * 0.8), z], 1),
                    np.stack([np.full(150, x * (w / 2 + 0.045)) + np.sin(z * 90) * 0.004, np.full(150, 0.002), z + np.sin(z * 61) * 0.004], 1),
                ]
            )
            f = np.array([[k, k + 1, 150 + k] for k in range(0, 149, 2)])
            s += S.piece(v, np.tile([0, 1.0, 0], (300, 1)), v[:, [0, 2]], f if x > 0 else f[:, ::-1], "matt", c="#e2d9c8", two=True)
    return {"": s}


def tv(t):
    w, h, d = t["size"]
    y = h / 2
    s = rbox(w, h, 0.012, 0.004, "black", (0, y, 0.010), c=INK)
    s += rbox(w * 0.62, h * 0.5, 0.030, 0.01, "black", (0, y - 0.02, -0.010), c=INK)
    s += picture(w - 0.012, h - 0.012, "screen", (0, y + 0.002, 0.0166))
    return {"": s}


def bookshelf(t):
    """oak, open, boards at .35 .75 1.15 1.55"""
    w, h, d = t["size"]
    side = 0.024
    s = Shape()
    for x in (-1, 1):
        s += rbox(side, h, d, 0.003, OAK, (x * (w - side) / 2, h / 2, 0), cell=0.10)
    s += rbox(w - 2 * side, h - 0.06, 0.008, 0, OAK, (0, h / 2 + 0.03, -d / 2 + 0.006), cell=0.08, only="+z")
    levels = [0.07, 0.35, 0.75, 1.15, 1.55, h - 0.001]
    for y in levels:
        s += rbox(w - 2 * side, 0.022, d - 0.012, 0.002, OAK, (0, y - 0.011, 0.004), cell=0.07, grain="x")
    s += rbox(w - 2 * side, 0.05, 0.015, 0.002, OAK, (0, 0.025, d / 2 - 0.03), grain="x")
    put = lambda shape, x, level, z=0.0: shape.moved(x, levels[level] + 0.0005, z)
    s += put(row_of_books(0.50, 0.36, 1), -0.31, 2) + put(vase(0, "#c98f6b"), 0.10, 2) + put(lying_books(4, 3).turned("y", 1.4), 0.38, 2)
    s += put(row_of_books(0.42, 0.36, 2, fill=1.0), 0.33, 3) + put(vase(2, "#e8e1d4", "matt"), -0.36, 3) + put(lying_books(3, 5), -0.10, 3)
    s += put(row_of_books(0.62, 0.33, 4), -0.22, 4) + put(vase(1, "#6f7f6c"), 0.30, 4) + put(dry_stems(7, 0.24, 6).moved(0, 0.02, 0), 0.30, 4)
    s += put(row_of_books(0.55, 0.36, 7), 0.26, 1) + put(lying_books(5, 11).turned("y", 1.5), -0.33, 1)
    for x in (-0.285, 0.285):  # two baskets of woven paper below
        s += rbox(0.50, 0.22, 0.25, 0.02, "jute", (x, 0.185, 0.02), seg=2, cell=0.07)
        s += rbox(0.10, 0.018, 0.006, 0.003, "leather", (x, 0.24, 0.147), c="#7a4b2e")
    s += put(picture_frame(0.17, 0.22, "art", (0.0, 0.0, 0.333, 1.0)).turned("x", -0.12).moved(0, 0.003, 0), 0.47, 5, 0.03)
    s += put(vase(0, "#efe9dc").scaled(1.15), -0.42, 5) + put(lying_books(2, 21).turned("y", 0.3), -0.10, 5)
    return {"": s}


def picture_frame(w, h, m, rect, frame="black", colour=INK, mount=0.10):
    """stands at the origin, looks to +z; mount: white border as a part of the width"""
    b, z = 0.012, 0.016
    s = Shape()
    for x in (-1, 1):
        s += rbox(b, h, z, 0.002, frame, (x * (w - b) / 2, h / 2, 0), c=colour)
    for y in (b / 2, h - b / 2):
        s += rbox(w - 2 * b, b, z, 0.002, frame, (0, y, 0), c=colour, grain="x")
    s += plate(w - 2 * b, h - 2 * b, "paper", (0, h / 2, 0.001), up=(0, 0, 1), c="#f6f2ea")
    e = mount * w
    s += picture(w - 2 * b - 2 * e, h - 2 * b - 2 * e * 1.1, m, (0, h / 2, 0.002), rect)
    return s + rbox(w - 0.004, h - 0.004, 0.004, 0, "matt", (0, h / 2, -0.006), c="#6b5a48", only="-z")


def floor_lamp(t):
    s = paint(
        lathe([(0, 0), (0.125, 0), (0.13, 0.004), (0.13, 0.014), (0.124, 0.02), (0.012, 0.022), (0.0085, 0.03), (0.0085, 0.10)], "black", 40), INK
    )
    s += paint(rod(0.0085, 1.30, "black", 12, (0, 0.03, 0)), INK) + shade(0.125, 0.095, 0.24, 1.32) + bulb(0.028, 1.42)
    return {"": s + paint(rod(0.006, 0.05, "brass", 10, (0, 1.32, 0)), BRASS)}


def curtain(t, folds=7, seed=0):
    """hangs in folds from rings; the page draws it wider to close it"""
    w, h, d = t["size"]
    nu, nv = folds * 12 + 1, 26
    a, b = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    a, b = a.ravel(), b.ravel()
    rng = np.random.default_rng(seed + len(t["id"]) + ord(t["id"][-1]))
    phase = np.interp(a, np.linspace(0, 1, folds + 1), np.arange(folds + 1) + np.concatenate([[0], rng.uniform(-0.13, 0.13, folds - 1), [0]]))
    wave = np.sin(phase * S.TAU)
    deep = d / 2 * (0.62 + 0.30 * b**0.6 + 0.10 * np.sin(phase * 2.1 + b * 2))
    z = wave * deep + 0.006 * np.sin(b * 9 + phase * 3)
    x = (a - 0.5) * w + np.cos(phase * S.TAU) * 0.012 * (b + 0.3) + 0.010 * np.sin(b * 3.1 + phase) * b
    y = h - 0.012 - b * (h - 0.030) + 0.004 * np.sin(phase * S.TAU) * (b > 0.98)
    v = np.stack([x, y, z], 1)
    f = S.grid(nu, nv)
    n = S.smooth(v, f)
    if n[:, 2].mean() < 0:
        f, n = f[:, ::-1], -n
    colour = "#efe6d6" if t["room"] == "hall" else "#d9d3c6" if t["room"] == "bedroom" else "#c5ced3"
    s = S.piece(v, n, np.stack([a * w * 2.6, b * h], 1), f, "curtain", c=colour, two=True)
    for k in range(folds):
        c = ((k + 0.25) / folds - 0.5) * w
        ring = [(c, h + 0.012 + 0.016 * math.sin(q), 0.016 * math.cos(q)) for q in np.linspace(0, S.TAU, 12, endpoint=False)]
        s += paint(tube(ring, 0.0018, "black", 5, closed=True), INK)
    turn = math.cos(t["turn"]) < 0 and abs(math.sin(t["turn"])) < 0.5
    return {"draw": s if not turn else s}


def dining_table(t):
    w, h, d = t["size"]
    s = slab(w, d, 0.030, 0.10, OAK, (0, h - 0.030, 0), 10, 0.006, top_flat=0.012)
    for z in (-1, 1):
        s += rbox(w - 0.36, 0.055, 0.018, 0.003, OAK, (0, h - 0.058, z * (d / 2 - 0.10)), grain="x", cell=0.2)
    for x in (-1, 1):
        s += rbox(0.018, 0.055, d - 0.22, 0.003, OAK, (x * (w / 2 - 0.17), h - 0.058, 0), grain="z", cell=0.2)
        for z in (-1, 1):
            s += leg(x * (w / 2 - 0.15), z * (d / 2 - 0.10), h - 0.03, r0=0.026, r1=0.015, lean=0.055)
    runner = plate(1.02, 0.30, "linen", (0, h + 0.0016, 0), c="#c9cbb9", flat=0.012)
    s += runner
    bowl = lathe(
        [(0, 0.004), (0.05, 0), (0.055, 0.006), (0.11, 0.03), (0.145, 0.072), (0.141, 0.073), (0.105, 0.036), (0.05, 0.014), (0, 0.012)],
        "ceramic",
        40,
    )
    s += paint(bowl, "#e9e2d3").moved(-0.26, h + 0.002, 0.01)
    s += vase(0, "#b86f4e", "matt").moved(0.12, h + 0.002, -0.02) + eucalyptus(6, 0.34, 3).moved(0.12, h + 0.12, -0.02)
    return {"": s}


def eucalyptus(n, h, seed):
    """twigs with round grey-green leaves"""
    rng = np.random.default_rng(seed)
    out = Shape()
    for k in range(n):
        a, lean = k / n * S.TAU + rng.uniform(-0.4, 0.4), rng.uniform(0.25, 0.75)
        q = h * rng.uniform(0.7, 1)
        at = lambda u: np.array([math.sin(a) * lean * q * u**1.5, q * u * (1 - 0.15 * lean * u), math.cos(a) * lean * q * u**1.5])
        p = np.array([at(u) for u in np.linspace(0, 1, 7)])
        out += paint(tube(p, [0.0022, 0.002, 0.0018, 0.0016, 0.0013, 0.001, 0.0008], "matt", 5, caps=False), "#7b6a55")
        for u in np.linspace(0.25, 1, 9):
            for side in (-1, 1):
                r = 0.021 * (1.15 - 0.5 * u) * rng.uniform(0.8, 1.1)
                c = at(u)
                go = np.array([math.cos(a) * side, rng.uniform(0.1, 0.6), -math.sin(a) * side]) + rng.normal(0, 0.2, 3)
                go /= np.linalg.norm(go)
                up = np.cross(go, [math.sin(a), 0.4, math.cos(a)])
                up /= np.linalg.norm(up) + 1e-9
                wide = np.cross(up, go)
                ring = [
                    c + go * r * (1 + math.cos(e)) + wide * r * 0.85 * math.sin(e) + up * r * 0.18 * math.cos(2 * e)
                    for e in np.linspace(0, S.TAU, 8, endpoint=False)
                ]
                v = np.array([c + go * r + up * r * 0.1] + ring)
                f = np.array([[0, i + 1, (i + 1) % 8 + 1] for i in range(8)])
                nn = S.smooth(v, f)
                colour = ["#8fa08c", "#7f9482", "#9fae98"][rng.integers(3)]
                out += S.piece(v, nn, v[:, :2], f, "matt", c=colour, two=True)
    return out


def dining_chair(t):
    """bent oak frame, padded seat, curved back; seat .46"""
    s = Shape()
    for x in (-1, 1):
        s += leg(x * 0.175, 0.165, 0.425, r0=0.017, r1=0.011, lean=0.05)
        back = S.curve(
            [(x * 0.205, 0, -0.235), (x * 0.185, 0.24, -0.185), (x * 0.180, 0.45, -0.185), (x * 0.190, 0.62, -0.212), (x * 0.197, 0.765, -0.245)], 5
        )
        s += tube(back, np.interp(np.linspace(0, 1, len(back)), [0, 0.45, 1], [0.011, 0.017, 0.011]), OAK, 10)
        s += rbox(0.018, 0.035, 0.32, 0.004, OAK, (x * 0.172, 0.408, -0.01), grain="z")
    s += rbox(0.33, 0.035, 0.018, 0.004, OAK, (0, 0.408, 0.160), grain="x") + rbox(0.33, 0.035, 0.018, 0.004, OAK, (0, 0.408, -0.178), grain="x")
    pad = slab(0.45, 0.43, 0.042, 0.09, "linen", (0, 0.424, 0.005), 7, 0.012)
    s += paint(dome(0.45, 0.43, 0.09, 0.424 + 0.030, 0.012, "linen", (0, 0, 0.005)), "#b7a58c") + paint(Shape(pad.pieces[:-1]), "#b7a58c")
    # the back rest: a bent board
    a = np.linspace(-1, 1, 15)
    rings = []
    for y, k in ((0.62, 0.0), (0.632, 0.008), (0.70, 0.011), (0.768, 0.008), (0.78, 0.0)):
        z = -0.262 - 0.035 * (y - 0.62) / 0.16 + 0.052 * a**2
        front = np.stack([a * 0.205, np.full(15, y) + 0.012 * (1 - a**2) * (1 if y > 0.7 else -0.3), z + k], 1)
        rear = np.stack([a[::-1] * 0.205, np.full(15, y) + 0.012 * (1 - a[::-1] ** 2) * (1 if y > 0.7 else -0.3), (z - k)[::-1] - 0.003], 1)
        rings.append(np.concatenate([front, rear]))
    s += S.loft(rings, OAK)
    return {"draw": s}


def dome(w, d, r, y, high, m, at=(0, 0, 0), n=9):
    """a slightly full top with round corners, for padded seats"""
    a, b = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    a, b = a.ravel(), b.ravel()
    # a square net pressed into the round outline
    x, z = a * w / 2, b * d / 2
    cx, cz = np.clip(x, -(w / 2 - r), w / 2 - r), np.clip(z, -(d / 2 - r), d / 2 - r)
    far = np.hypot(x - cx, z - cz)
    big = np.maximum(np.abs(x - cx), np.abs(z - cz))
    k = np.where(far > 1e-9, big / np.maximum(far, 1e-9), 1)
    x, z = cx + (x - cx) * k, cz + (z - cz) * k
    v = np.stack([x, y + high * ((1 - a**4) * (1 - b**4)) ** 0.6, z], 1) + np.array(at)
    f = S.grid(n, n)[:, ::-1]
    return S.piece(v, S.smooth(v, f), np.stack([x, z], 1), f, m)


def cup(t, colour=None):
    colour = colour or ("#c77b56" if t["id"] == "cup_hall" else "#e9e2d3")
    s = paint(
        lathe(
            [(0, 0.003), (0.026, 0), (0.029, 0.004), (0.036, 0.03), (0.0415, 0.084), (0.0385, 0.085), (0.033, 0.032), (0.026, 0.010), (0, 0.009)],
            "ceramic",
            32,
        ),
        colour,
    )
    s += paint(lathe([(0.0385, 0.070), (0, 0.0701)], "ceramic", 24), "#3b2316")
    path = S.curve([(0.036, 0.068, 0), (0.058, 0.066, 0), (0.062, 0.045, 0), (0.052, 0.026, 0), (0.034, 0.022, 0)], 5)
    return {"": s + paint(tube(path, 0.0045, "ceramic", 8), colour)}


def one_book(t):
    w, h, d = t["size"]
    b = book(h, w, d, BOUND[t["id"]]).turned("z", math.pi / 2)
    lo, hi = b.box()
    k = "book_hall book_bed notebook".split().index(t["id"])
    s = b.moved(-(lo[0] + hi[0]) / 2, -lo[1], -(lo[2] + hi[2]) / 2)
    return {"": s + picture(w - 0.002, d - 0.002, "books", rect=(k / 4, 0, (k + 1) / 4, 0.5)).turned("x", -math.pi / 2).moved(0, h + 0.0003, 0)}


def sofa_cushion(t):
    w, h, d = t["size"]
    first = t["id"] == "cushion_a"
    s = cushion(w, h, d * 1.05, "printed" if first else "velvet", 4 if first else 9, piping=None if first else "velvet")
    s = s.turned("x", -0.30).moved(0, h / 2 - 0.012, 0)
    return {"": paint(s, "#ffffff" if first else "#b4694a")}


def blanket(t):
    """thrown over the right arm of the sofa: it hangs down outside, and inside it just reaches the seat"""
    # the arm and the seat in the throw's own frame, from its foot at .20; +x is the way to the seat
    arm = [(-0.0515, 0.166, -0.11, 0.197, 0.472, 0.93, 0.055, 0), (0.497, 0.113, -0.03, 0.9, 0.226, 0.72, 0.04, 0)]
    at = lambda a, b: np.stack([a * 0.84 - 0.121 + 0.03 * b, 0 * a + 0.43, b * 0.50 + 0.04 * a], 1)
    s = drape(0.84, 0.50, "waffle", arm, at, nu=54, runs=700, seed=5, thick=0.012, fold=0.012)
    return {"ruffle": paint(s, "#c98a63").flag(soft=1.0)}


def ceiling_fan(t):
    """a light fan with three wooden blades and a lamp"""
    w, h, d = t["size"]
    hang = paint(lathe([(0, h), (0.065, h), (0.065, h - 0.02), (0.05, h - 0.045), (0.012, h - 0.05), (0.012, 0.16)], "paint", 32), "#f2eee6")
    turn = paint(lathe([(0.012, 0.165), (0.075, 0.16), (0.092, 0.14), (0.092, 0.085), (0.080, 0.07), (0, 0.07)], "paint", 36), "#f2eee6")
    for k in range(3):
        a = np.linspace(0, 1, 12)
        rings = []
        for u in a:
            x = 0.085 + u * (w / 2 - 0.085)
            half = 0.045 + 0.028 * math.sin(min(1, u * 1.25) * math.pi * 0.62)
            if u > 0.93:
                half *= 0.8
            tilt = 0.20 - 0.07 * u
            q = np.array([(1, -0.0), (0.9, 0.004), (0, 0.0055), (-0.9, 0.004), (-1, 0), (-0.9, -0.003), (0, -0.003), (0.9, -0.003)])
            c, e = q[:, 0] * half, q[:, 1]
            rings.append(np.stack([np.full(8, x), 0.115 + c * math.sin(tilt) + e, c * math.cos(tilt)], 1))
        blade = S.loft(rings, OAK, cap=(True, True))
        turn += blade.turned("y", k * S.TAU / 3)
    light = lathe([(0, 0.012), (0.05, 0.016), (0.078, 0.035), (0.084, 0.062), (0.08, 0.07)], "bulb", 32)
    return {"": hang + light, "spin": turn}


def watering_can(t):
    c = "#6f7f6c"
    s = lathe(
        [(0, 0.002), (0.066, 0), (0.070, 0.004), (0.066, 0.13), (0.050, 0.150), (0.046, 0.150), (0.060, 0.125), (0.062, 0.01), (0, 0.008)],
        "paint",
        32,
    ).moved(0, 0, -0.05)
    s += tube(S.curve([(0, 0.03, 0.012), (0, 0.07, 0.07), (0, 0.15, 0.12), (0, 0.19, 0.165)], 5), np.linspace(0.013, 0.007, 16), "paint", 10)
    s += lathe([(0.006, 0), (0.022, 0.02), (0.022, 0.024), (0, 0.026)], "paint", 20).turned("x", 0.9).moved(0, 0.186, 0.160)
    s += tube(S.curve([(0, 0.148, -0.02), (0, 0.20, -0.05), (0, 0.19, -0.11), (0, 0.11, -0.128), (0, 0.05, -0.115)], 6), 0.006, "paint", 8)
    return {"": paint(s, c)}


def switch(t):
    w, h, d = t["size"]
    s = rbox(w, h, 0.006, 0.002, "plastic", (0, h / 2, -0.003), c="#f4f1ea")
    return {"": s, "light": rbox(w * 0.72, h * 0.72, 0.008, 0.002, "plastic", (0, h / 2, 0.003), c="#fbf9f4").turned("x", 0.06, (0, h / 2, 0))}


# ---------------------------------------------------------------- entrance
def shoe(size, colour, sole="#f2eee4", high=0.0):
    """a plain sneaker, toe to +z"""
    n, k = 15, 20
    z = np.linspace(-0.5, 0.5, n)
    wide = np.interp(z, [-0.5, -0.42, -0.25, 0, 0.22, 0.38, 0.47, 0.5], [0.12, 0.26, 0.31, 0.29, 0.37, 0.34, 0.2, 0.06]) * 0.5
    top = np.interp(z, [-0.5, -0.4, -0.2, 0.0, 0.15, 0.3, 0.42, 0.5], [0.30 + high, 0.36 + high, 0.33 + high, 0.30, 0.235, 0.18, 0.15, 0.07]) * 0.95
    shift = np.interp(z, [-0.5, 0, 0.3, 0.5], [0, 0, 0.02, 0.0])
    a = np.linspace(0, S.TAU, k, endpoint=False)
    rings, soles = [], []
    for i in range(n):
        x = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.75 * wide[i]
        y = np.where(np.cos(a) > 0, np.abs(np.cos(a)) ** 0.8 * (top[i] - 0.09), 0) + 0.085
        rings.append(np.stack([x + shift[i], y, np.full(k, z[i])], 1) * size)
        soles.append(
            np.stack(
                [
                    np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.4 * (wide[i] + 0.012) + shift[i],
                    0.055 + np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.4 * 0.05,
                    np.full(k, z[i] * 1.03),
                ],
                1,
            )
            * size
        )
    s = paint(S.loft(rings, "leather"), colour) + paint(S.loft(soles, "rubber"), sole)
    # the opening, and laces
    hole = lathe([(0, 0), (1, 0)], "matt", 18).scaled(0.085 * size, 1, 0.15 * size).turned("x", 0.10).moved(0, (top[3] + 0.006) * size, -0.22 * size)
    s += paint(hole, "#2b2723").flag(two=True)
    for i, q in enumerate(np.linspace(0.02, 0.2, 4)):
        y = np.interp(q, z, top) + 0.002
        s += paint(
            tube(
                [(-0.07 * size, (y - 0.012) * size, q * size), (0, y * size + 0.003, (q + 0.01) * size), (0.07 * size, (y - 0.012) * size, q * size)],
                0.0028,
                "paper",
                5,
            ),
            sole,
        )
    return s


def shoe_bench(t):
    w, h, d = t["size"]
    s = Shape()
    for x in (-1, 1):
        s += rbox(0.022, h - 0.055, d, 0.003, OAK, (x * (w / 2 - 0.011), (h - 0.055) / 2, 0), cell=0.12)
    s += rbox(w, 0.022, d, 0.003, OAK, (0, h - 0.062, 0), grain="x", cell=0.1)
    for y in (0.09, 0.24):
        for z in (-0.10, 0, 0.10):
            s += rbox(w - 0.044, 0.012, 0.055, 0.002, OAK, (0, y, z), grain="x", cell=0.1)
    pad = soft_box(w - 0.01, 0.05, d - 0.01, "linen", 0.018, 0.06, 0.006, 2, seg=2)
    s += paint(pad.moved(0, h - 0.025, 0), "#8f9a86")
    pairs = [
        (-0.31, 0.246, "#e9e4d8", 0),
        (0, 0.246, "#33404a", 0),
        (0.31, 0.246, "#b7694a", 0.02),
        (-0.20, 0.096, "#8a8175", 0),
        (0.18, 0.096, "#d8c7a6", 0),
    ]
    for x, y, c, high in pairs:
        for q in (-1, 1):
            s += shoe(0.245, c, high=high).turned("y", q * 0.05).moved(x + q * 0.052, y, 0.01)
    return {"": s}


def coats(t):
    """a board with hooks, a coat and a bag; its foot is at .80. The coat on the middle hook is a thing of its own, with room
    for a hand on either side of it"""
    w, h, d = t["size"]
    s = rbox(w, 0.09, 0.018, 0.003, OAK, (0, 0.90, -d / 2 + 0.010), grain="x", cell=0.12)
    hooks = (-0.50, 0, 0.48)
    for x in hooks:
        p = S.curve([(x, 0.905, -d / 2 + 0.02), (x, 0.895, 0.0), (x, 0.905, 0.022), (x, 0.93, 0.026)], 4)
        s += paint(tube(p, 0.0055, "black", 8), INK) + paint(
            rod(0.011, 0.008, "black", 12).turned("x", math.pi / 2).moved(x, 0.905, -d / 2 + 0.018), INK
        )
    s += coat(0.40, 0.88, "#c3a27a", 1).moved(-0.50, 0.02, 0.012)
    bag = soft_box(0.27, 0.30, 0.06, "linen", 0.02, 0.05, 0.012, 5, seg=2, wrinkle=0.006).moved(0.30, 0.42, 0.0)
    strap = tube(S.curve([(0.20, 0.56, 0), (0.24, 0.75, 0.004), (0.355, 0.905, 0.012), (0.38, 0.75, 0.004), (0.40, 0.56, 0)], 6), 0.006, "leather", 6)
    s += (paint(bag, "#d9cdb6") + paint(strap, "#7a4b2e")).moved(0.12, 0, 0)
    return {"": s}


def dark_coat(t):
    return {"": coat(0.38, 0.68, "#39464e", 2).flag(soft=1.0)}


def coat(w, h, colour, seed):
    """a coat hanging from its loop: narrow above, folds below, two sleeves"""
    k, n = 44, 18
    a = np.linspace(0, S.TAU, k, endpoint=False)
    rings = []
    for u in np.linspace(0, 1, n):
        half = w / 2 * np.interp(u, [0, 0.05, 0.14, 0.3, 1], [0.12, 0.45, 0.80, 0.86, 1.0])
        deep = np.interp(u, [0, 0.05, 0.14, 0.4, 1], [0.020, 0.034, 0.046, 0.050, 0.060])
        fold = 1 + 0.20 * u * np.sin(a * 7 + seed) + 0.10 * u * np.sin(a * 11 + seed * 2)
        z = np.cos(a) * deep * fold
        rings.append(
            np.stack(
                [np.sin(a) * half * (1 + 0.03 * np.sin(a * 5) * u), np.full(k, h * (1 - u)) + 0.006 * np.sin(a * 3) * u, np.maximum(z, -0.058)], 1
            )
        )
    s = S.loft(rings[::-1], "wool", cap=(True, True))
    for x in (-1, 1):
        p = S.curve(
            [(x * w * 0.36, h * 0.86, 0.01), (x * w * 0.50, h * 0.66, 0.018), (x * w * 0.52, h * 0.40, 0.026), (x * w * 0.50, h * 0.22, 0.03)], 5
        )
        r = np.interp(np.linspace(0, 1, len(p)), [0, 0.3, 1], [0.045, 0.044, 0.036]) * (1 + 0.05 * np.sin(np.arange(len(p)) * 1.9))
        s += tube(p, r, "wool", 14)
    collar = tube(
        S.curve(
            [
                (-w * 0.13, h * 0.955, 0.02),
                (-w * 0.05, h * 0.99, 0.035),
                (0, h * 0.97, 0.045),
                (w * 0.05, h * 0.99, 0.035),
                (w * 0.13, h * 0.955, 0.02),
            ],
            4,
        ),
        0.014,
        "wool",
        8,
    )
    s += collar
    line = tube([(0.004, h * q, 0.062 + 0.004 * math.sin(q * 20)) for q in np.linspace(0.03, 0.90, 14)], 0.0022, "wool", 5)
    s += line
    for q in (0.78, 0.62, 0.46, 0.30):
        s += rod(0.0085, 0.004, "plastic", 12).turned("x", math.pi / 2).moved(0.022, h * q, 0.058).flag(c="#4a3a2c")
    return Shape([dict(p, c=p.get("c", colour)) for p in s.pieces])


def doormat(t):
    w, h, d = t["size"]
    return {"": slab(w, d, h, 0.02, "jute", seg=4, edge=0.004, top_flat=0.02)}


def vacuum(t):
    """a cordless one in its wall dock"""
    s = rbox(0.10, 0.26, 0.02, 0.006, "plastic", (0, 0.86, -0.088), c="#e9e6df")
    s += paint(rod(0.0155, 0.62, "plastic", 16, (0, 0.17, 0)), "#8c9096")
    body = lathe([(0, 0), (0.040, 0), (0.046, 0.01), (0.046, 0.15), (0.040, 0.165), (0, 0.17)], "plastic", 28).turned("x", 0.10).moved(0, 0.80, 0.012)
    s += paint(body, "#d9dbd8") + paint(lathe([(0.0465, 0.02), (0.0465, 0.10)], "glossy", 28).turned("x", 0.10).moved(0, 0.80, 0.012), "#4b5a63")
    s += paint(
        tube(S.curve([(0, 0.97, 0.0), (0, 1.07, -0.005), (0, 1.10, 0.045), (0, 1.03, 0.085), (0, 0.95, 0.062)], 6), 0.014, "plastic", 12), "#3a4046"
    )
    head = rbox(0.25, 0.055, 0.10, 0.02, "plastic", (0, 0.034, 0.03), seg=2, c="#d9dbd8") + rbox(
        0.235, 0.03, 0.012, 0.005, "rubber", (0, 0.024, 0.083), c="#b4694a"
    )
    return {"": s + head + paint(rod(0.02, 0.09, "plastic", 14, (0, 0.085, 0.005)), "#3a4046")}


def picture_entrance(t):
    w, h, d = t["size"]
    return {"": picture_frame(w, h, "art", (0.667, 0, 1.0, 1.0), "oak", None, 0.09).moved(0, 0, -0.001)}


# ---------------------------------------------------------------- balcony
def railing(t):
    w, h, d = t["size"]
    s = rbox(w, 0.035, 0.055, 0.006, OAK, (0, h - 0.0175, 0), seg=2, grain="x", cell=0.3)
    s += rbox(w, 0.012, 0.03, 0.002, "black", (0, h - 0.045, 0), c=INK, cell=0.3) + rbox(
        w, 0.012, 0.03, 0.002, "black", (0, 0.09, 0), c=INK, cell=0.3
    )
    for x in np.arange(-w / 2 + 0.06, w / 2, 0.115):
        s += rbox(0.010, h - 0.14, 0.010, 0, "black", (x, 0.09 + (h - 0.14) / 2, 0), c=INK)
    for x in (-w / 2 + 0.02, 0, w / 2 - 0.02):
        s += rbox(0.03, h - 0.04, 0.03, 0.002, "black", (x, (h - 0.04) / 2, 0), c=INK)
    for x in (-1, 1):  # the short sides back to the wall
        s += rbox(0.055, 0.035, 1.13, 0.006, OAK, (x * (w / 2 - 0.028), h - 0.0175, 0.59), seg=2, grain="z", cell=0.3)
        s += rbox(0.03, 0.012, 1.13, 0.002, "black", (x * (w / 2 - 0.028), 0.09, 0.59), c=INK) + rbox(
            0.03, 0.012, 1.13, 0.002, "black", (x * (w / 2 - 0.028), h - 0.045, 0.59), c=INK
        )
        for z in np.arange(0.08, 1.15, 0.115):
            s += rbox(0.010, h - 0.14, 0.010, 0, "black", (x * (w / 2 - 0.028), 0.09 + (h - 0.14) / 2, z), c=INK)
    return {"": s}


def stool(t):
    w, h, d = t["size"]
    s = Shape()
    for z in np.linspace(-d / 2 + 0.035, d / 2 - 0.035, 6):
        s += rbox(w, 0.018, 0.058, 0.003, OAK, (0, h - 0.009, z), grain="x", cell=0.1)
    for x in (-1, 1):
        s += rbox(0.022, 0.03, d - 0.04, 0.003, OAK, (x * (w / 2 - 0.05), h - 0.033, 0), grain="z")
        for z in (-1, 1):
            s += leg(x * (w / 2 - 0.055), z * (d / 2 - 0.06), h - 0.02, r0=0.016, r1=0.012, lean=0.05)
    return {"": s}
