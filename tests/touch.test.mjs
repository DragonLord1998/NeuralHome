// node --test tests/touch.test.mjs     What a body can touch: walls, how far a seat gives way, and the size of what is in the hands
import assert from 'node:assert';
import { test } from 'node:test';
import { inBox } from '../src/math.js';
import { open } from './home.mjs';
import { lying } from './somebody.js';

const near = (a, b, far, what) => assert.ok(Math.abs(a - b) < far, `${what}: ${a} instead of ${b}`);

test('walls have the form of surfaces and stand round every room', () => {
  for (const name of ['flat', 'cabin', 'studio']) {
    const home = open(name),
      { walls } = home,
      { rooms, openings } = home.plan,
      inside = (p) => walls.some((w) => inBox(w, p));
    assert.ok(walls.every((w) => w.length === 7 && w.every(Number.isFinite)));
    for (const { box, outdoor } of rooms.filter((r) => !r.outdoor)) {
      const [x0, z0, x1, z1] = box;
      assert.ok(!inside([(x0 + x1) / 2, 1, (z0 + z1) / 2]), 'nobody stands in a wall');
      // 2 cm behind each side of the room there is a wall, or a door or window
      for (let u = 0.02; u < 1; u += 0.04)
        for (const [x, z] of [
          [x0 + (x1 - x0) * u, z0 - 0.02],
          [x0 + (x1 - x0) * u, z1 + 0.02],
          [x0 - 0.02, z0 + (z1 - z0) * u],
          [x1 + 0.02, z0 + (z1 - z0) * u],
        ]) {
          const hole = openings.some(
            (o) =>
              Math.abs((o.along === 'x' ? x : z) - o.at[o.along === 'x' ? 0 : 1]) < o.wide / 2 + 0.08 &&
              Math.abs((o.along === 'x' ? z : x) - o.at[o.along === 'x' ? 1 : 0]) < 0.3,
          );
          assert.ok(hole || outdoor || inside([x, 1, z]), `${name}: no wall at ${x.toFixed(2)} ${z.toFixed(2)}`);
        }
    }
  }
});

test('a mattress, a sofa and an armchair give way under somebody, a table does not', () => {
  const home = open(),
    { surfaces, softness } = home,
    of = (id) => softness[surfaces.findIndex((b) => b.every((v, i) => i === 1 || i === 4 || v === home.things[id].boxes[0][i]))];
  assert.equal(softness.length, surfaces.length);
  near(of('bed'), 1, 0.03, 'bed');
  near(of('armchair'), 0.5, 0.03, 'armchair');
  near(of('sofa'), 0.5, 0.03, 'sofa');
  for (const id of ['dining_table', 'coffee_table', 'desk_chair', 'worktop_n']) assert.equal(of(id), 0, id);

  const use = home.things.bed.uses.find((u) => u.lie),
    [x, y, z] = use.seat;
  assert.equal(home.dent([x, y, z]), 0, 'nobody is there');
  home.person(lying(use.seat));
  const below = home.dent([x, y, z]);
  assert.ok(below > 0.02 && below <= 0.16, `${below} m under the hips`);
  assert.equal(home.dent([x, y, z + 3]), 0, 'far away');
  assert.ok(home.dent([x, y - 0.3, z]) < below, 'less where it is lower anyway');
});

test('what is in the hands comes with its size', () => {
  const home = open(),
    at = [1, 0, 0, 2, 0, 1, 0, 1, 0, 0, 1, 3];
  assert.deepEqual(home.inHands, []);
  home.carry('box', at);
  home.carry('kettle', at);
  const [box, kettle] = home.inHands;
  assert.equal(box.name, 'box');
  assert.deepEqual(box.matrix, at);
  assert.ok(
    box.box.slice(3).every((v) => v > 0.2 && v < 0.4),
    box.box,
  );
  assert.deepEqual(kettle.box.slice(3), home.things.kettle.size);
  assert.equal(kettle.box[1], home.things.kettle.size[1] / 2, 'it stands on its foot');
  home.carry('box', null);
  assert.deepEqual(
    home.inHands.map((h) => h.name),
    ['kettle'],
  );
  home.carry('kettle', null);
  // a book is wider when it is open, and everything that can be carried has a size
  const wide = (used) => {
    home.carry('book_hall', at, used);
    return home.inHands[0].box[3];
  };
  assert.ok(wide(true) > 1.3 * wide(false));
  for (const name of home.carriable) {
    home.carry(name, at);
    assert.ok(
      home.inHands
        .find((h) => h.name === name)
        .box.slice(3)
        .every((v) => v > 0.001 && v < 1.7),
      name,
    );
  }
});

test('cushions and cloth say in the hands that they are soft, everything else that it is hard', () => {
  const at = [1, 0, 0, 2, 0, 1, 0, 1, 0, 0, 1, 3],
    SOFT = /^(cushion|pillow|blanket|towel|coat|cloth|shirt)(_|$)/;
  for (const file of ['flat', 'cabin']) {
    const home = open(file),
      held = [...home.carriable, ...home.plan.things.filter((t) => t.small).map((t) => t.id)];
    for (const name of held)
      for (const used of [false, true]) {
        home.carry(name, at, used);
        const [{ soft }] = home.inHands;
        assert.equal(soft, SOFT.test(name) ? 1 : 0, `${name} in the ${file}`);
        home.carry(name, null);
      }
    assert.ok(held.filter((name) => SOFT.test(name)).length >= 3, `${file}: ${held}`);
  }
});
