"""The shapes the furniture is made of: boxes with rounded edges, turned and bent pieces, cushions, and cloth that is laid over things.

A Shape is a list of pieces; a piece is points, normals, uv (in metres for materials that repeat), triangles and one material.
Frame of every thing: x to its right hand side as seen from its front, y up, z towards the front."""

import math

import numpy as np

TAU = 2 * math.pi


class Shape:
    def __init__(self, pieces=()):
        self.pieces = list(pieces)

    def __add__(self, other):
        return Shape(self.pieces + other.pieces)

    def __iadd__(self, other):
        self.pieces += other.pieces
        return self

    def moved(self, x=0.0, y=0.0, z=0.0):
        s = np.array([x, y, z])
        return Shape([dict(p, v=p["v"] + s) for p in self.pieces])

    def turned(self, axis, angle, about=(0, 0, 0)):
        """right-handed round x, y or z"""
        c, s = math.cos(angle), math.sin(angle)
        m = dict(x=[[1, 0, 0], [0, c, -s], [0, s, c]], y=[[c, 0, s], [0, 1, 0], [-s, 0, c]], z=[[c, -s, 0], [s, c, 0], [0, 0, 1]])[axis]
        m, o = np.array(m), np.array(about, float)
        return Shape([dict(p, v=(p["v"] - o) @ m.T + o, n=p["n"] @ m.T) for p in self.pieces])

    def scaled(self, x, y=None, z=None):
        s = np.array([x, x if y is None else y, x if z is None else z], float)
        out = []
        for p in self.pieces:
            n = p["n"] / s
            f = p["f"] if s.prod() > 0 else p["f"][:, ::-1]
            out.append(dict(p, v=p["v"] * s, n=n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12), f=f))
        return Shape(out)

    def material(self, name):
        return Shape([dict(p, m=name) for p in self.pieces])

    def flag(self, **k):
        """flat: gets a light map of its own (only for one level plane); inner: seen when a door is open"""
        return Shape([dict(p, **k) for p in self.pieces])

    def bent(self, f):
        """moves every point with f(v) and finds the normals again"""
        out = []
        for p in self.pieces:
            v = f(p["v"].copy())
            out.append(dict(p, v=v, n=smooth(v, p["f"], p["n"])))
        return Shape(out)

    def box(self):
        v = np.concatenate([p["v"] for p in self.pieces])
        return v.min(0), v.max(0)

    def count(self):
        return sum(len(p["f"]) for p in self.pieces)


def piece(v, n, uv, f, m, **k):
    return Shape([dict(v=np.asarray(v, float), n=np.asarray(n, float), uv=np.asarray(uv, float), f=np.asarray(f, int).reshape(-1, 3), m=m, **k)])


def smooth(v, f, old=None, weld=1e-5):
    """normals over shared edges; points in the same place count as one unless their old normals differ much"""
    key = np.round(v / weld).astype(np.int64)
    if old is not None:
        key = np.concatenate([key, np.round(old * 1.2).astype(np.int64)], 1)
    _, one = np.unique(key, axis=0, return_inverse=True)
    one = one.ravel()
    face = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    total = np.zeros((one.max() + 1, 3))
    for i in range(3):
        np.add.at(total, one[f[:, i]], face)
    n = total[one]
    size = np.linalg.norm(n, axis=1, keepdims=True)
    return np.where(size > 1e-14, n / np.maximum(size, 1e-14), [0, 1, 0])


def grid(nu, nv, wrap_u=False):
    """triangles of a net of nu x nv points, u running fastest"""
    a = np.arange(nu * nv).reshape(nv, nu)
    p, q, r, s = a[:-1, :-1].ravel(), a[:-1, 1:].ravel(), a[1:, 1:].ravel(), a[1:, :-1].ravel()
    return np.concatenate([np.stack([p, q, r], 1), np.stack([p, r, s], 1)])


def steps(half, r, seg, cell):
    """places along an edge of a rounded box"""
    inner = half - r
    bow = [inner + r * math.tan(k / seg * math.pi / 4) for k in range(1, seg + 1)] if r > 0 else []
    n = max(1, math.ceil(2 * inner / cell)) if cell else 1
    flat = np.linspace(-inner, inner, n + 1)
    return np.concatenate([[-b for b in bow[::-1]], flat, bow])


def rbox(w, h, d, r=0.004, m="white", at=(0, 0, 0), seg=1, cell=None, grain="y", only=None, **k):
    """A box with round edges, its middle at `at`. grain: the axis the pattern runs along. only: some of its faces, as in "+y-z"."""
    size = np.array([w, h, d]) / 2
    r = min(r, size.min() * 0.999)
    out = Shape()
    long = "xyz".index(grain)
    for axis in range(3):
        for sign in (1, -1):
            if only and ("+" if sign > 0 else "-") + "xyz"[axis] not in only:
                continue
            a, b = (axis + 1) % 3, (axis + 2) % 3
            if sign < 0:
                a, b = b, a
            u, v = steps(size[a], r, seg, cell), steps(size[b], r, seg, cell)
            p = np.zeros((len(v), len(u), 3))
            p[..., axis] = sign * size[axis]
            p[..., a] = u
            p[..., b] = v[:, None]
            p = p.reshape(-1, 3)
            inner = np.clip(p, -(size - r), size - r)
            n = p - inner
            n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12) if r > 0 else np.eye(3)[axis] * sign + 0 * p
            q = inner + n * r
            # the pattern runs along the grain; on the ends of the piece it is cut across
            t = [i for i in range(3) if i != axis]
            down = long if long in t else t[1]
            side = t[0] if t[1] == down else t[1]
            uv = np.stack([q[:, side], q[:, down]], 1) + np.array([at[side], at[down]])
            out += piece(q + np.array(at), n, uv, grid(len(u), len(v)), m, **k)
    return out


def plate(w, d, m, at=(0, 0, 0), up=(0, 1, 0), cell=None, along="u", **k):
    """a flat rectangle, seen from the side `up` points to"""
    up = np.array(up, float)
    side = np.array([1.0, 0, 0]) if abs(up[0]) < 0.5 else np.array([0, 0, -1.0]) * np.sign(up[0])
    if up[2] > 0.5:
        side = np.array([1.0, 0, 0])
    if up[2] < -0.5:
        side = np.array([-1.0, 0, 0])
    back = np.cross(side, up)
    nu, nv = (max(1, math.ceil(x / cell)) if cell else 1 for x in (w, d))
    a, b = np.meshgrid(np.linspace(-w / 2, w / 2, nu + 1), np.linspace(-d / 2, d / 2, nv + 1))
    v = np.array(at) + a.reshape(-1, 1) * side - b.reshape(-1, 1) * back
    uv = np.stack([a.ravel(), b.ravel()], 1)
    f = grid(nu + 1, nv + 1)
    q = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
    if q @ up < 0:
        f = f[:, ::-1]
    return piece(v, np.tile(up, (len(v), 1)), uv if along == "u" else uv[:, ::-1], f, m, **k)


def picture(w, h, m, at=(0, 0, 0), rect=(0, 0, 1, 1), **k):
    """an upright picture that looks to +z, with uv from 0 to 1 (rect: which part of it, from the top left)"""
    s = plate(w, h, m, at, up=(0, 0, 1), **k)
    p = s.pieces[0]
    q = p["v"] - np.array(at)
    x, y = q[:, 0] / w + 0.5, 0.5 - q[:, 1] / h
    p["uv"] = np.stack([rect[0] + x * (rect[2] - rect[0]), rect[1] + y * (rect[3] - rect[1])], 1)
    return s


def lathe(profile, m, seg=24, at=(0, 0, 0), sharp=None, uv_scale=1.0, **k):
    """turned round the y axis: profile = [(radius, height), ...] from the bottom outside upwards. sharp: indices with an edge."""
    p = np.array(profile, float)
    out = Shape()
    cuts = [0] + sorted(sharp or []) + [len(p) - 1]
    a = np.linspace(0, TAU, seg + 1)
    far = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        q = p[lo : hi + 1]
        if len(q) < 2:
            continue
        t = np.gradient(q, axis=0) if len(q) > 2 else np.repeat(q[1:] - q[:1], 2, 0)
        nr, ny = t[:, 1], -t[:, 0]
        size = np.hypot(nr, ny) + 1e-12
        nr, ny = nr / size, ny / size
        v = np.stack([np.outer(q[:, 0], np.sin(a)), np.repeat(q[:, 1:], seg + 1, 1), np.outer(q[:, 0], np.cos(a))], -1).reshape(-1, 3)
        n = np.stack([np.outer(nr, np.sin(a)), np.repeat(ny[:, None], seg + 1, 1), np.outer(nr, np.cos(a))], -1).reshape(-1, 3)
        uv = np.stack([np.outer(np.full(len(q), max(p[:, 0].max(), 1e-3)), a), np.repeat(far[lo : hi + 1, None], seg + 1, 1)], -1).reshape(-1, 2)
        f = grid(seg + 1, len(q))
        area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1)
        out += piece(v + np.array(at), n, uv * uv_scale, f[area > 1e-12], m, **k)
    return out


def rod(r, h, m, seg=12, at=(0, 0, 0), top=None, bevel=0.002, **k):
    """an upright round rod that stands at `at`; top: its radius at the upper end"""
    q = r if top is None else top
    b = min(bevel, r * 0.45, h * 0.3)
    return lathe(
        [(0, 0), (r - b, 0), (r, b), (q, h - b), (q - min(b, q * 0.45), h), (0, h)], m, seg, at, sharp=[1, 2, 3, 4] if b < 0.001 else [1, 4], **k
    )


def tube(path, r, m, seg=8, closed=False, caps=True, **k):
    """a round bar bent along a path; r may be a list"""
    p = np.array(path, float)
    n = len(p)
    r = np.broadcast_to(np.asarray(r, float), (n,))
    t = np.gradient(p, axis=0) if not closed else np.roll(p, -1, 0) - np.roll(p, 1, 0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
    first = np.array([0, 1.0, 0]) if abs(t[0][1]) < 0.9 else np.array([1.0, 0, 0])
    side = np.cross(t[0], first)
    side /= np.linalg.norm(side)
    a = np.linspace(0, TAU, seg + 1)
    v, nn, uv, far = [], [], [], 0.0
    for i in list(range(n)) + ([0] if closed else []):
        side = side - t[i] * (side @ t[i])
        side /= np.linalg.norm(side) + 1e-12
        other = np.cross(t[i], side)
        q = np.outer(np.cos(a), side) + np.outer(np.sin(a), other)
        v.append(p[i] + q * r[i])
        nn.append(q)
        uv.append(np.stack([a * r.max(), np.full(seg + 1, far)], 1))
        far += np.linalg.norm(p[(i + 1) % n] - p[i])
    rows = len(v)
    f = grid(seg + 1, rows)[:, ::-1]
    out = piece(np.concatenate(v), np.concatenate(nn), np.concatenate(uv), f, m, **k)
    if caps and not closed:
        for i, s in ((0, -1), (n - 1, 1)):
            c = np.concatenate([[p[i]], v[i][:-1]])
            fan = np.array([[0, j + 1, (j + 1) % seg + 1] for j in range(seg)])
            q = np.cross(c[fan[0, 1]] - c[0], c[fan[0, 2]] - c[0])
            out += piece(c, np.tile(t[i] * s, (len(c), 1)), c[:, :2], fan if q @ t[i] * s > 0 else fan[:, ::-1], m, **k)
    return out


def curve(points, n=12):
    """a smooth line through some points (Catmull-Rom)"""
    p = np.array(points, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1 : i + 3]
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    return np.array(out + [p[-2]])


def outline(w, d, r, seg=6):
    """a rectangle with round corners, counter-clockwise seen from above"""
    out = []
    for cx, cz, a in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)):
        for k in range(seg + 1):
            q = (a + k / seg) * math.pi / 2
            out.append(((w / 2 - r) * cx + r * math.cos(q), (d / 2 - r) * cz + r * math.sin(q)))
    return np.array(out)


def loft(rings, m, cap=(True, True), closed=True, sharp=(), **k):
    """a skin over rings of the same number of points [(n,3), ...], from bottom to top; sharp: ring numbers with an edge"""
    out = Shape()
    rings = [np.asarray(q, float) for q in rings]
    cuts = [0] + sorted(sharp) + [len(rings) - 1]
    n = len(rings[0])
    for lo, hi in zip(cuts[:-1], cuts[1:]):
        v = np.concatenate([np.concatenate([q, q[:1]]) for q in rings[lo : hi + 1]])
        f = grid(n + 1, hi - lo + 1)
        a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([rings[lo], rings[lo][:1]]), axis=0), axis=1))])
        h = np.concatenate([[0], np.cumsum([np.linalg.norm(rings[i + 1] - rings[i], axis=1).mean() for i in range(lo, hi)])])
        uv = np.stack([np.tile(a, hi - lo + 1), np.repeat(h, n + 1)], 1)
        middle = np.mean(rings[lo], 0)
        q = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]])
        if q @ (v[f[0, 0]] - middle) < 0:
            f = f[:, ::-1]
        out += piece(v, smooth(v, f), uv, f, m, **k)
    for i, s in ((0, -1), (-1, 1)):
        if cap[i]:
            q = rings[i]
            c = np.concatenate([[q.mean(0)], q])
            fan = np.array([[0, j + 1, (j + 1) % n + 1] for j in range(n)])
            face = np.cross(c[fan[:, 1]] - c[0], c[fan[:, 2]] - c[0]).sum(0)
            if face[1] * s < 0:
                fan, face = fan[:, ::-1], -face
            out += piece(c, np.tile(face / (np.linalg.norm(face) + 1e-12), (len(c), 1)), c[:, [0, 2]], fan, m, **k)
    return out


def slab(w, d, h, r, m, at=(0, 0, 0), seg=6, edge=0.003, **k):
    """a board with round corners seen from above; stands at `at`"""
    o = outline(w, d, r, seg)
    ring = lambda s, y: np.stack([o[:, 0] * (1 - 2 * s / w), np.full(len(o), y), o[:, 1] * (1 - 2 * s / d)], 1) + np.array(at)
    return loft([ring(edge, 0), ring(0, edge), ring(0, h - edge), ring(edge, h)], m, **k)


def noise(p, seed=0, octaves=3):
    """soft wavy noise, about -1 to 1"""
    rng = np.random.default_rng(seed)
    out = np.zeros(len(p))
    size = 1.0
    for _ in range(octaves):
        for _ in range(4):
            k = rng.normal(0, 1, p.shape[1])
            out += size * np.sin(p @ (k * TAU / size * 0.55) + rng.uniform(0, TAU)) / 4
        size *= 0.5
    return out


def cushion(w, h, t, m, seed=0, n=18, pinch=0.35, piping=None):
    """a sewn cushion standing upright, its middle at the origin: two sides that meet in a seam, thin corners, soft creases. It is as soft at a
    place as it is thick there, and hard at the seam"""
    a = np.sin(np.linspace(-1, 1, n) * math.pi / 2)
    x, y = np.meshgrid(a, a)
    x, y = x.ravel(), y.ravel()
    out = Shape()
    edge = 1 - np.maximum(np.abs(x), np.abs(y)) ** 6
    full = ((1 - x**2) * (1 - y**2)) ** 0.36
    # the sides are drawn in between the corners
    draw = 1 - 0.055 * (1 - (np.abs(y)) ** 2) * np.abs(x) ** 4, 1 - 0.055 * (1 - (np.abs(x)) ** 2) * np.abs(y) ** 4
    px, py = x * w / 2 * draw[0], y * h / 2 * draw[1]
    crease = noise(np.stack([px, py], 1) * 7, seed) * 0.010
    spokes = np.sin(np.arctan2(y, x) * 16 + seed) * 0.004 * np.maximum(np.abs(x), np.abs(y)) ** 3 * edge
    for s in (1, -1):
        z = s * (t / 2 * full * (1 + s * 0.1 * noise(np.stack([px, py], 1) * 3, seed + 5, 1)) + (crease + spokes) * edge * full)
        v = np.stack([px, py, z], 1)
        f = grid(n, n) if s > 0 else grid(n, n)[:, ::-1]
        out += piece(v, smooth(v, f), np.stack([px * s, py], 1), f, m, soft=full)
    if piping:
        i = np.concatenate([np.arange(n - 1), (n - 1) + n * np.arange(n - 1), n * n - 1 - np.arange(n - 1), n * (n - 1) - n * np.arange(n - 1)])
        out += tube(np.stack([px[i], py[i], 0 * i], 1), 0.004, piping, 6, closed=True)
    return out


def soft_box(w, h, d, m, r=0.05, cell=0.05, puff=0.02, seed=0, grain="z", wrinkle=0.003, seg=3, only=None):
    """a filled cushion with a box shape: round edges, a full top, slight creases; its middle at the origin"""
    s = rbox(w, h, d, r, m, seg=seg, cell=cell, grain=grain, only=only)

    def fill(v):
        a, b, c = np.clip(np.abs(v[:, 0]) / (w / 2), 0, 1), np.clip(np.abs(v[:, 1]) / (h / 2), 0, 1), np.clip(np.abs(v[:, 2]) / (d / 2), 0, 1)
        out = v.copy()
        out[:, 1] += np.sign(v[:, 1]) * puff * (1 - a**2.5) * (1 - c**2.5) * b**2
        out[:, 2] += np.sign(v[:, 2]) * puff * 0.6 * (1 - a**2.5) * (1 - b**2) * c**2
        out[:, 0] += np.sign(v[:, 0]) * puff * 0.4 * (1 - c**2.5) * (1 - b**2) * a**2
        return out + (noise(v * [6, 9, 6], seed) * wrinkle)[:, None] * np.array([0.3, 1, 0.5])

    return s.bent(fill)
