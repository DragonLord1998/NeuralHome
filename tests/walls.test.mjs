// node --test tests/walls.test.mjs     The walls themselves, as they are in the files of the homes
import assert from 'node:assert';
import { test } from 'node:test';
import { cross, sub } from '../src/math.js';
import { open } from './home.mjs';

// the triangles of these parts: three corners each
function triangles(home, which) {
  const { pos, tri } = home.data,
    at = (i) => [0, 1, 2].map((a) => ((pos[4 * i + a] / 65535) * 2 - 1) * home.head.spread);
  return home.groups.filter(which).flatMap((g) => {
    const out = [];
    for (let t = g.first; t < g.first + g.count; t += 3) out.push([0, 1, 2].map((k) => at(g.base + tri[t + k])));
    return out;
  });
}

const area = (p) => Math.abs(p.reduce((s, [x, y], i) => s + x * p[(i + 1) % p.length][1] - y * p[(i + 1) % p.length][0], 0)) / 2;

// how much two flat triangles have in common: the first is cut along the sides of the second
function common(a, b) {
  const side = ([p, q], [x, y]) => (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]),
    turn = Math.sign(side([b[0], b[1]], b[2]));
  let left = a;
  for (let i = 0; i < 3 && left.length; i++) {
    const edge = [b[i], b[(i + 1) % 3]],
      d = left.map((p) => turn * side(edge, p));
    left = left.flatMap((p, k) => {
      const n = (k + 1) % left.length,
        cut = d[k] / (d[k] - d[n]),
        point = p.map((v, j) => v + (left[n][j] - v) * cut);
      return [...(d[k] >= 0 ? [p] : []), ...(d[k] * d[n] < 0 ? [point] : [])];
    });
  }
  return left.length ? area(left) : 0;
}

test('the front of the house is closed but for its windows and doors', () => {
  const home = open(),
    front = triangles(home, (g) => g.part === 'front'),
    at = front[0][0][2],
    holes = home.plan.openings.filter((o) => o.along === 'x' && Math.abs(o.at[1] + o.thick / 2 - at) < 0.01),
    [from, to] = home.plan.rooms.filter((r) => !r.outdoor).reduce(([a, b], { box }) => [Math.min(a, box[0]), Math.max(b, box[2])], [9, -9]);
  assert.ok(holes.length > 1);
  for (let x = from - 0.2; x < to + 0.2; x += 0.093)
    for (let y = 0.03; y < home.plan.ceiling; y += 0.071) {
      const point = [x, y],
        hole = holes.some((o) => Math.abs(x - o.at[0]) < o.wide / 2 && y > o.sill && y < o.top),
        there = front.some((t) => {
          const s = t.map((p, i) => (t[(i + 1) % 3][0] - p[0]) * (point[1] - p[1]) - (t[(i + 1) % 3][1] - p[1]) * (point[0] - p[0]));
          return s.every((v) => v >= -1e-6) || s.every((v) => v <= 1e-6);
        });
      assert.equal(there, !hole, `${x.toFixed(2)} ${y.toFixed(2)}`);
    }
});

test('as a model the home is open towards the eye: its front is left out', () => {
  const home = open(),
    front = home.groups.find((g) => g.part === 'front');
  home.outside = [0, 1, 0];
  assert.equal(home.shown(front, { eye: [0, 6, 12] }), false);
});

// pairs of triangles that look the same way in one plane and have more than `least` square metres in common. Such surfaces flicker: which of the
// two is nearer changes from point to point of the picture
function inOnePlane(triangles, least) {
  const planes = new Map(),
    twice = [];
  for (const t of triangles) {
    const n = cross(sub(t[1], t[0]), sub(t[2], t[0])),
      size = Math.hypot(...n),
      axis = n.findIndex((v) => Math.abs(v) > 0.9999 * size);
    if (size < 1e-4 || axis < 0) continue;
    const key = `${axis}${n[axis] > 0}`,
      flat = t.map((p) => p.filter((_, k) => k !== axis));
    planes.set(key, [...(planes.get(key) || []), { flat, far: t[0][axis] }]);
  }
  for (const [key, list] of planes) {
    list.sort((a, b) => a.far - b.far);
    list.forEach((a, i) => {
      for (let j = i + 1; j < list.length && list[j].far - a.far < 5e-4; j++) {
        const both = common(a.flat, list[j].flat);
        if (both > least) twice.push(`${(both * 1e4).toFixed(1)} cm² along ${key} at ${a.far.toFixed(3)} near ${a.flat[0].map((v) => v.toFixed(2))}`);
      }
    });
  }
  return twice;
}

// only the strips under the ceiling cross in the corners, 1 cm² in the same colour
test('no two walls lie in one plane', () => {
  for (const name of ['flat', 'cabin', 'studio'])
    assert.deepEqual(
      inOnePlane(
        triangles(open(name), (g) => g.thing === 'room'),
        2e-4,
      ),
      [],
      name,
    );
});

// the end of a worktop and the cupboard behind it, the bottom of a wall cupboard; only two edges of stone, 1 mm wide, are left
test('nor do two boards of the kitchen', () => {
  const home = open();
  for (const name of ['worktop_n', 'worktop_e', 'cupboards'])
    assert.deepEqual(
      inOnePlane(
        triangles(home, (g) => g.thing === name && !g.part),
        15e-4,
      ),
      [],
      name,
    );
});
