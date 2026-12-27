"""The light of a home, worked out once: what arrives at every point of every surface, from the sky and sun through the windows and from
each lamp on its own, with three bounces. The page adds the lamps that are on. Warp uses an NVIDIA card if there is one; without it this
runs on the processor, which is enough for one room, or for the few things that have changed.

    python tools/bake.py meshes.npz light.npz [rays]
    python tools/bake.py meshes.npz light.npz [rays] --keep old_meshes.npz old_light.npz [thing ...]     only what is new, and these things
                                             (`sofa`, or `hall/room` for the walls and the floor of the hall)
    python tools/bake.py meshes.npz --look picture.png x y z  tx ty tz  [day|evening]"""

import math
import sys
import time

import numpy as np
import warp as wp

import layout as L
from materials import M

SU, SV = L.SHIFT
TEXEL = 0.045  # metres per point of light on walls and floors
SUN = np.array([0.42, 0.62, 0.66])  # from the south-west, high enough to reach the middle of the hall
SUN = SUN / np.linalg.norm(SUN)
SUNLIGHT = (4.6, 4.1, 3.5)
DEAD = 0.004  # darker than this a point lies inside of something


@wp.func
def sky(d: wp.vec3) -> wp.vec3:
    up = wp.clamp(d[1], 0.0, 1.0)
    high = wp.vec3(0.74, 0.86, 1.0) * 4.6
    low = wp.vec3(1.0, 0.985, 0.95) * 4.6
    ground = wp.vec3(0.42, 0.44, 0.38) * 2.6
    if d[1] < 0.0:
        return ground
    k = wp.sqrt(up)
    return low * (1.0 - k) + high * k


@wp.func
def free(mesh: wp.uint64, o: wp.vec3, d: wp.vec3, far: float) -> bool:
    q = wp.mesh_query_ray(mesh, o, d, far)
    return not q.result


@wp.func
def around(n: wp.vec3, a: float, b: float) -> wp.vec3:
    """a direction round n, more often near it (cosine)"""
    r = wp.sqrt(a)
    t = 6.2831853 * b
    s = wp.vec3(1.0, 0.0, 0.0)
    if wp.abs(n[0]) > 0.7:
        s = wp.vec3(0.0, 1.0, 0.0)
    u = wp.normalize(wp.cross(n, s))
    v = wp.cross(n, u)
    return wp.normalize(u * (r * wp.cos(t)) + v * (r * wp.sin(t)) + n * wp.sqrt(wp.max(0.0, 1.0 - a)))


@wp.func
def from_window(mesh: wp.uint64, p: wp.vec3, n: wp.vec3, mid: wp.vec3, u: wp.vec3, h: float, into: wp.vec3, a: float, b: float) -> wp.vec3:
    """sky seen through one place of a window; |u| is half its width"""
    q = mid + u * (2.0 * a - 1.0) + wp.vec3(0.0, h * (2.0 * b - 1.0), 0.0)
    d = q - p
    r2 = wp.dot(d, d)
    r = wp.sqrt(r2)
    d = d / r
    c = wp.dot(n, d)
    e = -wp.dot(into, d)
    if c <= 0.0 or e <= 0.0:
        return wp.vec3(0.0, 0.0, 0.0)
    if not free(mesh, p + n * 0.002, d, r + 6.0):
        return wp.vec3(0.0, 0.0, 0.0)
    return sky(d) * wp.min(
        c * e * 4.0 * wp.length(u) * h / wp.max(r2, 0.02) / 3.14159265, 2.0
    )  # one ray close to the pane must not outshine the others


@wp.func
def direct_day(
    mesh: wp.uint64,
    p: wp.vec3,
    n: wp.vec3,
    mids: wp.array(dtype=wp.vec3),
    us: wp.array(dtype=wp.vec3),
    hs: wp.array(dtype=float),
    intos: wp.array(dtype=wp.vec3),
    state: wp.uint32,
    open_air: float,
) -> wp.vec3:
    out = wp.vec3(0.0, 0.0, 0.0)
    for k in range(mids.shape[0]):
        out += from_window(mesh, p, n, mids[k], us[k], hs[k], intos[k], wp.randf(state), wp.randf(state))
    if open_air > 0.5:
        d = around(n, wp.randf(state), wp.randf(state))
        if free(mesh, p + n * 0.002, d, 60.0):
            out += sky(d)
    return out


@wp.func
def direct_sun(mesh: wp.uint64, p: wp.vec3, n: wp.vec3, sun: wp.vec3, light: wp.vec3, state: wp.uint32) -> wp.vec3:
    j = wp.vec3(wp.randf(state) - 0.5, wp.randf(state) - 0.5, wp.randf(state) - 0.5) * 0.018
    s = wp.normalize(sun + j)
    c = wp.dot(n, s)
    if c > 0.0 and free(mesh, p + n * 0.002, s, 60.0):
        return light * c
    return wp.vec3(0.0, 0.0, 0.0)


@wp.func
def direct_lamp(mesh: wp.uint64, p: wp.vec3, n: wp.vec3, at: wp.vec3, r: float, up: float, down: float, side: float, state: wp.uint32) -> float:
    j = wp.vec3(wp.randf(state) - 0.5, wp.randf(state) - 0.5, wp.randf(state) - 0.5) * (1.5 * r)
    d = at + j - p
    r2 = wp.max(wp.dot(d, d), 0.0025)
    l = wp.sqrt(r2)
    d = d / l
    c = wp.dot(n, d)
    if c <= 0.0:
        return 0.0
    y = d[1]  # positive: the point lies below the lamp
    k = side
    if y > 0.0:
        k = side + (down - side) * wp.smoothstep(0.55, 0.80, y)
    else:
        k = side + (up - side) * wp.smoothstep(0.55, 0.80, -y)
    if not free(mesh, p + n * 0.002, d, wp.max(l - 0.01, 0.001)):
        return 0.0
    return k * c / (r2 + 0.02)


@wp.kernel
def gather(
    mesh: wp.uint64,
    P: wp.array(dtype=wp.vec3),
    N: wp.array(dtype=wp.vec3),
    air: wp.array(dtype=float),
    face_n: wp.array(dtype=wp.vec3),
    face_c: wp.array(dtype=wp.vec3),
    two: wp.array(dtype=int),
    mids: wp.array(dtype=wp.vec3),
    us: wp.array(dtype=wp.vec3),
    hs: wp.array(dtype=float),
    intos: wp.array(dtype=wp.vec3),
    sun: wp.vec3,
    light: wp.vec3,
    lat: wp.array(dtype=wp.vec3),
    lform: wp.array(dtype=wp.vec4),
    rays: int,
    seed: int,
    day: wp.array(dtype=wp.vec3),
    lamp: wp.array(dtype=float, ndim=2),
    beam: wp.array(dtype=wp.vec3),
):
    t = wp.tid()
    n0 = N[t] * 1.0
    L = lat.shape[0]
    total = wp.vec3(0.0, 0.0, 0.0)
    straight = wp.vec3(0.0, 0.0, 0.0)
    for i in range(rays):
        state = wp.rand_init(seed, t * 4096 + i)
        p = P[t] + wp.vec3(0.0, 0.0, 0.0)
        n = n0 * 1.0
        w = wp.vec3(1.0, 1.0, 1.0)
        for b in range(5):
            total += wp.cw_mul(w, direct_day(mesh, p, n, mids, us, hs, intos, state, air[t] * float(b == 0)))
            if b == 0:
                straight += direct_sun(mesh, p, n, sun, light, state)
            else:
                total += wp.cw_mul(w, direct_sun(mesh, p, n, sun, light, state))
            g = (w[0] + w[1] + w[2]) / 3.0
            for k in range(L):
                f = lform[k]
                lamp[t, k] += g * direct_lamp(mesh, p, n, lat[k], f[0], f[1], f[2], f[3], state) / float(rays)
            if b == 4:
                break
            d = around(n, wp.randf(state), wp.randf(state))
            q = wp.mesh_query_ray(mesh, p + n * 0.002, d, 60.0)
            if not q.result:
                break
            m = face_n[q.face]
            if wp.dot(m, d) > 0.0:
                m = -m
            p = p + n * 0.002 + d * q.t
            n = m
            w = wp.cw_mul(w, face_c[q.face])
    day[t] = total / float(rays)
    beam[t] = straight / float(rays)


@wp.kernel
def picture(
    mesh: wp.uint64,
    eye: wp.vec3,
    right: wp.vec3,
    up: wp.vec3,
    ahead: wp.vec3,
    wide: int,
    high: int,
    tan: float,
    face_n: wp.array(dtype=wp.vec3),
    face_c: wp.array(dtype=wp.vec3),
    f: wp.array(dtype=int),
    n: wp.array(dtype=wp.vec3),
    air: wp.array(dtype=float),
    mids: wp.array(dtype=wp.vec3),
    us: wp.array(dtype=wp.vec3),
    hs: wp.array(dtype=float),
    intos: wp.array(dtype=wp.vec3),
    sun: wp.vec3,
    light: wp.vec3,
    lat: wp.array(dtype=wp.vec3),
    lform: wp.array(dtype=wp.vec4),
    lcol: wp.array(dtype=wp.vec3),
    evening: float,
    rays: int,
    out: wp.array(dtype=wp.vec3),
):
    t = wp.tid()
    total = wp.vec3(0.0, 0.0, 0.0)
    for i in range(rays):
        state = wp.rand_init(7, t * 512 + i)
        x = (float(t % wide) + wp.randf(state)) / float(wide) * 2.0 - 1.0
        y = 1.0 - (float(t // wide) + wp.randf(state)) / float(high) * 2.0
        d = wp.normalize(ahead + right * (x * tan * float(wide) / float(high)) + up * (y * tan))
        p = eye * 1.0
        w = wp.vec3(1.0, 1.0, 1.0)
        for b in range(5):
            q = wp.mesh_query_ray(mesh, p, d, 60.0)
            if not q.result:
                if b == 0:
                    total += sky(d) * (1.0 - 0.9 * evening)
                break
            m = face_n[q.face]
            if wp.dot(m, d) > 0.0:
                m = -m
            p = p + d * q.t
            w = wp.cw_mul(w, face_c[q.face])
            if evening < 0.5:
                total += wp.cw_mul(w, direct_day(mesh, p, m, mids, us, hs, intos, state, 0.0) + direct_sun(mesh, p, m, sun, light, state))
            else:
                for k in range(lat.shape[0]):
                    g = lform[k]
                    total += wp.cw_mul(w, lcol[k]) * direct_lamp(mesh, p, m, lat[k], g[0], g[1], g[2], g[3], state)
            p = p + m * 0.002
            d = around(m, wp.randf(state), wp.randf(state))
    out[t] = total / float(rays)


class Scene:
    def __init__(self, path):
        d = np.load(path)
        self.d = {k: d[k] for k in d.files}
        self.names, self.groups = [str(s) for s in d["materials"]], [tuple(map(str, g)) for g in d["groups"]]
        self.albedo = np.array([colour(M[m]) for m in self.names])
        self.kind = np.array([M[m]["kind"] for m in self.names])

    def occluders(self, away=()):
        """triangles that keep light off: not glass, not the lamps themselves, not what is held in the hand"""
        d, f = self.d, self.d["f"]
        kind = self.kind[d["m"][f[:, 0]]]
        room = np.array([g[0] for g in self.groups])[d["g"][f[:, 0]]]
        thing = np.array([g[1] for g in self.groups])[d["g"][f[:, 0]]]
        lamps = [q[0] for q in L.LAMPS]
        keep = ~np.isin(kind, ("glass", "shade", "bulb", "water")) & (room != "props") & ~np.isin(thing, lamps)
        if len(away):
            keep &= ~np.isin(d["g"][f[:, 0]], away)
        return f[keep]

    def mesh(self, away=()):
        d = self.d
        v = d["v"].copy()
        self.open_doors(v)
        f = self.occluders(away)
        a, b, c = (v[f[:, k]] for k in range(3))
        n = np.cross(b - a, c - a)
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        col = np.clip(self.albedo[d["m"][f[:, 0]]] * d["c"][f[:, 0]] ** 2.2, 0.03, 0.90)
        grey = col @ [0.3, 0.59, 0.11]
        col = np.clip((col * 0.6 + grey[:, None] * 0.4) * 1.12, 0.03, 0.90)  # a camera's white balance takes away most of the wood's orange
        arr = lambda q: wp.array(np.asarray(q, np.float32), dtype=wp.vec3)
        self.kept = (wp.array(v.astype(np.float32), dtype=wp.vec3), wp.array(f.astype(np.int32).ravel(), dtype=int))
        return wp.Mesh(*self.kept), arr(n), arr(col)

    def moving(self):
        """doors and drawers of the furniture: what lies behind them is lit with them away"""
        kinds = ("worktop", "cupboard", "fridge", "wardrobe", "washer", "bedside", "desk", "basin")
        those = {t["id"] for t in L.THINGS if t["kind"] in kinds}
        return [k for k, g in enumerate(self.groups) if g[2] and g[1] in those]

    def open_doors(self, v):
        """doors between rooms stand open while the light is worked out"""
        d = self.d
        for name, _, _, hinge, angle, *_ in L.DOORS:
            if outer(name):
                continue
            g = [k for k, q in enumerate(self.groups) if q[1] == name and q[2] == "leaf"]
            on = np.isin(d["g"], g)
            o = np.array([hinge[0] - SU, 0, hinge[1] - SV])
            c, s = math.cos(angle), math.sin(angle)
            q = v[on] - o
            v[on] = np.stack([c * q[:, 0] + s * q[:, 2], q[:, 1], -s * q[:, 0] + c * q[:, 2]], 1) + o


def outer(door):
    """is this a door to the outside? Those stay shut while the light is worked out"""
    wall = next(o[1] for o in L.OPENINGS if o[0] == door)
    return next(w[3] for w in L.WALLS if w[0] == wall) == L.OUTER


def colour(m):
    """mean colour as light (linear)"""
    c = np.array(m["tone"] or m["tint"]) * np.array(m["tint"])
    if m["file"] and not m["tone"] and m["size"] is None:
        c = np.array([0.62, 0.55, 0.46])
    return c**2.2


def lights():
    arr = lambda q: wp.array(np.asarray(q, np.float32), dtype=wp.vec3)
    mids = arr([(u - SU, y, v - SV) for _, u, y, v, *_ in L.PORTALS])
    us = arr([(w, 0, 0) if a == "u" else (0, 0, w) for _, _, _, _, w, _, a, _ in L.PORTALS])
    hs = wp.array(np.array([p[5] for p in L.PORTALS], np.float32), dtype=float)
    intos = arr([p[7] for p in L.PORTALS])
    lat = arr([(q[1] - SU, q[2], q[3] - SV) for q in L.LAMPS])
    lform = wp.array(np.array([(q[4], q[5], q[6], q[7]) for q in L.LAMPS], np.float32), dtype=wp.vec4)
    lcol = arr([np.array(q[8]) ** 2.2 * q[9] for q in L.LAMPS])
    return mids, us, hs, intos, wp.vec3(*map(float, SUN)), wp.vec3(*SUNLIGHT), lat, lform, lcol


def sheets(d):
    """flat pieces get a net of light of their own: (first point, last point, corner, u, v, how many) for each"""
    out = []
    on = d["flat"] > 0
    # every flat piece is a plate of four points, one after the other
    k = 0
    idx = np.flatnonzero(on)
    while k < len(idx):
        q = idx[k : k + 4]
        p = d["v"][q]
        u, v = p[1] - p[0], p[2] - p[0]
        nu, nv = (max(2, int(math.ceil(np.linalg.norm(a) / (TEXEL * float(d["flat"][q[0]]) / 0.04)))) for a in (u, v))
        out.append((int(q[0]), p[0], u, v, nu, nv, d["n"][q[0]]))
        k += 4
    return out


def run(scene, P, N, air, away, rays):
    block = 60000 if wp.get_device().is_cuda else 4000  # so many points at a time
    mesh, fn, fc = scene.mesh(away)
    mids, us, hs, intos, sun, light, lat, lform, _ = lights()
    day, lamp, beam = np.zeros((len(P), 3), np.float32), np.zeros((len(P), len(L.LAMPS)), np.float32), np.zeros((len(P), 3), np.float32)
    two = wp.zeros(1, dtype=int)
    for a in range(0, len(P), block):
        p = wp.array(P[a : a + block].astype(np.float32), dtype=wp.vec3)
        n = wp.array(N[a : a + block].astype(np.float32), dtype=wp.vec3)
        o = wp.array(air[a : a + block].astype(np.float32), dtype=float)
        dd, ll, bb = np.zeros((p.shape[0], 3)), np.zeros((p.shape[0], len(L.LAMPS))), np.zeros((p.shape[0], 3))
        passes = max(1, rays // 64)
        for s in range(passes):  # in short passes, so that others can use the card in between
            x, y, z = wp.zeros(p.shape[0], dtype=wp.vec3), wp.zeros((p.shape[0], len(L.LAMPS)), dtype=float), wp.zeros(p.shape[0], dtype=wp.vec3)
            wp.launch(
                gather,
                p.shape[0],
                inputs=[mesh.id, p, n, o, fn, fc, two, mids, us, hs, intos, sun, light, lat, lform, 64, 1000 * s + a // block, x, y, z],
            )
            dd += x.numpy() / passes
            ll += y.numpy() / passes
            bb += z.numpy() / passes
        day[a : a + block], lamp[a : a + block], beam[a : a + block] = dd, ll, bb
        print(f"   {a + p.shape[0]:,} of {len(P):,}", flush=True)
    return day, lamp, beam


def dead(day, lamp, beam):
    return (day + beam).mean(1) + lamp.sum(1) < DEAD


def both(scene, P, N, air, away, rays):
    """thin things may have their outside turned in: what stays dark is tried from its other side"""
    out = run(scene, P, N, air, away, rays)
    no = np.flatnonzero(dead(*out))
    if len(no):
        other = run(scene, P[no] - N[no] * 0.008, -N[no], air[no], away, rays)
        for a, b in zip(out, other):
            a[no] = np.maximum(a[no], b)
    print("   dark at first", len(no), "still dark", int(dead(*out).sum()), flush=True)
    return out[0] + out[2], out[1]


def smooth(x, ok, nu, nv, wide=1.3):
    """a net of light without its grain; points inside of other things take the light next to them"""
    from scipy.ndimage import gaussian_filter, median_filter

    q, k = x.reshape(nv, nu, -1).astype(np.float64), ok.reshape(nv, nu).astype(np.float64)
    if not k.any():
        return x
    for r in (0.8, 2.0, 6.0, 20.0):  # holes are filled from near by first, then from further away
        w = gaussian_filter(k, r, mode="nearest")
        near = np.stack([gaussian_filter(q[..., c] * k, r, mode="nearest") for c in range(q.shape[2])], -1) / np.maximum(w, 1e-6)[..., None]
        fill = (k < 0.5) & (w > 0.02)
        q[fill], k = near[fill], np.where(fill, 1.0, k)
    if min(nu, nv) > 3:
        q = np.stack([gaussian_filter(median_filter(q[..., c], 3, mode="nearest"), wide, mode="nearest") for c in range(q.shape[2])], -1)
    return q.reshape(nu * nv, -1).astype(np.float32)


def air_grid():
    """places in the air of the rooms, in the plan"""
    b = np.array([b for _, _, b in L.ROOMS])
    (u0, v0), (u1, v1) = b[:, :2].min(0), b[:, 2:].max(0)
    return np.arange(u0 + 0.25, u1, 0.5), np.array([0.35, 0.95, 1.55]), np.arange(v0 + 0.25, v1 - 0.05, 0.5)


def outdoors(p):
    """1 for every point under the open sky"""
    on = np.zeros(len(p), np.float32)
    for i, _, (u0, v0, u1, v1) in L.ROOMS:
        if i in L.OUTDOOR:
            on[(p[:, 0] > u0 - SU) & (p[:, 0] < u1 - SU) & (p[:, 2] > v0 - SV) & (p[:, 2] < v1 - SV)] = 1
    return on


def rows(d, names):
    """every point as a row of whole numbers: which part, where, looking which way"""
    ids = np.array([names.get(tuple(map(str, g)), -1 - k) for k, g in enumerate(d["groups"])])
    return np.concatenate([ids[d["g"]][:, None], np.round(d["v"] * 5000), np.round(d["n"] * 20)], 1).astype(np.int64)


class Known:
    """light that has been worked out before, for meshes of which most have stayed the same"""

    def __init__(self, d, meshes, light, again):
        old = np.load(meshes)
        self.light = dict(np.load(light))
        names = {tuple(map(str, g)): k for k, g in enumerate(old["groups"])}
        both, back = np.unique(np.concatenate([rows(old, names), rows(d, names)]), axis=0, return_inverse=True)
        back, n = back.ravel(), len(old["v"])
        where = np.full(len(both), -1)
        where[back[:n]] = np.arange(n)
        self.at = where[back[n:]]  # for every point: the same point before, or -1
        self.again, self.sheet, k = again, {}, 0
        self.at[np.array([self.asked(g) for g in d["groups"]])[d["g"]]] = -1
        for q in sheets(old):
            self.sheet[self.key(old, q)], k = slice(k, k + q[4] * q[5]), k + q[4] * q[5]

    def asked(self, part):
        return str(part[1]) in self.again or f"{part[0]}/{part[1]}" in self.again

    def key(self, d, q):
        """a sheet by its part, its corner and its sides"""
        part = tuple(map(str, d["groups"][d["g"][q[0]]]))
        return (part, *np.round(np.concatenate(q[1:4]) * 1000).astype(int).tolist(), q[4], q[5])

    def of(self, d, q):
        """where the light of a sheet is in the old file, or None if it has to be worked out"""
        return None if self.asked(d["groups"][d["g"][q[0]]]) else self.sheet.get(self.key(d, q))


def bake(path, to, rays, keep=(), again=()):
    t0 = time.time()
    S = Scene(path)
    d = S.d
    known = Known(d, *keep, again) if keep else None
    fresh = known.at < 0 if known else np.ones(len(d["v"]), bool)
    room = np.array([g[0] for g in S.groups])
    # points of the furniture; those behind doors are lit with the doors away
    v = d["v"].astype(np.float64).copy()
    S.open_doors(v)
    n = d["n"]
    inner = (d["flag"] & 1) > 0
    props = room[d["g"]] == "props"
    net = sheets(d)
    balcony = np.isin(room[d["g"]], L.OUTDOOR).astype(np.float32)
    P = v + n * 0.004
    day, lamp = np.zeros((len(v), 3), np.float32), np.zeros((len(v), len(L.LAMPS)), np.float32)
    if known:
        day[~fresh], lamp[~fresh] = known.light["day"][known.at[~fresh]], known.light["lamp"][known.at[~fresh]]
        print(int(fresh.sum()), "points are new", flush=True)
    plain = fresh & ~inner & ~props & (d["flat"] == 0)
    key = np.unique(np.round(np.concatenate([P[plain] * 200, n[plain] * 4], 1)).astype(np.int32), axis=0, return_index=True, return_inverse=True)
    one, back = np.flatnonzero(plain)[key[1]], key[2].ravel()
    print(len(v), "points,", int(plain.sum()), "of furniture, different ones", len(one), flush=True)
    if len(one):
        a, b = both(S, P[one], n[one], balcony[one], (), rays)
        day[plain], lamp[plain] = a[back], b[back]
    inner &= fresh
    moving = S.moving()
    key = np.unique(np.round(np.concatenate([P[inner] * 60, n[inner] * 2], 1)).astype(np.int32), axis=0, return_index=True, return_inverse=True)
    one, back = np.flatnonzero(inner)[key[1]], key[2].ravel()
    print("behind doors", len(one), flush=True)
    if len(one):
        a, b = both(S, P[one], n[one], 0 * balcony[one], moving, max(64, rays // 4))
        day[inner], lamp[inner] = a[back], b[back]
    # walls, floors, ceilings
    pts, nor, air, at = [], [], [], []
    for q, corner, u, w, nu, nv, no in net:
        x, y = np.meshgrid((np.arange(nu) + 0.5) / nu, (np.arange(nv) + 0.5) / nv)
        pts.append(corner + x.reshape(-1, 1) * u + y.reshape(-1, 1) * w + no * 0.004)
        nor.append(np.tile(no, (nu * nv, 1)))
        air.append(np.full(nu * nv, balcony[q]))
        at.append((q, nu, nv))
    pts, nor, air = np.concatenate(pts), np.concatenate(nor), np.concatenate(air)
    print("walls and floors", len(net), "sheets,", len(pts), "points", flush=True)
    lit = np.zeros(len(pts), bool)  # sheets that are known already
    a, b = np.zeros((len(pts), 3), np.float32), np.zeros((len(pts), len(L.LAMPS)), np.float32)
    k = 0
    for q in net if known else ():
        z, old = slice(k, k + q[4] * q[5]), known.of(d, q)
        if old:
            a[z], b[z], lit[z] = known.light["sheet_day"][old], known.light["sheet_lamp"][old], True
        k = z.stop
    new = np.flatnonzero(~lit)
    if len(new):
        print("   new:", len(new), flush=True)
        x, y, e = run(S, pts[new], nor[new], air[new], (), rays)
        ok, k = ~dead(x, y, e), 0
        for q, nu, nv in at:
            if lit[k]:
                k += nu * nv
                continue
            z, k = slice(k, k + nu * nv), k + nu * nv
            i = np.searchsorted(new, z.start)
            i = slice(i, i + nu * nv)
            beam = np.where(ok[i, None], e[i], smooth(e[i], ok[i], nu, nv, 0.01))
            a[z], b[z] = smooth(x[i], ok[i], nu, nv) + beam, smooth(y[i], ok[i], nu, nv, 0.8)
    # places in the middle of the rooms, for people and what they wear: light from six sides
    gx, gy, gz = air_grid()
    g = np.stack(np.meshgrid(gx, gy, gz, indexing="ij"), -1).reshape(-1, 3) - [SU, 0, SV]
    six = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    if known:
        c, e = known.light["probe_day"], known.light["probe_lamp"]
    else:
        pp, nn = np.repeat(g, 6, 0), np.tile(six, (len(g), 1))
        c, e, z = run(S, pp, nn, outdoors(pp), (), max(64, rays // 2))
        c = c + z
    np.savez_compressed(
        to,
        day=day,
        lamp=lamp,
        sheet_day=a,
        sheet_lamp=b,
        sheets=np.array(at),
        probe_day=c.reshape(-1, 6, 3),
        probe_lamp=e.reshape(-1, 6, len(L.LAMPS)),
        probe=np.array([len(gx), len(gy), len(gz)]),
        probe_at=np.array([gx[0] - SU, gy[0], gz[0] - SV]),
        lamps=np.array([q[0] for q in L.LAMPS]),
        fresh=fresh,
    )
    print(f"done in {time.time() - t0:.0f} s")


def look(path, to, eye, at, when="day", wide=960, high=600, rays=48, tan=0.62):
    from PIL import Image

    S = Scene(path)
    mesh, fn, fc = S.mesh()
    mids, us, hs, intos, sun, light, lat, lform, lcol = lights()
    e, t = np.array(eye, float), np.array(at, float)
    ahead = (t - e) / np.linalg.norm(t - e)
    right = np.cross(ahead, [0, 1.0, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, ahead)
    z = wp.zeros(1, dtype=float)
    vec = lambda q: wp.vec3(*map(float, q))
    x = wp.zeros(wide * high, dtype=wp.vec3)
    wp.launch(
        picture,
        wide * high,
        inputs=[
            mesh.id,
            vec(e),
            vec(right),
            vec(up),
            vec(ahead),
            wide,
            high,
            tan,
            fn,
            fc,
            S.kept[1],
            S.kept[0],
            z,
            mids,
            us,
            hs,
            intos,
            sun,
            light,
            lat,
            lform,
            lcol,
            float(when != "day"),
            rays,
            x,
        ],
    )
    c = x.numpy().reshape(high, wide, 3) * (1.15 if when == "day" else 0.8)
    c = c * (2.51 * c + 0.03) / (c * (2.43 * c + 0.59) + 0.14)
    Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(to)


if __name__ == "__main__":
    wp.config.quiet = True
    wp.init()
    if sys.argv[2] == "--look":
        q = [float(k) for k in sys.argv[4:10]]
        look(sys.argv[1], sys.argv[3], q[:3], q[3:6], *(sys.argv[10:11]))
    else:
        given = sys.argv[1:]
        k = given.index("--keep") if "--keep" in given else len(given)
        bake(given[0], given[1], int(given[2]) if k > 2 else 512, given[k + 1 : k + 3], given[k + 3 :])
