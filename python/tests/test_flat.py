"""python -m unittest discover python/tests     Every way through the flat, its boxes, its uses, and its mesh."""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
from neuralhome import Flat, Mesh, Track  # noqa: E402

HOME = HERE.parents[2] / "home"
PLANS = sorted(HOME.glob("*.json"))


class Plans(unittest.TestCase):
    def each(self):
        return [Flat(path) for path in PLANS]

    def test_every_way(self):
        """from every place where something is used to every other there is a way that leads through nothing"""
        for F in self.each():
            stands = list({tuple(u["stand"][:2]) for u in F.uses})
            self.assertGreater(len(stands), 3)
            for k, a in enumerate(stands):
                for b in stands[k:]:
                    way = F.way(a, b)
                    self.assertIsNotNone(way, (a, b))
                    np.testing.assert_allclose(way[[0, -1]], [a, b])
                    for p, q in zip(way[1:-2], way[2:-1]):
                        self.assertTrue(F.seen(p, q), (a, b, p, q))

    def test_a_place_to_stand_is_near_the_free_floor(self):
        for F in self.each():
            far = {f"{u['thing']} {u['do']}": float(np.hypot(*(F.near(u["stand"][:2]) - u["stand"][:2]))) for u in F.uses}
            self.assertLess(max(far.values()), 0.6, max(far, key=far.get))  # the bath is entered from its rim

    def test_boxes(self):
        """free floor is outside of every box that is lower than a head and higher than a foot"""
        for F in self.each():
            rows = F.boxes()
            self.assertEqual(rows.shape[1], 8)
            self.assertTrue((rows[:, 3:6] > 0).all())
            low = rows[(rows[:, 1] - rows[:, 4] / 2 < 1.2) & (rows[:, 1] + rows[:, 4] / 2 > 0.15)]
            z, x = np.nonzero(F.free)
            p = F.corner + (np.stack([x, z], 1) + 0.5) * F.cell
            for b in low:
                d, s, c = p - b[[0, 2]], np.sin(b[6]), np.cos(b[6])
                own = np.stack([d[:, 0] * c - d[:, 1] * s, d[:, 0] * s + d[:, 1] * c], 1)
                self.assertFalse((np.abs(own) < b[[3, 5]] / 2).all(1).any(), b)
            few = F.boxes(near=F.start[:2], reach=0.8)
            self.assertTrue(0 <= len(few) < len(rows))

    def test_tall_things_stop_somebody(self):
        """at the height of the chest there is something to bump into in the middle of every lamp and every small tree, and not only a pot"""
        F = Flat(HOME / "flat.json")
        tall = [t for t in F.things.values() if t["kind"] in ("plant", "lamp") and t["at"][1] == 0 and t["size"][1] > 1.2]
        self.assertEqual({t["id"] for t in tall}, {"plant_big", "plant_balcony", "floor_lamp"})
        for t in tall:
            there = [b for b in t["boxes"] if abs(b[1] - 1.05) < b[4] / 2 and np.hypot(b[0] - t["at"][0], b[2] - t["at"][2]) < 0.05]
            self.assertTrue(there, t["id"])
            self.assertLess(max(b[1] + b[4] / 2 for b in t["boxes"]), t["size"][1] + 0.01)

    def test_uses(self):
        for F in self.each():
            ids = {(u["thing"], u["do"]) for u in F.uses}
            self.assertEqual(len(ids), len(F.uses))
            for u in F.uses:
                self.assertTrue(u["label"] and u["clip"], u)
                for thing, part, phase, a, b, to in u.get("acts", ()):
                    self.assertIn(part, [p["id"] for p in F.things[thing]["parts"]])
                    self.assertIn(phase, ("once", "in", "loop", "out"))
                    self.assertLessEqual(a, b)

    def test_room_at_a_table(self):
        """on a chair the hips stay free of its back rest and the trunk of the edge of the table, also with a movement that was made for
        somebody else. Sam and Alex were measured by tests/sitting.py"""
        people = json.loads((HOME.parent / "tests" / "sitting.json").read_text())
        need = {k: max(m[k] for clips in people.values() for how in clips.values() for m in how.values()) for k in ("behind", "ahead")}
        for F in self.each():
            tops = [b for t in F.things.values() if t["kind"] in ("table", "desk") for b in t["boxes"] if b[1] > 0.6 and b[3] > 1]
            for u in (u for u in F.uses if u.get("seat") and F.things[u["thing"]]["kind"] == "chair"):
                x, _, z, way = u["seat"]
                ahead = lambda b: (b[0] - x) * np.sin(way) + (b[2] - z) * np.cos(way)
                for b in (b for b in F.things[u["thing"]]["boxes"] if b[1] > 0.55):  # a stool has no back rest
                    self.assertGreater(-ahead(b) - b[5] / 2, need["behind"] + 0.01, f"back rest of {u['thing']}")
                if u.get("seat0"):  # this chair stands at a table
                    edge = min(ahead(b) - b[5] / 2 for b in tops if ahead(b) > 0)
                    self.assertGreater(edge, need["ahead"], f"table before {u['thing']}")

    def test_track(self):
        for F in self.each():
            a, b = max(((F.start[:2], u["stand"][:2]) for u in F.uses), key=lambda q: np.hypot(q[0][0] - q[1][0], q[0][1] - q[1][1]))
            T, p, steps = Track(F.way(a, b)), np.array(a, float), 0
            while T.left(p) > 0.05 and steps < 2000:
                to = T.next(p) - p
                p, steps = p + to / max(np.hypot(*to), 1e-9) * 0.03, steps + 1
            self.assertLess(np.hypot(*(p - b)), 0.06)

    def test_slide_stays_on_the_free_floor(self):
        r = np.random.default_rng(3)
        for F in self.each():
            p = np.array(F.start[:2], float)
            for _ in range(400):
                p = F.slide(p, p + r.normal(size=2) * 0.4)
                self.assertTrue(F.is_free(p))


class Meshes(unittest.TestCase):
    def test_parts(self):
        for path in PLANS:
            with self.subTest(path.stem):
                F, M = Flat(path), Mesh(HOME / Flat(path).plan["mesh"])
                for k, g in enumerate(M.header["groups"]):
                    q = M.part(k)
                    np.testing.assert_allclose(q["v"].min(0), g[7:10], atol=1e-3)
                    np.testing.assert_allclose(q["v"].max(0), g[10:13], atol=1e-3)
                    self.assertLess(q["material"].max(), len(M.header["materials"]))
                    self.assertEqual(len(q["v"]), q["f"].max() + 1)
                moving = {(t["id"], p["id"]) for t in F.things.values() for p in t["parts"] if p["kind"] in ("hinge", "slide")}
                self.assertTrue(moving <= {(b, c) for _, b, c in M.parts}, moving - {(b, c) for _, b, c in M.parts})

    def test_throw(self):
        """the throw on the sofa lies on the arm and hangs down on both sides, close to it and clear of the lamp beside it"""
        F, M = Flat(HOME / "flat.json"), Mesh(HOME / "flat.bin")
        throw, sofa, lamp = (M.part(("hall", t, part))["v"] for t, part in (("blanket", "ruffle"), ("sofa", ""), ("floor_lamp", "")))
        x, y, z = throw.T
        near = sofa[(abs(sofa[:, 0] - x.mean()) < 0.2) & (sofa[:, 2] > z.min() + 0.1)]  # the arm it lies on: along x, its sides at two z
        top, outer = near[:, 1].max(), near[:, 2].max()
        self.assertTrue(0 < y.max() - top < 0.04, (y.max(), top))
        self.assertLess(z.max(), outer + 0.06)  # nowhere does it stand out into the air
        for side in (z > outer, z < near[:, 2].max() - 0.2):
            self.assertLess(y[side].min(), top - 0.15)
        self.assertGreater(np.hypot(*(lamp[:, None, [0, 2]] - throw[::9, [0, 2]]).T).min(), 0.02)
        size, at = F.things["blanket"]["size"], F.things["blanket"]["at"]  # and the plan knows how big it is
        np.testing.assert_allclose(np.ptp(throw, 0)[[2, 1, 0]], size, atol=0.03)
        np.testing.assert_allclose((throw.max(0) + throw.min(0))[[0, 2]] / 2, [at[0], at[2]], atol=0.03)


class Browser(unittest.TestCase):
    def test_list(self):
        """browser.json names what a page can load from here while it runs, and nothing that is not there"""
        root = HOME.parent
        d = json.loads((root / "browser.json").read_text(encoding="utf-8"))
        p = d["python"]["neuralhome"]
        self.assertEqual({f.name for f in (root / p["at"]).glob("*.py")}, set(p["files"]))
        for f in (*d["modules"].values(), *d["files"]["homes"]):
            self.assertTrue((root / f).is_file(), f)


if __name__ == "__main__":
    unittest.main()
