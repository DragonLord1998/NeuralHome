"""What can be taken in the hand kept light off the place it lies at, and would leave a black patch there: a cushion on the head of a bed, a
coat on the wall. Every place close to such a thing gets a good part of the light it has without it.

    python taken.py scene.npz light.npz [rays]"""

import sys

import numpy as np
import warp as wp

import bake as B
from layouts.grips import GRIPS

NEAR = 0.3  # metres round the thing
PART = 0.7  # of the light without it; the rest stays as a soft shade, which one sees along its edge while it lies there


def takes():
    """the things of the layout that somebody takes in the hand"""
    held = {u.get("holds") for t in B.L.THINGS for u in t.get("uses", ())}
    named = {k.split()[0] for k in GRIPS}
    return [t["id"] for t in B.L.THINGS if t["id"] in held and named & {t["id"], t["kind"]}]


def taken(scene, light, rays=256):
    S = B.Scene(scene)
    d, q = S.d, dict(np.load(light))
    room = np.array([g[0] for g in S.groups])[d["g"]]
    v = d["v"].astype(np.float64).copy()
    S.open_doors(v)
    plain = ((d["flag"] & 1) == 0) & (d["flat"] == 0) & (room != "props")
    balcony = np.isin(room, B.L.OUTDOOR).astype(np.float32)
    nets, k = [], 0
    for net in B.sheets(d):
        nets.append((net, k))
        k += net[4] * net[5]
    for name in takes():
        away = [k for k, g in enumerate(S.groups) if g[1] == name and g[0] != "props"]
        own = np.isin(d["g"], away)
        low, high = v[own].min(0) - NEAR, v[own].max(0) + NEAR
        close = lambda p: ((p > low) & (p < high)).all(-1)
        at, brighter = np.flatnonzero(plain & ~own & close(v)), 0
        if len(at):
            p, n = v[at] + d["n"][at] * 0.004, d["n"][at]
            one, back = np.unique(np.round(np.concatenate([p * 200, n * 4], 1)).astype(np.int32), axis=0, return_index=True, return_inverse=True)[1:]
            for old, new in zip((q["day"], q["lamp"]), B.both(S, p[one], n[one], balcony[at][one], away, rays)):
                brighter = max(brighter, float((PART * new[back.ravel()] - old[at]).max()))
                old[at] = np.maximum(old[at], PART * new[back.ravel()])
        # walls and floors: the pieces of their nets of light that are close
        pieces = []
        for (first, corner, u, w, nu, nv, no), k in nets:
            x, y = np.meshgrid((np.arange(nu) + 0.5) / nu, (np.arange(nv) + 0.5) / nv)
            p = corner + x[..., None] * u + y[..., None] * w + no * 0.004
            on = close(p)
            if on.any():
                there = tuple(slice(np.flatnonzero(on.any(a))[0], np.flatnonzero(on.any(a))[-1] + 1) for a in (1, 0))
                pieces.append((p[there], (k + np.arange(nu * nv).reshape(nv, nu))[there], no, balcony[first]))
        if pieces:
            each = lambda k: np.concatenate([np.broadcast_to(piece[k], piece[0].shape).reshape(-1, 3) for piece in pieces])
            air = np.concatenate([np.full(piece[1].size, piece[3]) for piece in pieces])
            x, y, e = B.run(S, each(0), each(2), air, away, rays)
            ok, end = ~B.dead(x, y, e), 0
            for p, where, *_ in pieces:
                z, end = slice(end, end + where.size), end + where.size
                for old, new in zip((q["sheet_day"], q["sheet_lamp"]), (x + e, y)):
                    old[where.ravel()] = np.maximum(old[where.ravel()], PART * B.smooth(new[z], ok[z], *where.shape[::-1]))
        print(name, len(at), "points, at most", round(brighter, 2), "brighter", flush=True)
    np.savez_compressed(light, **q)


if __name__ == "__main__":
    wp.config.quiet = True
    wp.init()
    taken(sys.argv[1], sys.argv[2], *(map(int, sys.argv[3:4])))
