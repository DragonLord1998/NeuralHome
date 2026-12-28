"""python -m unittest discover python/tests     Every thing lies in the hand that holds it: it goes through no finger, thumb and fingers are at
it, and it is where it has to be, a brush at the hair and a cup at the lips. The hands are recorded, see tests/hands.py."""

import gzip
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from neuralhome import Flat, Held, Mesh  # noqa: E402
from neuralhome.held import FINGERS, grip_of  # noqa: E402

ROOT = HERE.parents[2]
DEEP, NEAR = 0.007, 0.007  # metres: so far a thing may be in the flesh, and so far from it a finger still holds it
DT = 1 / 30


def points_on(v, f, step=0.005):
    """places all over a surface"""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    long = np.maximum(np.maximum(np.linalg.norm(a - b, axis=1), np.linalg.norm(b - c, axis=1)), np.linalg.norm(c - a, axis=1))
    many, out = np.clip(np.ceil(long / step).astype(int), 1, 60), [v]
    for n in np.unique(many):
        w = many == n
        i, j = np.array([(i + 1 / 3, j + 1 / 3) for i in range(n) for j in range(n - i)]).T[..., None] / n
        out.append((a[w][:, None] + (b - a)[w][:, None] * i + (c - a)[w][:, None] * j).reshape(-1, 3))
    out = np.concatenate(out)
    return out[np.unique(np.round(out / step).astype(int), axis=0, return_index=True)[1]]


class InTheHand(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = json.loads(gzip.decompress((ROOT / "tests" / "hands.json.gz").read_bytes()))
        h = d["hands"]
        cls.flat, cls.mesh, cls.uses = Flat(ROOT / "home" / "flat.json"), Mesh(ROOT / "home" / "flat.bin"), d["uses"]
        n = len(h["parent"])
        cls.who = SimpleNamespace(
            roles={**h["roles"], **h["others"]},
            parent=[*h["parent"], -1, -1, -1, -1],
            joints=np.concatenate([h["joints"], np.zeros((4, 3))]),
            height=h["height"],
        )
        assert max(cls.who.roles.values()) == n + 3
        cls.rods = cls.bones_and_flesh(cls.who, np.array(h["skin"]), np.array(h["bones"]), np.array(h["weights"]))

    @staticmethod
    def bones_and_flesh(who, skin, bones, weights):
        """each hand as rods: (bone, way to the next one, radius, "hand" or the finger)"""
        main, out = bones[np.arange(len(bones)), weights.argmax(1)], {}
        for s in "lr":
            out[s] = []
            for f in FINGERS:
                line = [who.roles[f"{f}_{k}_{s}"] for k in (1, 2, 3)]
                at = who.joints[line]
                if f != "thumb":
                    wrist = who.roles[f"hand_{s}"]
                    out[s].append((wrist, (at[0] - who.joints[wrist]) * 0.95, 0.0115, "hand"))
                for k in range(3):
                    own = skin[main == line[k]] - at[k]
                    if k < 2:
                        way = at[k + 1] - at[k]
                    else:
                        way = (at[2] - at[1]) / np.linalg.norm(at[2] - at[1])
                        way = way * max((own @ way).max() - 0.007, 0.006)
                    u = np.clip(own @ way / (way @ way), 0, 1)
                    out[s].append((line[k], way, float(np.median(np.linalg.norm(own - u[:, None] * way, axis=1))), f))
        return out

    def shape(self, name, open_=False):
        """the surface of a thing in its own frame"""
        own = [k for k, g in enumerate(self.mesh.parts) if g[1] == name and (g[0] == "props") == (open_ or name not in self.flat.things)]
        own = [k for k in own if (self.mesh.parts[k][2] == "open") == open_]
        out = []
        for k in own:
            p = self.mesh.part(k)
            v = p["v"]
            if self.mesh.parts[k][0] != "props":
                t = self.flat.things[name]
                c, s = np.cos(t["turn"]), np.sin(t["turn"])
                v = (v - t["at"]) @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
            out.append(points_on(v, p["f"]))
        return np.concatenate(out)

    def lying(self, use, moment):
        """turns, places, what is shown and its surface, when the hand has closed"""
        held = Held(self.flat, self.who)
        turns, places = (np.array(x) for x in use["moments"][moment])
        for _ in range(2):
            t, p, shown = held.step(1.0, use["holds"], use["clip"], turns, places)
        return t, p, shown

    def gaps(self, side, turns, places, surface):
        """metres between the thing and the palm and each finger, below 0 inside of it"""
        near = surface[np.abs(surface - places[self.who.roles[f"hand_{side}"]]).max(1) < 0.25]
        out = {}
        for bone, way, radius, part in self.rods[side]:
            d, e = near - places[bone], turns[bone] @ way
            u = np.clip(d @ e / (e @ e), 0, 1)
            far = np.linalg.norm(d - u[:, None] * e, axis=1).min() - radius if len(near) else 9.0
            out[part] = min(out.get(part, 9.0), float(far))
        return out

    def test_nothing_goes_through_a_hand(self):
        poor = []
        for use in self.uses:
            grip, surface = grip_of(self.flat, use["holds"], use["clip"]), None
            self.assertIn("fingers", grip, f"nobody has said how {use['holds']} is held")
            for m in range(len(use["moments"])):
                turns, places, shown = self.lying(use, m)
                surface = self.shape(use["holds"], shown["open"]) if surface is None else surface
                M = shown["matrix"]
                for s in "lr" if grip["hand"] == "both" else grip["hand"]:
                    gaps = self.gaps(s, turns, places, surface @ M[:, :3].T + M[:, 3])
                    held = sum(g < NEAR for part, g in gaps.items() if part != "hand")
                    if min(gaps.values()) < -DEEP or held < 2 and gaps["hand"] > NEAR:
                        poor.append((use["holds"], use["clip"], m, s, {k: round(v * 1000) for k, v in gaps.items()}))
        self.assertFalse(poor, "\n".join(map(str, poor)))

    def each(self, *names):
        """(use, moment, turns, places, matrix) of everything that is held under these names"""
        for use in self.uses:
            if use["holds"] in names:
                for m in range(len(use["moments"])):
                    turns, places, shown = self.lying(use, m)
                    yield use, m, turns, places, shown["matrix"]

    def eyes(self, places):
        return (places[self.who.roles["eye_l"]] + places[self.who.roles["eye_r"]]) / 2

    def test_a_cup_comes_to_the_lips(self):
        nearest = {}
        for use, _, turns, places, M in self.each("cup_hall"):
            grip = grip_of(self.flat, "cup_hall")
            mouth = self.eyes(places) + turns[self.who.roles["head"]] @ [0, -0.063, 0.035]
            rim = M[:, :3] @ grip["rim"][:3] + M[:, 3]
            tips = float(np.degrees(np.arccos(np.clip(M[1, 1], -1, 1))))
            nearest.setdefault(use["clip"], []).append((float(np.linalg.norm(mouth - rim)), tips))
        for clip, rows in nearest.items():
            far, tips = min(rows)
            self.assertLess(far, 0.09, f"{clip}: the rim is {far:.3f} m from the mouth")
            self.assertGreater(tips, 15, clip)
            self.assertLess(max(rows)[1], 5, f"{clip}: far from the mouth nothing may run out")

    def test_what_is_read_looks_to_the_eyes(self):
        many = 0
        for use, _, turns, places, M in self.each("phone", "book_hall", "book_bed"):
            if use["holds"] != "phone" and grip_of(self.flat, use["holds"], use["clip"]).get("stays") != "reads":
                continue
            to = self.eyes(places) - M[:, 3]
            front = M[:, 2] / np.linalg.norm(M[:, 2])
            self.assertGreater(front @ to / np.linalg.norm(to), 0.8, use["clip"])
            many += 1
        self.assertGreater(many, 9)

    def test_older_movements_keep_their_grip(self):
        """whoever was recorded before a grip was changed holds the thing as before, and nobody else does"""
        found = {}
        for use in self.uses:
            grip = grip_of(self.flat, use["holds"], use["clip"])
            if "before" not in grip:
                continue
            for m in range(len(use["moments"])):
                held = Held(self.flat, self.who)
                turns, places = (np.array(x) for x in use["moments"][m])
                held.step(1.0, use["holds"], use["clip"], turns, places)
                found.setdefault(use["clip"], []).append("now" if held.grip is grip else "before")
        for clip, which in found.items():
            half = len(which) // 2
            self.assertEqual(which, ["now"] * half + ["before"] * half, clip)
        self.assertEqual(set(found), {"bed_read", "ukulele_play"})

    def test_a_brush_is_at_the_hair(self):
        for use, m, turns, places, M in self.each("brush"):
            middle = self.eyes(places) + turns[self.who.roles["head"]] @ [0, 0.02, -0.075]
            far = np.linalg.norm(M[:, :3] @ [0, -0.07, 0.04] + M[:, 3] - middle)
            self.assertTrue(0.07 < far < 0.17, f"{use['clip']} {m}: {far:.3f} m from the middle of the head")

    def test_sticks_stand_on_the_floor(self):
        for name in ("broom", "mop", "vacuum"):
            grip, lowest = grip_of(self.flat, name), self.shape(name)[:, 1].min()
            self.assertAlmostEqual(grip["foot"], lowest, delta=0.02, msg=name)
            for use, m, _, _, M in self.each(name):
                self.assertAlmostEqual(M[1, :3] @ [0, grip["foot"], 0] + M[1, 3], 0, delta=0.02, msg=f"{name} {m}")

    def test_both_hands_come_to_a_stick(self):
        """the arms keep their length, and the hands go no further than they have to"""
        r = self.who.roles
        for use, m, turns, places, _ in self.each("broom", "mop"):
            was = np.array(use["moments"][m][1])
            for s in "lr":
                a, b, c = (r[f"{k}_{s}"] for k in ("upper_arm", "forearm", "hand"))
                for i, j in ((a, b), (b, c)):
                    self.assertAlmostEqual(np.linalg.norm(places[i] - places[j]), np.linalg.norm(was[i] - was[j]), delta=0.002)
                self.assertLess(np.linalg.norm(places[c] - was[c]), 0.2, f"{use['clip']} {m} {s}")

    def test_taken_and_put_back(self):
        """a thing glides from its place into the hand and back, and nothing of the body but the fingers changes"""
        use = next(u for u in self.uses if u["holds"] == "cup_hall")
        turns, places = (np.array(x) for x in use["moments"][0])
        cup, held = self.flat.things["cup_hall"], Held(self.flat, self.who)
        places = places + np.array(cup["at"]) - places[self.who.roles["hand_r"]] + [0, 0.05, -0.1]
        way, fingers = [], set(held.fingers)
        for k in range(60):
            t, p, shown = held.step(DT, "cup_hall" if k < 30 else None, use["clip"], turns, places)
            way.append(shown and shown["matrix"][:, 3])
            changed = set(np.flatnonzero(np.abs(p - places).max(1) > 1e-9)) | set(np.flatnonzero(np.abs(t - turns).max((1, 2)) > 1e-9))
            self.assertLessEqual({int(j) for j in changed}, fingers)
        self.assertLess(np.linalg.norm(way[0] - cup["at"]), 0.02)
        self.assertIsNone(way[-1])
        way = [w for w in way if w is not None]
        self.assertLess(np.linalg.norm(way[-1] - cup["at"]), 0.02)
        self.assertLess(max(np.linalg.norm(b - a) for a, b in zip(way, way[1:])), 0.03)

    def test_somebody_without_fingers(self):
        """a hand that is one bone holds things too, it only does not close"""
        use = self.uses[0]
        plain = SimpleNamespace(**{**vars(self.who), "roles": {k: j for k, j in self.who.roles.items() if k[:-4] not in FINGERS}})
        turns, places = (np.array(x) for x in use["moments"][0])
        t, p, shown = Held(self.flat, plain).step(DT, use["holds"], use["clip"], turns, places)
        self.assertTrue(np.array_equal(t, turns) and np.array_equal(p, places) and np.isfinite(shown["matrix"]).all())


if __name__ == "__main__":
    unittest.main()
