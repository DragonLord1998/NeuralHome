"""Points of light that lie inside of something, although the surface beside them is lit: a panel whose corners are hidden behind its
frame, a board let into another. They are looked at again nearer to the middle of their triangles, and take what is seen there.

    python mend.py scene.npz light.npz [rays]"""

import sys

import numpy as np
import warp as wp

import bake as B

FAR = (0.25, 0.5, 0.8)
CRACK = 0.02  # so little light comes through a crack


def middle(d):
    """for every point: the middle of the triangles round it"""
    f, v = d["f"], d["v"].astype(float)
    at, n = np.zeros_like(v), np.zeros(len(v))
    size = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) + 1e-9
    m = v[f].mean(1) * size[:, None]
    for k in range(3):
        np.add.at(at, f[:, k], m)
        np.add.at(n, f[:, k], size)
    return at / np.maximum(n, 1e-12)[:, None]


def mend(scene, light, rays=192):
    S = B.Scene(scene)
    d, q = S.d, dict(np.load(light))
    room = np.array([g[0] for g in S.groups])[d["g"]]
    v = d["v"].astype(np.float64).copy()
    S.open_doors(v)
    c = middle(dict(d, v=v))
    inner = (d["flag"] & 1) > 0
    moving = S.moving()
    balcony = np.isin(room, B.L.OUTDOOR).astype(np.float32)
    fresh = q.get("fresh", np.ones(len(v), bool))
    # the boards along the floor and the ceiling end inside of each other in the corners, where a little light comes through the cracks
    least = np.where(np.array([g[1] == "room" for g in S.groups])[d["g"]], CRACK, B.DEAD)
    dark = lambda: fresh & (q["day"].mean(1) + q["lamp"].sum(1) < least) & (room != "props") & (d["flat"] == 0)
    for far in FAR:
        for behind, away in ((False, ()), (True, moving)):
            no = np.flatnonzero(dark() & (inner == behind))
            if not len(no):
                continue
            p = v[no] + (c[no] - v[no]) * far + d["n"][no] * 0.004
            key = np.unique(np.round(p * 300).astype(np.int32), axis=0, return_index=True, return_inverse=True)
            one, back = key[1], key[2].ravel()
            a, b = B.both(S, p[one], d["n"][no][one], balcony[no][one], away, rays)
            q["day"][no], q["lamp"][no] = a[back], b[back]
        print("nearer to the middle by", far, "still dark", int(dark().sum()), flush=True)
    np.savez_compressed(light, **q)


if __name__ == "__main__":
    wp.config.quiet = True
    wp.init()
    mend(sys.argv[1], sys.argv[2], *(map(int, sys.argv[3:4])))
