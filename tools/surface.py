"""Turns a photograph of a surface into the picture the page uses, and its height map into a relief.

    python tools/surface.py photo.jpg name [--height height.jpg] [--tone c9a880] [--keep 0.4] [--big] [--to home]

The photograph has to repeat without a seam (Poly Haven and ambientCG have thousands, free of any conditions). tone: the mean colour it is
brought to; keep: how much of its own differences in colour stay, 0 to 1. Then name it in materials.py: name=mat("name", size, tone=...)"""

import argparse
from pathlib import Path

import numpy as np
from PIL import Image


def toned(a, tone, keep):
    """a: colours from 0 to 1"""
    grey = np.array([0.3, 0.59, 0.11])
    mean = a.reshape(-1, 3).mean(0)
    light = (a @ grey) / (mean @ grey)
    return np.clip(np.array(tone) * (a / mean * keep + light[..., None] * (1 - keep)), 0, 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("photo")
    p.add_argument("name")
    p.add_argument("--height")
    p.add_argument("--tone")
    p.add_argument("--keep", type=float, default=0.4)
    p.add_argument("--big", action="store_true")
    p.add_argument("--to", default=str(Path(__file__).parents[1] / "home"))
    o = p.parse_args()
    size = (1024,) * 2 if o.big else (512,) * 2
    to = Path(o.to) / "surface"
    to.mkdir(parents=True, exist_ok=True)
    a = np.asarray(Image.open(o.photo).convert("RGB").resize(size, Image.LANCZOS), float) / 255
    if o.tone:
        a = toned(a, [int(o.tone[i : i + 2], 16) / 255 for i in (0, 2, 4)], o.keep)
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(to / f"{o.name}.webp", quality=84, method=6)
    if o.height:
        h = np.asarray(Image.open(o.height).convert("F").resize(size, Image.LANCZOS))
        lo, hi = np.percentile(h, [0.5, 99.5])
        h = np.clip((h - lo) / max(hi - lo, 1), 0, 1)
        Image.fromarray((h * 255).astype(np.uint8)).save(to / f"{o.name}_rise.webp", quality=80, method=6)
    print("written:", to / f"{o.name}.webp")


if __name__ == "__main__":
    main()
