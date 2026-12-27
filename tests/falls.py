"""Throws somebody over 20 times, all over the flat, and writes down where the body was: tests/falls.json.gz. `node --test tests/eye.test.mjs`
plays that to the eye and looks how much of it is seen. Only needed again when the engine falls differently.

Needs NeuralCharacterEngine, installed or beside this repo:

    python tests/falls.py"""

import gzip
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "python"), str(ROOT.parent / "NeuralCharacterEngine")]
import nce  # noqa: E402
from neuralhome import Flat, Resident  # noqa: E402

ROLES = ("head", "chest", "hips", "thigh_l", "thigh_r", "shin_l", "shin_r", "foot_l", "foot_r")
HIPS = ROLES.index("hips")
MANY, EVERY, DT = 20, 3, 1 / 30  # falls; moments between two that are kept; seconds a moment


def fall(resident, bones, dice):
    """one push somewhere in the flat -> [[state, centimetres of all roles], ...], or None if nobody fell, or through a wall: the engine knows
    only the closest boxes while somebody falls, and there is nothing to see outside"""
    body, flat = resident.character, resident.flat
    places = np.argwhere(flat.space > 0.25)
    z, x = places[dice.integers(len(places))]
    x, z = flat.corner + (np.array([x, z]) + 0.5) * flat.cell
    if flat.room_of((x, z)) is None:
        return None
    resident.begin()
    body.place(float(x), float(z), float(dice.uniform(-3, 3)))
    rows, chest = [], bones[ROLES.index("chest")]

    def go(until, keep=True):
        for k in range(900):
            if keep and k % EVERY == 0:
                rows.append([body.state, np.round(100 * body.places[bones]).astype(int).ravel().tolist()])
            resident.step(DT)
            body.step(DT)
            if until(k):
                return

    go(lambda k: k > 30, keep=False)
    go(lambda k: k > 10)
    a, force = dice.uniform(0, 2 * np.pi), float(dice.choice([330, 750]))
    resident.surround()
    body.push(chest, body.places[chest], np.array([np.sin(a), 0.0, np.cos(a)]) * force)
    go(lambda k: k > 15 and body.state == "standing" and not resident.errand)
    inside = all(flat.room_of((p[3 * HIPS] / 100, p[3 * HIPS + 2] / 100)) or state != "lying" for state, p in rows)
    return rows if inside and any(state == "lying" for state, _ in rows) else None


if __name__ == "__main__":
    who = nce.load(nce.example("alex"))
    alex, dice, falls = Resident(Flat(ROOT / "home/flat.json"), nce.Engine(who), lambda wish: None), np.random.default_rng(5), []
    while len(falls) < MANY:
        falls += [rows] if (rows := fall(alex, [who.roles[r] for r in ROLES], dice)) else []
    data = json.dumps(dict(every=EVERY * DT, roles=ROLES, falls=falls), separators=(",", ":")).encode()
    to = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("falls.json.gz")
    to.write_bytes(gzip.compress(data, 9, mtime=0))
