"""Narrow bevels take the light of the faces beside them.

    python even.py scene.npz light.npz

A bevel a few millimetres wide lies half in a crack: its own light is black on one side and glaring on the other, and from a distance
its edge breaks up into dots. The eye expects it to be about as bright as its surroundings that look the same way. The top of a skirting has
only narrow faces: there a point far brighter than the others round it, because it looks into the crack behind, takes their light."""

import sys

import numpy as np
from scipy.spatial import cKDTree

import layout as L

NARROW = 0.008  # metres: a face lower than this is a bevel
ROUND = 0.045  # how far to look for faces to take the light from
DARK = 0.004
CLOSE = 0.015  # so near is `round it`


def glare(v, n, light, points):
    """points more than four times as bright as the middle one of those round them that look the same way take its light"""
    d, j = cKDTree(v[points]).query(v[points], k=min(16, len(points)), distance_upper_bound=CLOSE)
    ok = np.isfinite(d)
    j = np.where(ok, j, 0)
    ok &= (n[points][:, None] * n[points][j]).sum(-1) > 0.6
    all_ = np.where(ok, light[points].sum(1)[j], np.inf)
    middle = np.argsort(all_, 1)[np.arange(len(points)), (ok.sum(1) - 1) // 2]
    calm = light[points][j[np.arange(len(points)), middle]]
    bad = (ok.sum(1) > 2) & (light[points].sum(1) > 4 * np.maximum(calm.sum(1), 0.02))
    light[points[bad]] = calm[bad]
    return int(bad.sum())


def open_doors(light, g, groups):
    """the inside of a cupboard door is dark while it is shut, but it is seen when it stands open: then it gets most of what its outside gets"""
    hinges, n = {(t["id"], p["id"]) for t in L.THINGS if t["kind"] != "window" for p in t["parts"] if p["kind"] == "hinge"}, 0
    for k, (_, thing, part) in enumerate(groups):
        on = np.flatnonzero(g == k)
        lit = on[light[on].sum(1) > DARK]
        if (thing, part) in hinges and len(lit):
            most = 0.6 * np.percentile(light[lit], 70, axis=0)
            n += int((light[on].sum(1) < most.sum()).sum())
            light[on] = np.maximum(light[on], most)
    return n


def main(scene, file):
    s, q = np.load(scene), np.load(file)
    v, n, f, g, flat = s["v"], s["n"], s["f"], s["g"], s["flat"]
    e = v[f] - v[np.roll(f, 1, 1)]
    long = np.linalg.norm(e, axis=2).max(1)
    high = np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1) / np.maximum(long, 1e-9)
    size = np.zeros(len(v))
    for k in range(3):
        np.maximum.at(size, f[:, k], high)
    used = np.zeros(len(v), bool)
    used[f.ravel()] = True
    thin = used & (size < NARROW)
    wide = used & (size >= NARROW) & (flat == 0)
    light = np.concatenate([q["day"], q["lamp"]], 1).astype(np.float64)
    lit = light.sum(1) > DARK
    new, done, glaring = light.copy(), 0, 0
    for k in np.unique(g):
        a, b = np.nonzero(thin & (g == k))[0], np.nonzero(wide & (g == k))[0]
        if not len(a) or not len(b):
            continue
        d, j = cKDTree(v[b]).query(v[a], k=min(12, len(b)), distance_upper_bound=ROUND)
        d, j = d.reshape(len(a), -1), j.reshape(len(a), -1)
        ok = np.isfinite(d)
        j = np.where(ok, j, 0)
        same = (n[a][:, None] * n[b][j]).sum(-1)
        ok &= lit[b][j]  # not from faces that lie hidden inside of something
        w = np.exp(-((d / 0.018) ** 2), where=ok, out=np.zeros_like(d)) * np.maximum(same, 0) ** 2 * ok
        all_ = w.sum(1)
        good = all_ > 1e-3
        new[a[good]] = (light[b][j[good]] * w[good][..., None]).sum(1) / all_[good][:, None]
        done += int(good.sum())
        if s["groups"][k][1] == "room" and not good.all():
            glaring += glare(v, n, new, a[~good])
    done += open_doors(new, g, [tuple(map(str, k)) for k in s["groups"]])
    out = {k: q[k] for k in q.files}
    fresh = out.pop("fresh", np.ones(len(v), bool))  # what was kept from before has been through this already
    new[~fresh] = light[~fresh]
    d = q["day"].shape[1]
    print(
        f"{int(thin.sum())} points on narrow faces, {done} take the light beside them, changed by {np.abs(new[:, :d] - light[:, :d]).mean(1)[thin].mean():.3f} on average; {glaring} no longer glare"
    )
    out["day"], out["lamp"] = new[:, :d].astype(np.float32), new[:, d:].astype(np.float32)
    np.savez_compressed(file, **out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
