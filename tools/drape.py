"""Cloth for the furniture: a net of points falls onto boxes and comes to rest. For the duvets, the blanket, towels and coats.
Plain position based dynamics with friction; run once when the flat is built."""

import numpy as np
from numba import njit

import shapes as S


@njit(cache=True, fastmath=True)
def _settle(x, old, pin, nu, nv, du, dv, boxes, rounds, turns, runs, rounds_each, soft, thick, grab, keep):
    n = nu * nv
    pairs = []
    for j in range(nv):
        for i in range(nu):
            a = j * nu + i
            for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1), (2, 0), (0, 2)):
                k, l = i + di, j + dj
                if 0 <= k < nu and 0 <= l < nv:
                    rest = ((di * du) ** 2 + (dj * dv) ** 2) ** 0.5
                    stiff = 1.0 if di * dj == 0 and di + dj == 1 else (0.35 if di * dj != 0 else soft)
                    pairs.append((a, l * nu + k, rest, stiff))
    for run in range(runs):
        for a in range(n):
            if pin[a]:
                continue
            for c in range(3):
                v = (x[a, c] - old[a, c]) * keep
                old[a, c] = x[a, c]
                x[a, c] += v - (9.8 * 1.6e-5 if c == 1 else 0)
        for _ in range(rounds_each):
            for a, b, rest, stiff in pairs:
                d0, d1, d2 = x[b, 0] - x[a, 0], x[b, 1] - x[a, 1], x[b, 2] - x[a, 2]
                far = (d0 * d0 + d1 * d1 + d2 * d2) ** 0.5 + 1e-9
                wa, wb = 0.0 if pin[a] else 0.5, 0.0 if pin[b] else 0.5
                if wa + wb == 0:
                    continue
                g = (far - rest) / far * stiff / (wa + wb)
                x[a, 0] += d0 * g * wa
                x[a, 1] += d1 * g * wa
                x[a, 2] += d2 * g * wa
                x[b, 0] -= d0 * g * wb
                x[b, 1] -= d1 * g * wb
                x[b, 2] -= d2 * g * wb
            for a in range(n):
                if pin[a]:
                    continue
                if x[a, 1] < thick:
                    x[a, 1] = thick
                    x[a, 0] += (old[a, 0] - x[a, 0]) * grab
                    x[a, 2] += (old[a, 2] - x[a, 2]) * grab
                for b in range(len(boxes)):
                    c, s = np.cos(turns[b]), np.sin(turns[b])
                    q0, q1, q2 = x[a, 0] - boxes[b, 0], x[a, 1] - boxes[b, 1], x[a, 2] - boxes[b, 2]
                    l0, l2 = q0 * c - q2 * s, q0 * s + q2 * c
                    r = rounds[b]
                    h0, h1, h2 = boxes[b, 3] / 2 - r, boxes[b, 4] / 2 - r, boxes[b, 5] / 2 - r
                    e0, e1, e2 = abs(l0) - h0, abs(q1) - h1, abs(l2) - h2
                    if e0 > r + thick or e1 > r + thick or e2 > r + thick:
                        continue
                    m0, m1, m2 = max(e0, 0.0), max(e1, 0.0), max(e2, 0.0)
                    out = (m0 * m0 + m1 * m1 + m2 * m2) ** 0.5
                    if out > 0:
                        deep = r + thick - out
                        g0, g1, g2 = m0 / out, m1 / out, m2 / out
                    else:
                        big = max(e0, e1, e2)
                        deep = r + thick - big
                        g0, g1, g2 = 1.0 * (big == e0), 1.0 * (big == e1), 1.0 * (big == e2)
                    if deep <= 0:
                        continue
                    g0 *= 1 if l0 > 0 else -1
                    g1 *= 1 if q1 > 0 else -1
                    g2 *= 1 if l2 > 0 else -1
                    x[a, 0] += (g0 * c + g2 * s) * deep
                    x[a, 1] += g1 * deep
                    x[a, 2] += (-g0 * s + g2 * c) * deep
                    for i in range(3):
                        x[a, i] += (old[a, i] - x[a, i]) * grab
    return x


def drape(
    w, d, m, boxes, start, nu=60, pin=None, runs=900, each=8, soft=0.08, thick=0.006, grab=0.5, keep=0.985, seed=0, fold=0.004, double=0.0, cut=None
):
    """A cloth of w x d metres. start(a, b) -> places of the points for a, b from -.5 to .5; boxes: (x, y, z, w, h, d, round, turn).
    pin(a, b) -> which points are held. double: thickness of a filled cover. cut(a, b): leave out this part."""
    nv = max(3, round(nu * d / w))
    a, b = np.meshgrid(np.linspace(-0.5, 0.5, nu), np.linspace(-0.5, 0.5, nv))
    a, b = a.ravel(), b.ravel()
    x = np.asarray(start(a, b), float)
    x = x + S.noise(np.stack([a * w, b * d], 1) * 3, seed)[:, None] * fold
    held = np.zeros(len(x), bool) if pin is None else np.asarray(pin(a, b), bool)
    q = np.array(boxes, float).reshape(-1, 8)
    x = _settle(
        x, x.copy(), held, nu, nv, w / (nu - 1), d / (nv - 1), q[:, :6].copy(), q[:, 6].copy(), q[:, 7].copy(), runs, each, soft, thick, grab, keep
    )
    f = S.grid(nu, nv)
    n = S.smooth(x, f)
    if np.median(n[:, 1]) < 0:
        f, n = f[:, ::-1], -n
    uv = np.stack([a * w, b * d], 1)
    if cut is not None:
        gone = cut(a, b)
        f = f[~gone[f].any(1)]
    out = S.piece(x, n, uv, f, m)
    if double:
        up = x + n * double * (0.75 + 0.5 * S.noise(np.stack([a * w, b * d], 1) * 5, seed + 3))[:, None]
        out = S.piece(up, S.smooth(up, f), uv, f, m)
        x2 = np.concatenate([x, up])
        edge = np.concatenate(
            [np.arange(nu), nu * np.arange(1, nv) + nu - 1, (nv - 1) * nu + np.arange(nu - 1)[::-1], nu * np.arange(1, nv - 1)[::-1], [0]]
        )
        k = len(x)
        side = np.concatenate([[[p, q2, q2 + k], [p, q2 + k, p + k]] for p, q2 in zip(edge[:-1], edge[1:])])
        out += S.piece(x2, S.smooth(x2, side), np.concatenate([uv, uv]), side, m)
    return out
