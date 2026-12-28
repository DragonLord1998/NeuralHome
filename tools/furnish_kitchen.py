"""Kitchen: every function returns {part: Shape} in the thing's own frame, "" is what does not move. What is only seen when a door is open is `inner`."""

import math

import numpy as np

import shapes as S
from furnish_hall import BOOKS, BRASS, INK, OAK, paint
from shapes import Shape, lathe, plate, rbox, rod, slab, tube

GREEN, CREAM = "#7f8d78", "#efe9dc"
SEAM = 0.004  # gap between two doors


def front(w, h, colour=GREEN, handle="top", at=(0, 0, 0), knob=0.0):
    """a painted door or drawer front with a frame, its back at z = 0; at: middle of the foot"""
    s = rbox(w - SEAM, h - SEAM, 0.012, 0.002, "paint", (0, h / 2, 0.006), c=colour)
    rim = 0.055 if h > 0.25 else 0.030
    for x in (-1, 1):
        s += rbox(rim, h - SEAM, 0.009, 0.002, "paint", (x * (w - SEAM - rim) / 2, h / 2, 0.0155), c=colour)
    for y in (rim / 2 + SEAM / 2, h - rim / 2 - SEAM / 2):
        s += rbox(w - SEAM - 2 * rim, rim, 0.009, 0.002, "paint", (0, y, 0.0155), c=colour, grain="x")
    if handle == "top":
        s += bar(min(0.18, w * 0.5)).moved(0, h - rim / 2 - SEAM / 2, 0.020)
    elif handle == "side":
        s += knobs().moved(knob, h * 0.82 if h < 0.8 else h * 0.55, 0.020)
    return s.moved(*at)


def bar(w):
    s = tube(
        [(-w / 2, 0, 0), (-w / 2, 0, 0.022), (-w / 2 + 0.008, 0, 0.028), (w / 2 - 0.008, 0, 0.028), (w / 2, 0, 0.022), (w / 2, 0, 0)],
        0.0045,
        "brass",
        8,
    )
    return paint(s, BRASS)


def knobs():
    return paint(
        lathe([(0, 0), (0.006, 0), (0.005, 0.012), (0.012, 0.018), (0.013, 0.024), (0.009, 0.029), (0, 0.030)], "brass", 16).turned("x", math.pi / 2),
        BRASS,
    )


def carcass(w, h, d, colour=CREAM, shelves=(), t=0.018, panel=0):
    """an open box, seen through its door; its front edge at z = 0, its foot at y = 0. panel: on this side, 1 or -1, a board covers it"""
    s = rbox(w - 0.002, h, 0.006, 0, "paint", (0, h / 2, -d + 0.003), only="+z", c=colour)
    for x in (-1, 1):
        seen = "+x-x+z" if x != panel else "-x+z" if x > 0 else "+x+z"
        s += rbox(t, h, d, 0, "paint", (x * (w - t) / 2, h / 2, -d / 2), only=seen, c=colour)
    for y in (t / 2, h - t / 2, *shelves):
        s += rbox(
            w - 2 * t,
            t,
            d - (0.0 if y in (t / 2, h - t / 2) else 0.03),
            0,
            "paint",
            (0, y, -d / 2 - (0.0 if y in (t / 2, h - t / 2) else 0.015)),
            only="+y-y+z",
            c=colour,
        )
    return s.flag(inner=True)


def drawer(w, h, d, colour=GREEN, fill=None, box=OAK):
    """a drawer with its front; the front's back lies at z = 0"""
    s = front(w, h, colour)
    high, inner = h * 0.62, w - 0.05
    s += rbox(inner, 0.010, d, 0, box, (0, 0.030, -d / 2), only="+y-y").flag(inner=True)
    for x in (-1, 1):
        s += rbox(0.012, high, d, 0.001, box, (x * (inner - 0.012) / 2, 0.025 + high / 2, -d / 2), grain="z").flag(inner=True)
    s += rbox(inner, high, 0.012, 0.001, box, (0, 0.025 + high / 2, -d + 0.006), grain="x").flag(inner=True)
    if fill:
        s += fill(inner - 0.03, d - 0.04).moved(0, 0.0355, -d / 2).flag(inner=True)
    return s


# ---- what lies in cupboards and drawers ----
def cutlery(w, d):
    s = Shape()
    rows = 4
    for k in range(rows + 1):
        s += rbox(0.006, 0.035, d * 0.92, 0.001, OAK, (-w / 2 + k * w / rows, 0.0175, 0))
    for k in range(rows):
        x = -w / 2 + (k + 0.5) * w / rows
        for j in range(5):
            q = x + (j - 2) * 0.014
            path = [(q, 0.006 + j % 2 * 0.004, d * 0.30), (q, 0.008 + j % 2 * 0.004, 0), (q, 0.010, -d * 0.18)]
            s += tube(path, [0.0035, 0.0022, 0.0028], "steel", 6)
            if k == 0:
                s += lathe([(0, 0), (0.010, 0.001), (0.012, 0.004), (0, 0.0045)], "steel", 12, (q, 0.008, -d * 0.24)).scaled(1, 1, 1)
            elif k == 1:
                s += rbox(0.012, 0.0015, 0.05, 0.0005, "steel", (q, 0.010, -d * 0.23))
            else:
                s += rbox(0.010, 0.0012, 0.09, 0.0004, "steel", (q, 0.010, -d * 0.27))
    return paint(s, "#c9ccd0")


def towels(w, d, colours=("#e6dcc8", "#b4694a", "#87977f")):
    s = Shape()
    for k, c in enumerate(colours):
        x = -w / 2 + (k + 0.5) * w / len(colours)
        for j in range(3):
            s += (
                S.soft_box(w / len(colours) - 0.02, 0.028, d * 0.75, "waffle", 0.012, 0.04, 0.004, 3 * k + j, seg=2)
                .moved(x, 0.016 + j * 0.027, 0)
                .flag(c=c)
            )
    return s


def pans(w, d):
    s = Shape()
    for k, (r, h, x) in enumerate(((0.12, 0.09, -0.13), (0.10, 0.07, 0.13))):
        s += paint(lathe([(0, 0.003), (r - 0.004, 0.003), (r - 0.003, h), (r, h), (r, 0.004), (r - 0.01, 0), (0, 0)], "steel", 28), "#b9bdc1").moved(
            x, 0, 0
        )
        s += paint(tube([(x, h - 0.015, r), (x, h, r + 0.05), (x, h + 0.004, r + 0.14)], 0.007, "black", 8), INK).turned(
            "y", 0.7 if k else -0.6, (x, 0, 0)
        )
    return s


def plates(n, r, colour=CREAM):
    s = Shape()
    for k in range(n):
        s += lathe([(0, 0.004), (r * 0.6, 0.004), (r, 0.016), (r, 0.018), (r * 0.6, 0.007), (r * 0.55, 0), (0, 0)], "ceramic", 32, (0, k * 0.009, 0))
    return paint(s, colour)


def bowls(n, r, colour):
    s = Shape()
    for k in range(n):
        s += lathe(
            [(0, 0.004), (r * 0.4, 0.005), (r * 0.9, 0.045), (r, 0.06), (r * 0.96, 0.06), (r * 0.5, 0.012), (0, 0.009)][::1],
            "ceramic",
            28,
            (0, k * 0.017, 0),
        )
    return paint(s, colour)


def glass(r, h):
    return lathe([(0, 0), (r * 0.8, 0), (r, h), (r - 0.002, h), (r * 0.8 - 0.002, 0.006), (0, 0.006)], "glass", 20)


def bottle(h, r, colour, m="glossy", cap="#d8d2c6"):
    neck = r * 0.38
    s = lathe([(0, 0), (r, 0), (r, h * 0.58), (r * 0.8, h * 0.68), (neck, h * 0.80), (neck, h * 0.96), (0, h * 0.96)], m, 20, sharp=[1])
    return paint(s, colour) + paint(rod(neck * 1.15, h * 0.06, "matt", 14, (0, h * 0.94, 0)), cap)


def jar(r, h, colour):
    return (
        glass(r, h) + paint(rod(r - 0.004, h * 0.7, "matt", 18, (0, 0.006, 0)), colour) + paint(rod(r * 1.02, 0.015, OAK, 20, (0, h, 0)), "#ffffff")
    )


def cups(n, colour):
    from furnish_hall import cup

    s = Shape()
    for k in range(n):
        s += cup(dict(id="cup", size=(0.11, 0.085, 0.085)), colour)[""].moved(k * 0.115 - (n - 1) * 0.0575, 0, 0)
    return s


# ---- the furniture ----
def plinth(w, d, x=0.0):
    return paint(rbox(w, 0.10, 0.015, 0, "paint", (x, 0.05, d / 2 - 0.06), only="+z"), "#5d6858")


def side(x, h, d, out):
    """the board at the end of a worktop, a millimetre behind the front edge of the cupboard it stands at"""
    return rbox(0.02, h - 0.13, d - 0.03, 0, "paint", (x, 0.10 + (h - 0.13) / 2, -0.011), only=out + "+z", c=GREEN)


def tap(high=0.24, reach=0.19):
    """a brass swan neck with a lever on its right side: (what stands, the lever)"""
    path = S.curve(
        [
            (0, 0, 0),
            (0, high * 0.75, 0),
            (0, high, reach * 0.25),
            (0, high * 1.03, reach * 0.55),
            (0, high * 0.9, reach * 0.95),
            (0, high * 0.74, reach),
        ],
        7,
    )
    s = rod(0.022, 0.012, "brass", 24) + tube(path, 0.010, "brass", 12) + rod(0.016, 0.06, "brass", 18)
    lever = tube([(0.014, 0.045, 0), (0.030, 0.047, 0), (0.036, 0.055, 0.0), (0.040, 0.105, 0.0)], [0.007, 0.007, 0.005, 0.0045], "brass", 8)
    return paint(s, BRASS), paint(lever, BRASS)


def worktop_n(t):
    w, h, d = t["size"]
    z = d / 2 - 0.025
    s = plinth(w, d) + side(-w / 2 + 0.01, h, d, "-x")
    # the top has a hole for the basin: four plates of stone round it
    x0, x1, z0, z1, top = -0.275 - 0.25, -0.275 + 0.25, -0.02 - 0.17, -0.02 + 0.19, 0.030
    for a, b, c, e in ((-w / 2, x0, -d / 2, d / 2), (x1, w / 2, -d / 2, d / 2), (x0, x1, -d / 2, z0), (x0, x1, z1, d / 2)):
        s += rbox(b - a, top, e - c, 0.0, "stone", ((a + b) / 2, h - top / 2, (c + e) / 2), only="+y", top=True)
    s += rbox(w, top, 0.003, 0.001, "stone", (0, h - top / 2, d / 2 - 0.001), only="+z-y+y", grain="x")
    s += rbox(w, 0.06, 0.015, 0.002, "stone", (0, h + 0.03, -d / 2 + 0.008), grain="x")
    depth = 0.17
    long, deep, mid = x1 - x0, z1 - z0, (z0 + z1) / 2
    sink = rbox(long + 0.02, depth, deep + 0.02, 0, "matt", (-0.275, h - depth / 2 - 0.004, mid), only="+x-x+z-z-y").flag(inner=True)  # from below
    for wide, x, z_, up in ((long, -0.275, z0, (0, 0, 1)), (long, -0.275, z1, (0, 0, -1)), (deep, x0, mid, (1, 0, 0)), (deep, x1, mid, (-1, 0, 0))):
        sink += plate(wide, depth, "ceramic", (x, h - depth / 2, z_), up=up, flat=0.02)
    sink += plate(long, deep, "ceramic", (-0.275, h - depth + 0.001, mid), flat=0.02)
    s += paint(sink, "#f7f5f0") + paint(rod(0.026, 0.004, "chrome", 20, ((x0 + x1) / 2, h - depth + 0.001, 0.0)), "#cfd3d6")
    body, lever = tap()
    s += body.moved(-0.275, h, -0.225)
    inside = 0.42
    s += carcass(0.54, h - 0.13, inside, shelves=(0.40,)).moved(-0.845, 0.10, z) + carcass(0.60, h - 0.13, inside).moved(-0.275, 0.10, z)
    s += plates(6, 0.125).moved(-0.95, 0.52, z - 0.20).flag(inner=True) + bowls(4, 0.07, "#b4694a").moved(-0.74, 0.52, z - 0.16).flag(inner=True)
    s += pans(0.4, 0.4).moved(-0.845, 0.12, z - 0.20).flag(inner=True)
    s += (
        (bottle(0.24, 0.035, "#6f8f86") + bottle(0.21, 0.04, "#e3ddcf").moved(0.10, 0, 0.03) + bottle(0.18, 0.03, "#c9a35c").moved(-0.10, 0, 0.04))
        .moved(-0.36, 0.12, z - 0.24)
        .flag(inner=True)
    )
    s += paint(
        tube([(-0.275, h - depth, -0.02), (-0.275, 0.50, -0.02), (-0.275, 0.44, -0.05), (-0.275, 0.44, -0.20)], 0.02, "plastic", 10), "#dedbd4"
    ).flag(inner=True)
    low, high = 0.49, h - 0.13 - 0.49
    s += carcass(0.58, h - 0.13, inside).moved(0.325, 0.10, z)
    s += front(w / 2 - 0.62, h - 0.13, handle=None, at=((0.62 + w / 2) / 2, 0.10, z))
    parts = {
        "": s,
        "tap": lever.moved(-0.275, h, -0.225),
        "cupboard_a": front(0.54, h - 0.13, handle="side", at=(-0.845, 0.10, z), knob=0.21),
        "under_sink": front(0.60, h - 0.13, handle="side", at=(-0.275, 0.10, z), knob=0.24),
        "drawer_a": drawer(0.58, high, 0.40, fill=cutlery).moved(0.325, 0.10 + low, z),
        "drawer_b": drawer(0.58, low, 0.40, fill=towels).moved(0.325, 0.10, z),
    }
    # beside the basin
    s += (
        paint(rod(0.030, 0.13, "ceramic", 24), "#b4694a") + paint(tube([(0, 0.13, 0), (0, 0.16, 0), (0, 0.165, 0.03)], 0.004, "brass", 8), BRASS)
    ).moved(0.06, h, -0.21)
    s += herbs(3).moved(0.42, h, -0.16)
    parts[""] = s
    return parts


def herbs(seed):
    """basil in a clay pot"""
    rng = np.random.default_rng(seed)
    s = paint(
        lathe([(0, 0), (0.042, 0), (0.055, 0.085), (0.060, 0.085), (0.060, 0.10), (0.052, 0.10), (0.050, 0.09), (0, 0.088)], "matt", 28), "#b9704f"
    )
    v, n, uv, f = [], [], [], []
    for _ in range(90):
        a, r, y = rng.uniform(0, S.TAU), rng.uniform(0, 0.06) ** 0.8 * 0.9, 0.11 + rng.uniform(0, 0.10)
        p, q, size = np.array([math.sin(a) * r, y, math.cos(a) * r]), rng.uniform(0, S.TAU), rng.uniform(0.012, 0.022)
        u = np.array([math.sin(q), rng.uniform(-0.1, 0.5), math.cos(q)]) * size
        side = np.array([math.cos(q), 0, -math.sin(q)]) * size * 0.55
        k = len(v)
        up = np.cross(side, u)
        up *= np.sign(up[1]) / np.linalg.norm(up)
        v += [p, p + u + side, p + 2 * u, p + u - side]
        n += [up] * 4
        uv += [[0, 0]] * 4
        f += [[k, k + 1, k + 2], [k, k + 2, k + 3]]
    return s + S.piece(v, n, uv, f, "matt", c="#5f8049", two=True)


def worktop_e(t):
    w, h, d = t["size"]
    z, top = d / 2 - 0.025, 0.030
    s = plinth(w, d) + side(w / 2 - 0.01, h, d, "+x")
    s += rbox(w, top, d, 0.002, "stone", (0, h - top / 2, 0), only="+y+z+x-y", grain="x", top=True)
    s += rbox(w, 0.06, 0.015, 0.002, "stone", (0, h + 0.03, -d / 2 + 0.008), grain="x")
    s += front(0.48, h - 0.13, handle=None, at=(-0.60, 0.10, z))
    s += carcass(0.60, h - 0.13, 0.42, panel=1).moved(0.54, 0.10, z)
    # oven
    s += rbox(0.60, h - 0.13 - 0.60, 0.018, 0.002, "black", (-0.06, 0.10 + 0.60 + (h - 0.73) / 2, z + 0.009), c=INK)
    for k in range(4):
        s += paint(rod(0.017, 0.020, "brass", 24).turned("x", math.pi / 2).moved(-0.06 + (k - 1.5) * 0.11, h - 0.085, z + 0.018), BRASS)
    oven = carcass(0.56, 0.50, 0.44, "#2c2d2f")
    for y in (0.16, 0.30):
        oven += tube([(-0.26, y, -0.02), (0.26, y, -0.02)], 0.003, "steel", 6) + tube([(-0.26, y, -0.40), (0.26, y, -0.40)], 0.003, "steel", 6)
        for k in range(13):
            oven += tube([(-0.24 + k * 0.04, y, -0.02), (-0.24 + k * 0.04, y, -0.40)], 0.0016, "steel", 4, caps=False)
    s += oven.moved(-0.06, 0.15, z - 0.002).flag(inner=True)
    s += loaf().moved(-0.06, 0.315, z - 0.20).flag(inner=True)
    hob = slab(0.56, 0.50, 0.006, 0.012, "glossy", (-0.06, h, -0.01), 6, 0.002, c="#17181a")
    rings = Shape()
    for x, y, r in ((-0.14, -0.12, 0.075), (0.13, -0.12, 0.095), (-0.14, 0.12, 0.095), (0.13, 0.12, 0.075)):
        a = np.linspace(0, S.TAU, 40, endpoint=False)
        rings += tube(np.stack([-0.06 + x + r * np.sin(a), 0 * a + h + 0.0062, -0.01 + y + r * np.cos(a)], 1), 0.0011, "hot", 4, closed=True)
    door = rbox(0.596, 0.59, 0.022, 0.004, "black", (-0.06, 0.405, z + 0.011), c="#232426")
    door += plate(0.44, 0.30, "glass", (-0.06, 0.40, z + 0.0226), up=(0, 0, 1)) + bar(0.44).scaled(1, 1.4, 1.4).moved(-0.06, 0.655, z + 0.022)
    low, high = 0.49, h - 0.13 - 0.49
    things, spoon = board_things(h)
    s += things
    return {
        "": s,
        "hob": rings,
        "oven": door,
        "drawer_c": drawer(0.60, high, 0.40, fill=spoons).moved(0.54, 0.10 + low, z),
        "drawer_d": drawer(0.60, low, 0.40, fill=pans).moved(0.54, 0.10, z),
        "_hob": hob,
        "spoon": spoon,
    }


def loaf():
    """bread on a tray"""
    s = paint(rbox(0.36, 0.012, 0.28, 0.005, "black", (0, 0.0, 0)), "#4a4a4c")
    return s + S.soft_box(0.26, 0.09, 0.13, "matt", 0.045, 0.02, 0.02, 4, wrinkle=0.006).moved(0, 0.055, 0).flag(c="#b9793f")


def spoons(w, d):
    s = Shape()
    rng = np.random.default_rng(5)
    for k in range(7):
        x = -w / 2 + 0.05 + k * (w - 0.10) / 6
        s += tube([(x, 0.010, d * 0.35), (x + rng.uniform(-0.02, 0.02), 0.012, -d * 0.15)], 0.0055, OAK, 8)
        s += S.soft_box(0.045, 0.008, 0.07, OAK, 0.004, 0.02, 0.001, k, seg=1).moved(x + 0.0, 0.012, -d * 0.22)
    return s


def board_things(h):
    """spoons in a jar and oil beside the hob, and one spoon that can be taken"""
    one = None
    s = paint(rod(0.055, 0.14, "ceramic", 28, (-0.52, h, -0.20)), CREAM)
    for k in range(5):
        a = k * 1.3
        spoon = tube(
            [
                (-0.52 + math.sin(a) * 0.015, h + 0.10, -0.20 + math.cos(a) * 0.015),
                (-0.52 + math.sin(a) * 0.05, h + 0.27, -0.20 + math.cos(a) * 0.04),
            ],
            0.005,
            OAK,
            8,
        ) + S.soft_box(0.040, 0.055, 0.010, OAK, 0.005, 0.02, 0.002, k, seg=1).moved(
            -0.52 + math.sin(a) * 0.054, h + 0.285, -0.20 + math.cos(a) * 0.043
        )
        if k:
            s += spoon
        else:
            one = spoon
    s += bottle(0.27, 0.032, "#5f6b2f", cap=INK).moved(-0.68, h, -0.21) + bottle(0.20, 0.028, "#8a3b2e", cap=INK).moved(-0.74, h, -0.15)
    return s, one


def cupboards(t):
    w, h, d = t["size"]
    z = d / 2 - 0.022
    s = rbox(w, h, d - 0.024, 0.002, "paint", (0, h / 2, -0.012), c=GREEN, only="+x-x-y+y")
    s += carcass(w - 0.004, h - 0.01, d - 0.04, shelves=(0.24, 0.47)).moved(0, 0.005, z)
    put = lambda q, x, y: q.moved(x, y + 0.012, z - 0.15).flag(inner=True)
    s += (
        put(cups(4, "#b4694a"), -0.55, 0.24)
        + put(cups(3, CREAM), 0.56, 0.02 - 0.009)
        + put(plates(8, 0.12), 0.30, 0.24)
        + put(plates(5, 0.09, "#87977f"), 0.05, 0.24)
    )
    s += put(bowls(5, 0.075, CREAM), -0.12, 0.24) + put(cups(3, "#87977f"), 0.58, 0.24)
    for k, c in enumerate(("#d8b56d", "#8a5a3a", "#e6dcc8", "#a34a2c", "#6b7a4a")):
        s += put(jar(0.045, 0.15, c), -0.68 + k * 0.115, 0.0 - 0.009)
    for k in range(6):
        s += put(glass(0.034, 0.12), -0.66 + k * 0.08, 0.47)
    for k in range(3):
        s += put(bottle(0.19, 0.035, BOOKS[k + 3]), 0.20 + k * 0.12, 0.47)
    half = w / 2
    return {
        "": s,
        "a": front(half, h, handle="side", at=(-half / 2, 0, z), knob=half / 2 - 0.03).bent(low_knob(h)),
        "b": front(half, h, handle="side", at=(half / 2, 0, z), knob=-half / 2 + 0.03).bent(low_knob(h)),
    }


def low_knob(h):
    """wall cupboards have their knob at the lower edge"""

    def f(v):
        on = (v[:, 2] > 0.180) & (abs(v[:, 1] - h * 0.82) < 0.02)
        v[on, 1] -= h * 0.82 - 0.05
        return v

    return f


def fridge(t):
    w, h, d = t["size"]
    z, split = d / 2 - 0.06, 0.70
    shell = "#e9e4d8"
    s = rbox(w, h - 0.03, d - 0.062, 0.012, "paint", (0, h / 2 + 0.015, -0.031), c=shell, only="+x-x+y-y", seg=2)
    white = "#f6f6f3"
    for y0, y1, boards in ((0.05, split, (0.22, 0.42)), (split, h - 0.01, (0.30, 0.56, 0.82))):
        s += carcass(w - 0.02, y1 - y0, d - 0.12, white, t=0.03).moved(0, y0, z)
        for y in boards:
            s += rbox(w - 0.08, 0.006, d - 0.20, 0.001, "glass", (0, y0 + y, z - 0.26)).flag(inner=True)
    put = lambda q, x, y, k=0.22: q.moved(x, split + y + 0.004, z - k).flag(inner=True)
    s += (
        put(bottle(0.25, 0.038, "#f2f0ea", cap="#35506b"), -0.19, 0.03)
        + put(bottle(0.25, 0.038, "#d98a3a"), -0.09, 0.03)
        + put(bottle(0.23, 0.036, "#7a2430"), 0.02, 0.03, 0.26)
    )
    s += put(jar(0.045, 0.11, "#a34a2c"), 0.13, 0.03) + put(jar(0.045, 0.09, "#d9a441"), 0.22, 0.03, 0.16)
    s += put(cheese(), -0.12, 0.30) + put(plates(1, 0.10), 0.12, 0.30) + put(eggs(), 0.12, 0.315) + put(fruits(3, 9), 0.0, 0.56)
    s += (
        put(bowls(1, 0.085, "#87977f"), -0.15, 0.56)
        + put(greens(), -0.15, 0.575)
        + put(jar(0.05, 0.10, "#e6dcc8"), 0.17, 0.56)
        + put(bowls(2, 0.07, CREAM), 0.10, 0.82)
    )
    s += plate(0.10, 0.05, "bulb", (0, h - 0.045, z - 0.10), up=(0, -1, 0)).flag(inner=True)

    def leaf(y0, y1, handle):
        q = rbox(w - 0.004, y1 - y0 - 0.006, 0.055, 0.012, "paint", (0, (y0 + y1) / 2, z + 0.029), c=shell, seg=2)
        q += rbox(w - 0.06, y1 - y0 - 0.08, 0.010, 0.004, "plastic", (0, (y0 + y1) / 2, z - 0.004), only="-z+x-x+y-y", c=white).flag(inner=True)
        q += bar(0.34 if y1 - y0 > 0.8 else 0.20).turned("z", math.pi / 2).scaled(1.4, 1, 1.4).moved(-w / 2 + 0.05, handle, z + 0.056)
        return q

    door = leaf(split, h, 1.18)
    for y in (0.12, 0.45, 0.80):
        door += rbox(w - 0.10, 0.05, 0.07, 0.006, "plastic", (0, split + y, z - 0.045), c="#eef0ee").flag(inner=True)
        door += (
            (
                bottle(0.20, 0.03, BOOKS[int(y * 10) % 9])
                + bottle(0.17, 0.028, "#e6dcc8").moved(0.09, 0, 0)
                + jar(0.03, 0.09, "#8a3b2e").moved(-0.09, 0, 0)
            )
            .moved(0, split + y, z - 0.045)
            .flag(inner=True)
        )
    s += magnets(z + 0.058).moved(0, 1.45, 0) if False else Shape()
    door += magnets(z + 0.058).moved(0.02, 1.45, 0)
    return {"": s, "door": door, "freezer": leaf(0.05, split, 0.55)}


def magnets(z):
    """a note and a picture on the door"""
    s = plate(0.10, 0.14, "paper", (0.0, 0.0, z), up=(0, 0, 1), c="#f4efe2").turned("z", 0.06, (0, 0, z)) + S.picture(
        0.12, 0.09, "art", (0.16, 0.03, z), (0.333, 0.1, 0.667, 0.7)
    )
    return (
        s
        + paint(rod(0.010, 0.006, "plastic", 14).turned("x", math.pi / 2).moved(0, 0.055, z), "#a34a2c")
        + paint(rod(0.010, 0.006, "plastic", 14).turned("x", math.pi / 2).moved(0.16, 0.065, z), "#35506b")
    )


def cheese():
    return paint(lathe([(0, 0), (0.075, 0), (0.08, 0.01), (0.08, 0.045), (0.075, 0.05), (0, 0.05)], "matt", 24), "#ead9a6")


def eggs():
    s = Shape()
    for k in range(6):
        a = k * S.TAU / 6
        s += lathe(
            [(0.022 * math.sin(q), 0.028 - 0.028 * math.cos(q) * (1.0 if q < 1.6 else 1.15)) for q in np.linspace(0, math.pi, 9)],
            "matt",
            14,
            (math.sin(a) * 0.045, 0.004, math.cos(a) * 0.045),
        )
    return paint(s, "#d9b08c")


def ball(r, colour, m="matt", squash=1.0, at=(0, 0, 0)):
    return paint(lathe([(r * math.sin(q), r * squash - r * squash * math.cos(q)) for q in np.linspace(0, math.pi, 11)], m, 20, at), colour)


def fruits(seed, n=7, only=None):
    """only: one of them, or all but one (-1 - k)"""
    rng = np.random.default_rng(seed)
    s = Shape()
    for k in range(n):
        c, r = (("#c8452e", 0.036), ("#d98a2a", 0.037), ("#8ea63d", 0.035), ("#e2b53a", 0.033))[rng.integers(4)]
        if only is not None and (k == -1 - only if only < 0 else k != only):
            continue
        a = k * 2.4
        q = 0.012 + 0.055 * math.sqrt(k / n) * 1.3
        s += ball(r, c, "paint", 0.94, (math.sin(a) * q * 1.2, 0.010 + (0.045 if k > n - 4 else 0), math.cos(a) * q * 1.2))
    return s


def greens():
    s = Shape()
    for k in range(5):
        s += ball(0.030 + 0.004 * (k % 3), "#6f8f4a" if k % 2 else "#87a558", "matt", 1.0, (math.sin(k * 1.3) * 0.04, 0.0, math.cos(k * 1.3) * 0.04))
    return s


def kettle(t):
    w, h, d = t["size"]
    s = lathe(
        [(0, 0), (0.070, 0), (0.078, 0.008), (0.074, 0.09), (0.058, 0.150), (0.050, 0.160), (0.046, 0.168), (0.012, 0.176), (0, 0.176)],
        "paint",
        36,
        c="#2f4a4f",
    )
    s += paint(rod(0.009, 0.020, OAK, 14, (0, 0.175, 0)), "#ffffff")
    s += paint(
        tube(
            S.curve([(0.066, 0.06, 0), (0.10, 0.10, 0), (0.118, 0.155, 0), (0.135, 0.165, 0)], 6),
            [0.016] * 6 + [0.012] * 6 + [0.009] * 7,
            "paint",
            10,
        ),
        "#2f4a4f",
    )
    s += tube(S.curve([(-0.058, 0.14, 0), (-0.10, 0.19, 0), (-0.05, 0.235, 0), (0.03, 0.225, 0)], 7), 0.0075, OAK, 10)
    return {"": s.turned("y", math.pi / 2)}


def fruit(t):
    s = paint(
        lathe([(0, 0.012), (0.05, 0.012), (0.12, 0.055), (0.148, 0.085), (0.152, 0.085), (0.125, 0.045), (0.06, 0.0), (0, 0)], "ceramic", 44), CREAM
    )
    apple = 7  # a red one, on top
    return {"": s + fruits(2, 9, -1 - apple).moved(0, 0.012, 0), "apple": fruits(2, 9, apple).moved(0, 0.012, 0)}


def board(t):
    w, h, d = t["size"]
    s = slab(w, d, 0.020, 0.03, "walnut", (0, 0, 0), 6, 0.004)
    knife = paint(tube([(0.06, 0.034, 0.06), (0.12, 0.034, 0.02)], 0.008, "black", 8), INK) + paint(
        rbox(0.17, 0.001, 0.035, 0.0004, "steel", (-0.03, 0.034, 0.09)).turned("y", 0.59, (-0.03, 0.034, 0.09)), "#d0d3d6"
    )
    s += paint(rod(0.024, 0.10, "paint", 18).turned("z", math.pi / 2).moved(-0.02, 0.044, -0.045), "#c8452e")
    for k in range(4):
        s += ball(0.016, "#5f8049", "matt", 0.6, (-0.12 + k * 0.016, 0.02, -0.01 + (k % 2) * 0.03))
    return {"": s, "knife": knife}


def pot(t):
    c = "#b4694a"
    s = paint(lathe([(0, 0), (0.095, 0), (0.105, 0.01), (0.108, 0.115), (0.112, 0.118), (0.112, 0.122), (0.02, 0.142), (0, 0.143)], "paint", 40), c)
    s += paint(rod(0.012, 0.018, "brass", 16, (0, 0.142, 0)), BRASS)
    for x in (-1, 1):
        s += paint(
            tube([(x * 0.106, 0.092, -0.03), (x * 0.138, 0.097, -0.022), (x * 0.138, 0.097, 0.022), (x * 0.106, 0.092, 0.03)], 0.007, "paint", 8), c
        )
    return {"": s}


def broom(t):
    """leans against the wall; its handle is held at 1.10"""
    s = tube([(0, 0.10, 0), (0, 1.42, 0)], 0.012, OAK, 12) + rbox(0.34, 0.045, 0.05, 0.012, OAK, (0, 0.115, 0), seg=2, grain="x")
    rng = np.random.default_rng(1)
    v, f = [], []
    for k in range(260):
        x, z = rng.uniform(-0.155, 0.155), rng.uniform(-0.018, 0.018)
        i = len(v)
        v += [[x - 0.0016, 0.10, z], [x + 0.0016, 0.10, z], [x * 1.09 + 0.0016, 0.0, z * 1.8], [x * 1.09 - 0.0016, 0.0, z * 1.8]]
        f += [[i, i + 1, i + 2], [i, i + 2, i + 3]]
    s += S.piece(v, np.tile([0, 0.3, 0.95], (len(v), 1)), np.zeros((len(v), 2)), f, "matt", c="#c9b083", two=True)
    return {"": s}
