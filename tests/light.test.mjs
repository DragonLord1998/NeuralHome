// node --test tests/light.test.mjs     The light on somebody: it is that of the place, and gets there softly.
import assert from 'node:assert';
import { test } from 'node:test';
import { perspective } from '../src/math.js';
import { open } from './home.mjs';

const MOMENT = 1 / 30,
  VIEW = perspective([0, 1.6, 1], [0, 0, -1], 1, 1.6),
  HERE = [0, 1.2, 1];

const picture = (home) => home.prepare(null, { view: VIEW, dt: MOMENT });
const values = ({ to, colour, around }) => {
  const all = [...to, ...colour, ...around];
  assert.ok(all.length === 9 && all.every(Number.isFinite), `${all}`);
  return all;
};
const apart = (a, b) => Math.max(...values(a).map((v, i) => Math.abs(v - values(b)[i])));

// a home in the evening, dark but for what is switched on later
function evening() {
  const home = open();
  home.evening(true, false);
  for (const t of home.plan.things) for (const p of t.parts) if (p.id === 'light') home.set(t.id, 'light', 0);
  for (let k = 0; k < 300; k++) picture(home);
  return home;
}

test('the first time it is there at once', () => {
  const home = evening();
  assert.ok(apart(home.lightOn(HERE, MOMENT), home.lightAt(HERE)) < 1e-9);
});

test('a lamp goes on', () => {
  const home = evening(),
    room = home.rooms[home.roomOf(HERE)];
  let last = home.lightOn(HERE, MOMENT);
  const dark = last;
  for (const l of room.lights) home.set(l, 'light', 1, { now: true });
  picture(home);
  const whole = apart(dark, home.lightAt(HERE));
  assert.ok(whole > 0.1, `${whole}`);
  for (let k = 0; k < 90; k++) {
    picture(home);
    const now = home.lightOn(HERE, MOMENT);
    assert.ok(apart(last, now) < whole * 0.25, `picture ${k}: ${apart(last, now)} of ${whole}`);
    assert.ok(Math.abs(Math.hypot(...now.to) - 1) < 1e-9);
    if (k === 2) assert.ok(apart(now, home.lightAt(HERE)) > whole * 0.3); // still on its way
    last = now;
  }
  assert.ok(apart(last, home.lightAt(HERE)) < whole * 0.02);
});

test('it takes the same time with few pictures as with many', () => {
  const [a, b] = [open(), open()],
    there = [HERE[0] + 1.5, HERE[1], HERE[2]];
  for (const home of [a, b]) home.lightOn(HERE, MOMENT);
  for (let k = 0; k < 4; k++) a.lightOn(there, 0.05);
  b.lightOn(there, 0.2);
  assert.ok(Math.max(...a.shine.colour.map((v, i) => Math.abs(v - b.shine.colour[i]))) < 1e-9);
});

test('whoever comes again does not bring the light of where they were', () => {
  const home = open(),
    there = [HERE[0] + 1.5, HERE[1], HERE[2]];
  home.person({ hips: [0, 1, 1], chest: [0, 1.3, 1], head: [0, 1.6, 1] });
  home.lightOn(HERE, MOMENT);
  assert.ok(apart(home.lightOn(there, MOMENT), home.lightAt(there)) > 0);
  home.person(null);
  assert.ok(apart(home.lightOn(there, MOMENT), home.lightAt(there)) < 1e-9);
});

const bright = (c) => c[0] * 0.3 + c[1] * 0.59 + c[2] * 0.11;
const around = (home, place) => home.sixLights(place).reduce((a, c) => a + bright(c), 0) / 6;

test('what stands on a table does not get the dark from under it', () => {
  for (const name of ['flat', 'cabin']) {
    const home = open(name);
    home.evening(true);
    for (let k = 0; k < 150; k++) picture(home);
    const tables = home.plan.things.filter((t) => ['table', 'desk', 'bed', 'sofa'].includes(t.kind));
    assert.ok(tables.length > 1);
    for (const { id, boxes } of tables) {
      const [x, y, z, , high] = boxes[0],
        on = around(home, [x, y + high / 2 + 0.05, z]),
        over = around(home, [x, y + high / 2 + 0.5, z]);
      assert.ok(on > 0.6 * over, `${name}, ${id}: ${on}, half a metre higher ${over}`);
    }
  }
});
