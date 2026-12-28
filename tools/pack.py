"""Packs meshes and light for the page: points, triangles and light in one file beside the layout's JSON.

    python tools/pack.py meshes.npz light.npz [folder]

<layout>.bin (deflate): length of the header (uint32), the header as JSON, then the arrays one after the other. Every point takes 28 bytes.
docs/format.md explains it. The surfaces are the pictures in <folder>/surface; surface.py makes new ones."""

import io
import json
import os
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

import layout as L
from materials import M

NAME = os.environ.get("LAYOUT", "flat")
SPREAD = L.SPREAD
WIDE = 10.0  # so many metres of a surface picture on both sides of zero
DAY, LAMP = 8.0, 6.0  # the brightest light that can be told apart
ART = [(0.0, 0.0, 0.75, 0.55), (0.0, 0.55, 0.35, 1.0), (0.35, 0.55, 1.0, 1.0)]  # three pictures share one: hall, bedroom, entrance
KINDS = ["plain", "glass", "mirror", "tv", "screen", "shade", "bulb", "hot", "water", "view", "thin"]
CLEAR = ("glass", "water")
NONE = 11  # the page knows twelve lamps; in homes with less than four the last one, which is never on, fills the gap


def light8(x, top):
    return np.clip(np.sqrt(np.maximum(x, 0) / top) * 255 + 0.5, 0, 255).astype(np.uint8)


def day10(x):
    q = np.clip(np.sqrt(np.maximum(x, 0) / DAY) * 1023 + 0.5, 0, 1023).astype(np.uint32)
    return q[..., 0] | q[..., 1] << 10 | q[..., 2] << 20 | np.uint32(3) << 30


def shelves(sizes, wide):
    """places for rectangles in a picture of this width, tallest first"""
    order, at = sorted(range(len(sizes)), key=lambda k: (-sizes[k][1], -sizes[k][0])), {}
    x = y = tall = 0
    for k in order:
        w, h = sizes[k]
        if x + w > wide:
            x, y, tall = 0, y + tall, 0
        at[k], x, tall = (x, y), x + w, max(tall, h)
    return at, y + tall


def slots(day, lamp, room, sheet_room, sheet_lamp):
    """the four lamps that matter most in every room"""
    out = {}
    for r in sorted(set(room)):
        e = lamp[room == r].sum(0) if (room == r).any() else 0
        e = e + sum((a.sum(0) for q, a in zip(sheet_room, sheet_lamp) if q == r), np.zeros(len(L.LAMPS)))
        out[str(r)] = [int(k) for k in np.argsort(-e)[:4]]
        out[str(r)] += [NONE] * (4 - len(out[str(r)]))
    return out


def of_four(lamps, four):
    """the columns of these four lamps"""
    return np.pad(lamps, [(0, 0)] * (lamps.ndim - 1) + [(0, NONE + 1 - lamps.shape[-1])])[..., four]


def meshes(scene, light):
    d, q = np.load(scene), np.load(light)
    at_ = q["probe_at"] if "probe_at" in q else (0.25 - L.SHIFT[0], 0.35, 0.25 - L.SHIFT[1])
    groups = [tuple(map(str, g)) for g in d["groups"]]
    names = [str(s) for s in d["materials"]]
    v, n, uv, c, f, m, g, flag = (d[k] for k in ("v", "n", "uv", "c", "f", "m", "g", "flag"))
    room = np.array([a[0] for a in groups])[g]
    # light of walls and floors: one picture for all of them, with a border round every sheet
    sheets, k, parts = q["sheets"], 0, []
    for first, nu, nv in sheets:
        parts.append((q["sheet_day"][k : k + nu * nv].reshape(nv, nu, 3), q["sheet_lamp"][k : k + nu * nv].reshape(nv, nu, -1)))
        k += nu * nv
    wide = 1024
    at, tall = shelves([(int(nu) + 2, int(nv) + 2) for _, nu, nv in sheets], wide)
    tall = (tall + 3) // 4 * 4
    of = slots(q["day"], q["lamp"], room, [room[s[0]] for s in sheets], [p[1].reshape(-1, len(L.LAMPS)) for p in parts])
    atlas_day, atlas_lamp = np.zeros((tall, wide, 3), np.float32), np.zeros((tall, wide, 4), np.float32)
    day = day10(q["day"])
    lamp = np.zeros((len(v), 4), np.uint8)
    for r, four in of.items():
        on = room == r
        lamp[on] = light8(of_four(q["lamp"][on], four), LAMP)
    flat = np.zeros(len(v), bool)
    for k, (first, nu, nv) in enumerate(sheets):
        x, y = at[k]
        a, b = (np.pad(p, ((1, 1), (1, 1), (0, 0)), mode="edge") for p in parts[k])
        atlas_day[y : y + nv + 2, x : x + nu + 2] = a
        atlas_lamp[y : y + nv + 2, x : x + nu + 2] = of_four(b, of[room[first]])
        for j, (s, t) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
            p = v[first] + (v[first + 1] - v[first]) * s + (v[first + 2] - v[first]) * t
            i = first + int(np.linalg.norm(v[first : first + 4] - p, axis=1).argmin())
            s, t = (x + 1 + s * nu) / wide, (y + 1 + t * nv) / tall
            day[i] = np.uint32(round(s * 65535)) | np.uint32(round(t * 65535)) << 16
            flat[i] = True
    # pictures that share one
    art = m == names.index("art")
    u = uv[art].astype(float)
    owner = g[art]
    for o in np.unique(owner):
        w = owner == o
        third = int(np.clip(u[w, 0].mean() * 3, 0, 2.99))
        x0, y0, x1, y1 = ART[third]
        u[w] = np.stack([x0 + (u[w, 0] * 3 - third) * (x1 - x0), y0 + u[w, 1] * (y1 - y0)], 1)
    uv = uv.astype(float).copy()
    uv[art] = u
    over = np.abs(uv).max(1) > WIDE
    if over.any():
        print("surface places too far out:", int(over.sum()), sorted({names[i] for i in m[over]}))
    # one list of points per part, clear things last
    kind = np.array([M[a]["kind"] for a in names])
    clear = np.isin(kind[m[f[:, 0]]], CLEAR)
    fg = g[f[:, 0]]
    order, tri, table, new, base = [], [], [], np.full(len(v), -1, np.int64), 0
    for k, (r, thing, part) in enumerate(groups):
        t0, t1 = f[(fg == k) & ~clear], f[(fg == k) & clear]
        t = np.concatenate([t0, t1])
        used = np.unique(t)
        assert len(used) <= 65536, (r, thing, part, len(used))
        new[used] = np.arange(len(used))
        order.append(used)
        first = sum(len(x) for x in tri)
        tri.append(new[t].astype(np.uint16))
        lo, hi = v[used].min(0), v[used].max(0)
        table.append([r, thing, part, base, first * 3, len(t0) * 3, len(t1) * 3, *[round(float(x), 3) for x in (*lo, *hi)]])
        base += len(used)
    o = np.concatenate(order)
    pos = np.zeros((len(o), 4), np.uint16)
    pos[:, :3] = np.clip((v[o] + SPREAD) / (2 * SPREAD) * 65535 + 0.5, 0, 65535)
    pos[:, 3] = m[o] | (flag[o].astype(int) & 6) << 7
    nrm = np.zeros((len(o), 4), np.int8)
    nrm[:, :3] = np.round(n[o] * 127)
    nrm[:, 3] = np.where(flat[o], 127, 0)
    col = np.zeros((len(o), 4), np.uint8)
    col[:, :3] = np.round(np.clip(c[o], 0, 1) * 255)
    col[:, 3] = np.minimum((flag[o] >> 4) * 25, 255)
    arrays = dict(
        pos=pos,
        nrm=nrm,
        uv=np.round(np.clip(uv[o], -WIDE, WIDE) / WIDE * 32767).astype(np.int16),
        col=col,
        day=day[o],
        lamp=lamp[o],
        tri=np.concatenate(tri).ravel(),
        sheet_day=day10(atlas_day),
        sheet_lamp=light8(atlas_lamp, LAMP),
        probe_day=light8(q["probe_day"], DAY),
        probe_lamp=light8(q["probe_lamp"], LAMP),
    )
    head = dict(
        groups=table,
        sheet=[wide, tall],
        slots=of,
        probe=dict(n=[int(x) for x in q["probe"]], at=[round(float(x), 3) for x in at_], step=[0.5, 0.6, 0.5]),
        lamps=[
            dict(id=a[0], at=[round(a[1] - L.SHIFT[0], 3), a[2], round(a[3] - L.SHIFT[1], 3)], colour=[round(x**2.2 * a[9], 4) for x in a[8]])
            for a in L.LAMPS
        ],
        spread=SPREAD,
        wide=WIDE,
        day=DAY,
        lamp=LAMP,
    )
    print(len(o), "points,", len(head["groups"]), "parts, light picture", wide, "x", tall)
    return head, arrays


def surfaces(used, folder):
    """the table of materials, and which picture belongs to which"""
    layers, table = {"big": [], "small": []}, []
    for name, m in M.items():
        row = dict(name=name, kind=KINDS.index(m["kind"]), size=m["size"] or 0, tint=[round(x, 4) for x in m["tint"]])
        row |= dict(rough=m["rough"], metal=m["metal"], bump=m["bump"], sheen=m["sheen"], layer=-1, big=int(m["big"]))
        if m["file"] and name in used:
            files, rise = layers["big" if m["big"] else "small"], m["file"] + "_rise.webp"
            entry = dict(file=m["file"] + ".webp", rise=rise if (folder / "surface" / rise).exists() and m["bump"] > 0 else None)
            assert (folder / "surface" / entry["file"]).exists(), f"no picture for the surface {name}: {entry['file']}"
            if entry not in files:
                files.append(entry)
            row["layer"] = files.index(entry)
        table.append(row)
    return table, layers


def tone(file):
    """the colour a picture has on the whole, 0 to 255: for a page that cannot get it"""
    p = np.asarray(Image.open(file).convert("RGB")) / 255.0
    light = np.where(p <= 0.04045, p / 12.92, ((p + 0.055) / 1.055) ** 2.4).mean((0, 1))
    return [int(round(255 * v)) for v in np.where(light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055)]


def tones(head, folder):
    files = [e["file"] for v in head["layers"].values() for e in v] + [f for v in head["pictures"].values() for f in v]
    return {f: tone(folder / "surface" / f) for f in files}


def main():
    scene, light, to = sys.argv[1], sys.argv[2], Path(sys.argv[3] if len(sys.argv) > 3 else Path(__file__).parents[1] / "home")
    head, arrays = meshes(scene, light)
    d = np.load(scene)
    names = [str(s) for s in d["materials"]]
    head["materials"], head["layers"] = surfaces({names[k] for k in np.unique(d["m"])} | {"linen"}, to)
    head["pictures"] = dict(views=["view_day.webp", "view_evening.webp"], shows=["tv_lake.webp", "tv_reef.webp"])
    head["tones"] = tones(head, to)
    where, body = [], io.BytesIO()
    for k, a in arrays.items():
        a = np.ascontiguousarray(a)
        body.write(b"\0" * (-body.tell() % 4))
        where.append(
            [
                k,
                {"uint8": "Uint8Array", "int8": "Int8Array", "uint16": "Uint16Array", "int16": "Int16Array", "uint32": "Uint32Array"}[a.dtype.name],
                body.tell(),
                a.size,
            ]
        )
        body.write(a.tobytes())
    head["arrays"] = where
    text = json.dumps(head, separators=(",", ":")).encode()
    text += b" " * (-(len(text) + 4) % 4)
    raw = len(text).to_bytes(4, "little") + text + body.getvalue()
    z = zlib.compressobj(9, zlib.DEFLATED, -15)
    packed = z.compress(raw) + z.flush()
    (to / (NAME + ".bin")).write_bytes(packed)
    print(f"{NAME}.bin {len(raw) / 1e6:.1f} MB, packed {len(packed) / 1e6:.1f} MB,", {k: len(v) for k, v in head["layers"].items()}, "surfaces")


if __name__ == "__main__":
    main()
