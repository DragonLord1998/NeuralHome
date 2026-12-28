"""Writes down how the hands stand while something is held: tests/hands.json.gz. The Python tests put every thing into these hands and look
whether it lies there, or goes through a finger. Only needed again when a use gets another movement, or a movement changes. Where a grip has
a `before`, the hands of the older movement stay in the file as well.

The hands are those of Sam, the example character of NeuralCharacterEngine, and the movements are those of NeuralMotion; both are CC0 and
have to lie beside this repo:

    python tests/hands.py"""

import gzip
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "python"), str(ROOT.parent / "NeuralCharacterEngine")]
import nce  # noqa: E402
from neuralhome import Flat  # noqa: E402
from neuralhome.held import grip_of  # noqa: E402

MOVES = ROOT.parent / "NeuralMotion" / "motions"
SEEN = 5  # moments of each movement
ARMS = ("upper_arm_l", "forearm_l", "upper_arm_r", "forearm_r")  # joints without their skin


def own_hands(c):
    """the bones of arms and hands, and the skin of the hands, in the common pose"""
    hands = [c.roles["hand_l"], c.roles["hand_r"]]
    own = [j for j in range(len(c.parent)) if j in hands or hangs(c, j, hands)]
    bones = sorted([*own, *(c.roles[r] for r in ARMS)])  # a parent comes before its children
    roles = {r: bones.index(j) for r, j in c.roles.items() if j in bones}
    points = np.flatnonzero(np.isin(c.main(), own))
    faces = c.faces[np.isin(c.faces, points).all(1)]
    points = np.unique(faces)
    # what hangs a little on the forearm goes along with the hand here
    side = np.where(c.points[points, 0] > 0, roles["hand_l"], roles["hand_r"])
    on = np.array([[bones.index(j) if j in own else -1 for j in row] for row in c.bones[points]])
    on = np.where(on < 0, side[:, None], on)
    skin = c.skin(np.tile(np.eye(3), (len(c.parent), 1, 1)), c.joints)[points]
    return bones, dict(
        height=round(float(c.height), 4),
        roles=roles,
        parent=[next((bones.index(p) for p in above(c, j) if p in bones), -1) for j in bones],
        joints=np.round(c.joints[bones], 4).tolist(),
        skin=np.round(skin, 4).tolist(),
        bones=on.tolist(),
        weights=np.round(c.weights[points], 3).tolist(),
        faces=np.searchsorted(points, faces).tolist(),
    )


def above(c, j):
    """the bones this one hangs on, the nearest first"""
    while c.parent[j] >= 0:
        j = c.parent[j]
        yield j


def hangs(c, j, on):
    return any(p in on for p in above(c, j))


def main(who="sam", to=Path(__file__).with_name("hands.json.gz")):
    c = nce.load(nce.example(who))
    bones, hands = own_hands(c)
    others = [c.roles[r] for r in ("head", "hips", "eye_l", "eye_r")]
    uses, seen, flat = [], set(), Flat(ROOT / "home" / "flat.json")
    before = json.loads(gzip.decompress(Path(to).read_bytes()))["uses"] if Path(to).is_file() else []
    for use in flat.uses:
        what = use.get("holds"), use["clip"]
        file = MOVES / f"{use['clip']}.motion.json"
        if what[0] in (None, "blanket") or what in seen or not file.is_file():  # the blanket of a bed moves by itself
            continue
        seen.add(what)
        m = nce.Motion.load(file)
        a, b = (k / m.fps for k in m.parts.get("loop", (0, m.seconds * m.fps)))
        if m.about.get("touch"):
            a, b = m.about["touch"][0]["start"], m.about["touch"][0]["end"]
        moments = []
        for t in a + (np.arange(SEEN) + 0.5) / SEEN * (b - a):
            turns, hips = m.on(c, t)
            places = c.places(turns, hips)
            j = bones + others
            moments.append([np.round(turns[j], 4).tolist(), np.round(places[j], 4).tolist()])
        uses.append(dict(holds=what[0], clip=what[1], moments=moments))
        old = [u for u in before if (u["holds"], u["clip"]) == what and "before" in grip_of(flat, *what)]
        if old and old[-1]["moments"] != moments:
            uses.append(old[-1])
    n = len(bones)
    hands["others"] = dict(head=n, hips=n + 1, eye_l=n + 2, eye_r=n + 3)
    with gzip.GzipFile(to, "w", mtime=0) as f:
        f.write(json.dumps(dict(hands=hands, uses=uses), separators=(",", ":")).encode())
    print(len(uses), "uses,", len(hands["skin"]), "points,", Path(to).stat().st_size, "bytes")


if __name__ == "__main__":
    main(*sys.argv[1:])
