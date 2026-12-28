// node --test tests/drawing.test.mjs     What saves time while drawing leaves nothing out
import assert from 'node:assert';
import { test } from 'node:test';
import { sorted } from '../src/draw.js';
import { near, personOf } from '../src/person.js';
import { CELLS } from '../src/shaders.js';
import { open } from './home.mjs';

test('ordinary things come before glass, screens and lamps, and no triangle is lost', () => {
  for (const name of ['flat', 'cabin']) {
    const { head, data } = open(name),
      { pos } = data,
      was = data.tri.slice(),
      tri = data.tri.slice(),
      ordinary = sorted(head, { pos, tri }),
      triangles = (a, from, n) => Array.from({ length: n / 3 }, (_, k) => a.slice(from + 3 * k, from + 3 * k + 3).join(' ')).sort();
    let special = 0;
    head.groups.forEach(([, , , base, from, solid, clear], k) => {
      assert.deepEqual(triangles(tri, from, solid), triangles(was, from, solid));
      assert.deepEqual(tri.slice(from + solid, from + solid + clear), was.slice(from + solid, from + solid + clear)); // clear parts stay as they are
      for (let i = 0; i < solid; i++) {
        const { kind } = head.materials[pos[(base + tri[from + i]) * 4 + 3] & 255];
        assert.equal(!!kind, i >= ordinary[k]);
        special += !!kind;
      }
    });
    assert.ok(special > 0);
  }
});

test('every place knows each ball that reaches it', () => {
  let state = 11;
  const chance = () => (state = (state * 48271) % 2147483647) / 2147483647,
    roles = ['hips', 'spine', 'chest', 'neck', 'head', 'thigh_l', 'thigh_r', 'shin_l', 'shin_r', 'foot_l', 'foot_r', 'hand_l', 'hand_r'],
    cells = new Uint32Array(CELLS ** 3 / 2);
  let found = 0;
  for (let turn = 0; turn < 40; turn++) {
    const { balls } = personOf(Object.fromEntries(roles.map((r) => [r, [chance() * 1.5 - 4, chance() * 1.7, chance() * 1.5 + 2]]))),
      box = near(balls, cells);
    for (let k = 0; k < 500; k++) {
      const p = [chance() * 5 - 6, chance() * 3 - 0.5, chance() * 5],
        at = p.map((v, i) => Math.floor((v - box[i]) * box[4 + i])),
        inside = at.every((v) => v >= 0 && v < CELLS),
        cell = at[0] + CELLS * (at[1] + CELLS * at[2]),
        bits = inside ? (cells[cell >> 1] >> (16 * (cell & 1))) & 0xffff : 0;
      balls.forEach((b, i) => {
        if (Math.hypot(p[0] - b[0], p[1] - b[1], p[2] - b[2]) >= b[3] * Math.sqrt(14)) return;
        found++;
        assert.ok(bits & (1 << i), `ball ${i} at ${p}`);
      });
    }
  }
  assert.ok(found > 500);
  near([], cells);
  assert.ok(cells.every((c) => c === 0));
});
