"""Builds a home from its layout, all steps in a row:

    python tools/make.py flat [--rays 512] [--work build] [--keep]

plan.py (rooms, uses, walking grid) -> meshes.py (furniture) -> bake.py, mend.py, taken.py, even.py (light) -> pack.py (one file for the page).
The results are home/<layout>.json and home/<layout>.bin; what lies between goes into the work folder. --keep: light that was worked out
before is kept, only new points are looked at, which makes small changes quick. --again thing ...: these things or rooms in any case, for
what is new may change the light round it."""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("layout", nargs="?", default="flat")
    p.add_argument("--rays", default="512", help="for each point of light: more take longer and leave less grain")
    p.add_argument("--work", default=str(HERE.parent / "build"))
    p.add_argument("--to", default=str(HERE.parent / "home"))
    p.add_argument("--keep", action="store_true")
    p.add_argument("--again", nargs="*", default=[])
    o = p.parse_args()
    work = Path(o.work) / o.layout
    work.mkdir(parents=True, exist_ok=True)
    meshes, light, old = (str(work / f) for f in ("meshes.npz", "light.npz", "old_meshes.npz"))
    old_light = str(work / "old_light.npz")
    keep = []
    if o.keep and Path(light).exists():
        shutil.copy(meshes, old)
        shutil.copy(light, old_light)
        keep = ["--keep", old, old_light, *o.again]
    env = dict(os.environ, LAYOUT=o.layout)
    for step in (
        ["plan.py", o.to],
        ["meshes.py", meshes],
        ["bake.py", meshes, light, o.rays, *keep],
        ["mend.py", meshes, light],
        ["taken.py", meshes, light],
        ["even.py", meshes, light],
        ["pack.py", meshes, light, o.to],
    ):
        t = time.time()
        print("----", step[0], flush=True)
        subprocess.run([sys.executable, str(HERE / step[0]), *step[1:]], env=env, check=True)
        print(f"     {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
