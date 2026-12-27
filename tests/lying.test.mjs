// node --test tests/lying.test.mjs     Somebody lies down: a page only says who is there and what they do; the blanket opens and covers them,
// and a cushion comes under the head. Without a browser: the home has everything but its drawing.
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { inflateRawSync } from 'node:zlib';
import { Home } from '../src/home.js';
import { perspective } from '../src/math.js';
import { lying } from './somebody.js';

const root = fileURLToPath(new URL('..', import.meta.url)),
  MOMENT = 1 / 30;

function open(name = 'flat') {
  const plan = JSON.parse(readFileSync(`${root}home/${name}.json`)),
    file = inflateRawSync(readFileSync(`${root}home/${plan.mesh}`)),
    raw = file.buffer.slice(file.byteOffset, file.byteOffset + file.length),
    long = new DataView(raw).getUint32(0, true),
    head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, long))),
    types = { Uint8Array, Int8Array, Uint16Array, Int16Array, Uint32Array },
    data = Object.fromEntries(head.arrays.map(([k, type, at, n]) => [k, new types[type](raw, 4 + long + at, n)]));
  return new Home(plan, head, data, { ready() {}, shade() {}, destroy() {} });
}

const elsewhere = lying([1, 0.9, 1, 0]);

// time passes as in a page: who is there, then a picture
function pass(home, seconds, places) {
  const view = perspective([-3, 1.5, 1], [-1, 0, 0], 0.4, 1.5);
  for (let t = 0; t < seconds; t += MOMENT) {
    home.person(places);
    home.prepare(null, { dt: MOMENT, view });
  }
}

test('the blanket of a wide bed opens to the side, covers somebody, and leaves their arms on top', () => {
  const home = open(),
    use = home.things.bed.uses.find((u) => u.do === 'lie'),
    b = home.blankets.find((q) => q.id === 'bed'),
    points = () => Array.from({ length: b.p.length / 3 }, (_, k) => b.p.slice(3 * k, 3 * k + 3)),
    side = Math.sign(b.own(use.seat)[0]),
    // how much higher than this joint the blanket is there
    over = (p) => {
      const [x, y, z] = b.own(p);
      return Math.max(...points().map((q) => (Math.hypot(q[0] - x, q[2] - z) < 0.06 ? q[1] : -1))) - y;
    };
  pass(home, 0.5, lying(use.seat, 0.45)); // still above it
  home.phase('bed', 'lie', 'in');
  pass(home, 3, lying(use.seat, 0.45));
  const heights = points().map((q) => q[1]);
  assert.ok(
    points().every((q) => q[0] * side < 0.12),
    'the near half of the bed is free',
  );
  assert.ok(Math.max(...heights) < b.top + 0.16, 'and it lies flat');

  const there = lying(use.seat);
  home.phase('bed', 'lie', 'loop');
  pass(home, 6, there);
  for (const role of ['hips', 'thigh_l', 'thigh_r', 'shin_l', 'shin_r', 'foot_l', 'foot_r'])
    assert.ok(over(there[role]) > 0.03, `${role} is covered`);
  for (const role of ['hand_l', 'hand_r']) assert.ok(over(there[role]) < 0.01, `${role} lies on it`);
  assert.ok(Math.min(...points().map((q) => q[2])) > b.own(there.neck)[2] + 0.05, 'head and shoulders are free');

  home.phase('bed', 'lie', 'out');
  pass(home, 1.25, there);
  assert.ok(
    points().every((q) => q[0] * side < 0.2),
    'it opens again before the legs move',
  );
});

test('on a narrow bed one lies on the blanket', () => {
  const home = open(),
    use = home.things.bed_study.uses.find((u) => u.do === 'lie'),
    b = home.blankets.find((q) => q.id === 'bed_study');
  pass(home, 1, lying(use.seat, 0.45));
  const made = b.p.slice();
  home.phase('bed_study', 'lie', 'in');
  pass(home, 2, lying(use.seat, 0.2));
  home.phase('bed_study', 'lie', 'loop');
  pass(home, 3, lying(use.seat));
  assert.ok(Math.max(...b.p.map((v, i) => Math.abs(v - made[i]))) < 0.05, 'it stays as it was');
});

test('without anybody a blanket folds back over the foot of the bed', () => {
  const home = open(),
    b = home.blankets.find((q) => q.id === 'bed'),
    upper = () => Math.min(...Array.from({ length: b.p.length / 3 }, (_, k) => b.p[3 * k + 2]));
  const made = upper(),
    view = perspective([-3, 1.5, 1], [-1, 0, 0], 0.4, 1.5);
  home.use('bed', 'blanket');
  for (let t = 0; t < 4; t += MOMENT) home.prepare(null, { dt: MOMENT, view });
  assert.ok(upper() > made + 0.4);
});

test('a loose cushion comes under the head of somebody who lies on the sofa, and hair can lie on it', () => {
  const home = open(),
    use = home.things.sofa.uses.find((u) => u.do === 'lie'),
    there = lying(use.seat),
    changes = [];
  home.on('surfaces', () => changes.push([...home.carried.keys()]));
  const before = home.surfaces.length;
  pass(home, 1, elsewhere);
  home.phase('sofa', 'lie', 'in');
  pass(home, 2, there);
  assert.equal(home.carried.size, 1);
  const [[name]] = home.carried,
    { at, size, turn } = home.things[name],
    // the matrix is for points in the room, where the cushion stands in the plan
    place = ([x, y, z]) => {
      const p = [at[0] + x * Math.cos(turn) + z * Math.sin(turn), at[1] + y, at[2] - x * Math.sin(turn) + z * Math.cos(turn), 1],
        m = home.carried.get(name);
      return [0, 1, 2].map((i) => m[4 * i] * p[0] + m[4 * i + 1] * p[1] + m[4 * i + 2] * p[2] + m[4 * i + 3]);
    },
    middle = place([0, size[1] / 2, 0]),
    top = place([0, size[1] / 2, size[2] / 2])[1];
  assert.ok(Math.hypot(middle[0] - there.head[0], middle[2] - there.head[2]) < 0.02, 'it lies under the head');
  assert.ok(top < there.head[1] + 0.02 && top > use.seat[1]);
  const [x, y, z, , high] = home.surfaces.at(-1);
  assert.equal(home.surfaces.length, before + 3);
  assert.ok(Math.hypot(x - middle[0], y - middle[1], z - middle[2]) < 0.01 && Math.abs(y + high / 2 - top) < 0.01);

  home.phase('sofa', 'lie', 'out');
  pass(home, 2, there);
  assert.equal(home.carried.size, 1, 'it stays while somebody lies on it');
  pass(home, 2, elsewhere);
  assert.equal(home.carried.size, 0, 'and stands in its place again afterwards');
  assert.equal(home.surfaces.length, before);
  assert.equal(changes.length, 2);
});

test('a cushion that somebody carries is left to them, and nobody lies any more who has gone', () => {
  const home = open(),
    use = home.things.sofa.uses.find((u) => u.do === 'lie'),
    there = lying(use.seat);
  home.person(there);
  home.phase('sofa', 'lie', 'loop');
  pass(home, 1, there);
  const [[name]] = home.carried,
    hand = [1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0];
  home.carry(name, hand);
  const held = home.carried.get(name);
  pass(home, 1, there);
  assert.deepEqual(home.carried.get(name), held);
  home.carry(name, null);
  pass(home, 1, there); // it is laid down again
  assert.equal(home.carried.size, 1);
  pass(home, 2, null);
  assert.equal(home.carried.size, 0);
  pass(home, 2, there);
  assert.equal(home.carried.size, 0);
});

test('what hair lies on is as high as the cloth that is drawn', () => {
  const home = open(),
    boxes = home.plan.things.flatMap((t) => t.boxes || []);
  assert.ok(home.surfaces.length > boxes.length);
  const tops = home.surfaces.filter((b) => b[1] > 0.5 && b[1] < 0.75 && Math.hypot(b[0] + 5.8, b[2] - 1.32) < 0.3).map((b) => b[1] + b[4] / 2);
  assert.ok(Math.max(...tops) > 0.64 && Math.max(...tops) < 0.7, `the pillow of the large bed: ${tops}`);
});
