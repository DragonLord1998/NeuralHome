"""Reads the mesh of a home, home/<name>.bin (docs/format.md), into numpy arrays: to look into it, or to use the flat somewhere else."""

import json
import zlib
from pathlib import Path

import numpy as np

TYPES = {"Uint8Array": np.uint8, "Int8Array": np.int8, "Uint16Array": np.uint16, "Int16Array": np.int16, "Uint32Array": np.uint32}


class Mesh:
    def __init__(self, path):
        raw = zlib.decompress(Path(path).read_bytes(), -15)
        n = int.from_bytes(raw[:4], "little")
        self.header = json.loads(raw[4 : 4 + n])
        self.arrays = {k: np.frombuffer(raw, TYPES[t], count, 4 + n + at) for k, t, at, count in self.header["arrays"]}
        self.parts = [tuple(g[:3]) for g in self.header["groups"]]  # room, thing, part

    def part(self, k):
        """One part by its number or its (room, thing, part): v places in metres, n normals, uv metres on the surface, colour (sRGB, 0 to 1),
        material (numbers into header["materials"]) for every point, and f, the triangles; the clear ones come last"""
        k = k if isinstance(k, int) else self.parts.index(tuple(k))
        _, _, _, base, first, solid, clear, *_ = self.header["groups"][k]
        f = self.arrays["tri"][first : first + solid + clear].reshape(-1, 3).astype(int)
        row = lambda name, wide: self.arrays[name].reshape(-1, wide)[base : base + int(f.max()) + 1]
        p = row("pos", 4)
        return dict(
            v=(p[:, :3] / 65535 * 2 - 1) * self.header["spread"],
            n=row("nrm", 4)[:, :3] / 127,
            uv=row("uv", 2) / 32767 * self.header["wide"],
            colour=row("col", 4)[:, :3] / 255,
            material=(p[:, 3] & 255).astype(int),
            f=f,
        )
