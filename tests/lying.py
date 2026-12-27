"""Writes down how much room a body takes that lies: tests/lying.json. The Python tests lay it into the bath, the beds and on the sofa and look
whether it goes through a wall. Only needed again when one of these movements changes.

The bodies are the example characters of NeuralCharacterEngine, the movements those of NeuralMotion; both have to lie beside this repo:

    python tests/lying.py"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "python"), str(ROOT.parent / "NeuralCharacterEngine")]
import nce  # noqa: E402

MOVES = ROOT.parent / "NeuralMotion" / "motions"
CLIPS = ("bath_lie", "bed_sleep", "bed_read", "sleep_side", "sofa_lie")
SLICE = 0.06  # metres


def room(c, m):
    """The place of the head and slices of the body from below: [height, most to the right, to the left, back, ahead], in metres from the seat,
    seen from where the person stood. All moments of the loop count"""
    a, b = (k / m.fps for k in m.parts["loop"])
    points, heads = [], []
    for t in np.linspace(a, b, 6, endpoint=False):
        turns, hips = m.on(c, t)
        places = c.places(turns, hips)
        points.append(c.skin(turns, places) - m.about["seat"])
        heads.append(places[c.roles["head"]] - m.about["seat"])
    p = np.concatenate(points)
    k = np.floor(p[:, 1] / SLICE).astype(int)
    out = []
    for i in np.unique(k):
        x, z = p[k == i][:, 0], p[k == i][:, 2]
        out.append([round(float(v), 3) for v in (i * SLICE, x.min(), x.max(), z.min(), z.max())])
    return dict(head=np.round(np.mean(heads, 0), 3).tolist(), slices=out)


if __name__ == "__main__":
    all_ = {}
    for clip in CLIPS:
        m = nce.Motion.load(MOVES / f"{clip}.motion.json")
        all_[clip] = {who: room(nce.load(nce.example(who)), m) for who in ("sam", "alex")}
    text = json.dumps(all_, separators=(",", ":")).replace('"slices"', '\n"slices"')
    Path(__file__).with_name("lying.json").write_text(text + "\n")
