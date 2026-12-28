"""Writes down how much room somebody needs at the dining table: tests/sitting.json. The Python tests look whether the chairs of the plan leave
that much. Only needed again when the chairs, the example characters or the movements change.

The people are Sam and Alex, the example characters of NeuralCharacterEngine (Sam: CC0, Alex: CC BY 4.0 by DragonLord1998), and the movements
are those of NeuralMotion (CC0), as they are and made to measure for the place at the table. Both repos have to lie beside this one:

    python tests/sitting.py"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "python"), str(ROOT.parent / "NeuralCharacterEngine"), str(ROOT.parent / "NeuralMotion")]
import nce  # noqa: E402
import neuralmotion  # noqa: E402
from neuralhome import Flat, needs  # noqa: E402

BACK, TOP = (0.51, 0.81), (0.70, 0.74)  # heights of a back rest, and of the top of the table
SEEN = 15  # moments of each movement
ARMS = ("upper_arm", "forearm", "hand", "shoulder")


def room(c, m, seat):
    """metres behind the lowest point of the hips that somebody needs at a back rest, and metres ahead of it that the trunk needs at a table"""
    arms = {c.roles[r] for r in c.roles if r.startswith(ARMS)}
    of = [any(k in arms for k in (j, *above(c, j))) for j in range(len(c.parent))]
    skin = ~np.array(of)[c.main()]
    legs = np.isin(c.main(), [c.roles[r] for r in ("thigh_l", "thigh_r", "shin_l", "shin_r")])
    a, b = (k / m.fps for k in m.parts["loop"])
    behind, ahead = [], []
    for t in np.linspace(a, b, SEEN):
        turns, hips = m.on(c, t)
        p = c.skin(turns, c.places(turns, hips))
        at = lambda who, lo, hi: p[who & (p[:, 1] > lo) & (p[:, 1] < hi), 2] - seat
        behind.append(-at(skin, *BACK).min())
        ahead.append(at(skin & ~legs, *TOP).max())
    return dict(behind=round(float(max(behind)), 3), ahead=round(float(max(ahead)), 3))


def above(c, j):
    while c.parent[j] >= 0:
        j = c.parent[j]
        yield j


def main(to=Path(__file__).with_name("sitting.json")):
    flat, out = Flat(ROOT / "home" / "flat.json"), {}
    for who in ("sam", "alex"):
        c = nce.load(nce.example(who))
        for u in flat.uses:
            if u["thing"] != "chair_nw":  # the four places are alike
                continue
            wish = dict(dict(needs(u))["main"])
            clip = wish.pop("clip")
            for how, m in (("ready", neuralmotion.get(clip)), ("made", neuralmotion.get(clip, c, **wish))):
                seat = wish["seat"] if how == "made" else m.about["seat"]
                out.setdefault(who, {}).setdefault(clip, {})[how] = room(c, m, seat[2])
                print(who, clip, how, out[who][clip][how], flush=True)
    to.write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
