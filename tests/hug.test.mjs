// node --test tests/hug.test.mjs     A cushion in somebody's arms gives way to them, and has its own form again when it is put down
import assert from 'node:assert';
import { test } from 'node:test';
import { hugged, limbsOf } from '../src/hug.js';
import { add, dot, sub } from '../src/math.js';
import { open } from './home.mjs';
import { sitting } from './somebody.js';

const HELD = [1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 1, 0], // a cushion that stands upright in the middle of nowhere, its front to +z
  at = (p, m) => [0, 4, 8].map((i) => dot(m.slice(i, i + 3), p) + m[i + 3]);

// every point of a cushion in the hands: { p, soft, over: metres before the seam, far: how far it goes along the front }, and the front itself
function pressed(places, name = 'cushion_a') {
  const home = open(),
    limbs = limbsOf(places);
  home.carry(name, HELD);
  home.lightHeld(9);
  const h = home.hug(),
    hug = { middle: h.slice(0, 3), half: h[3], front: h.slice(4, 7), much: h[7] },
    place = home.place(home.groups.find((g) => g.thing === name));
  const points = home.pointsOf(name).map((v) => {
    const p = at(v.slice(0, 3), place);
    return { p, soft: v[6], over: dot(sub(p, hug.middle), hug.front), far: hugged(p, v[6], hug, limbs) };
  });
  return { points, hug, limbs };
}

// a forearm from the left to the right, so far before the middle of the cushion; its radius is 0.095 to 0.145 of its length of 24 cm
function across({ middle, front }, before) {
  const p = (x) => add(add(middle, front, before), [1, 0, 0], x);
  return { forearm_l: p(-0.12), hand_l: p(0.12) };
}

test('its front is where the hands are, and it is as thick as it is drawn', () => {
  for (const name of ['cushion_a', 'cushion_b', 'pillow']) {
    const { hug } = pressed(null, name);
    assert.ok(hug.front[2] > 0.5, `${name}: ${hug.front}`);
    assert.ok(Math.abs(Math.hypot(...hug.front) - 1) < 1e-6);
    assert.ok(hug.half > 0.07 && hug.half < 0.1, `${name}: ${hug.half}`);
    assert.ok(hug.much > 0.99);
  }
});

test('an arm before it lies in a dent, whose ground is right under the arm', () => {
  const { hug } = pressed(null),
    beside = ({ p, over }) =>
      sub(
        sub(p, hug.middle),
        hug.front.map((v) => v * over),
      ); // seen from the front
  for (const before of [0.1, 0.08, 0.06]) {
    const { points } = pressed(across(hug, before)),
      front = points.filter((v) => v.over > 0.01),
      under = front.filter((v) => Math.abs(beside(v)[0]) < 0.08 && Math.abs(beside(v)[1]) < 0.025);
    assert.ok(under.length > 2);
    for (const v of under) {
      const [x, ...aside] = beside(v),
        r = 0.24 * (0.145 - (0.05 * (x + 0.12)) / 0.24),
        ground = before - r + Math.hypot(...aside) ** 2 / (2 * r),
        now = v.over + v.far;
      assert.ok(
        now < Math.min(ground, v.over) + 0.002 && now > Math.min(ground, v.over) - 0.006,
        `${before}: ${v.over} goes to ${now}, the arm is at ${ground}`,
      );
    }
    // a hand's breadth beside the arm it is as it was
    assert.ok(front.filter((v) => Math.abs(beside(v)[1]) > 0.12).every((v) => Math.abs(v.far) < 0.002));
  }
});

test('its two sides never go through each other, and the seam stays closed', () => {
  const { hug } = pressed(null),
    chest = { hips: [0, -0.35, -0.12], spine: [0, -0.2, -0.12], chest: [0, 0, -0.12], neck: [0, 0.2, -0.1] };
  for (const before of [0.08, 0.05, 0.02, -0.01]) {
    const body = Object.fromEntries(Object.entries(chest).map(([k, v]) => [k, add(hug.middle, v)])),
      { points } = pressed({ ...body, ...across(hug, before) }),
      // the two sides have the same points, one behind the other
      sides = points.slice(0, points.length / 2).map((v, i) => [v, points[i + points.length / 2]]);
    for (const [a, b] of sides) {
      const [front, back] = a.over > b.over ? [a, b] : [b, a];
      if (front.soft < 0.02) assert.ok(Math.abs(front.far - back.far) < 0.004, `the seam opens by ${front.far - back.far}`);
      else assert.ok(front.over + front.far > back.over + back.far - 0.004, `${front.over + front.far} is behind ${back.over + back.far}`);
      assert.ok(Math.abs(front.far) < 0.11 && Math.abs(back.far) < 0.11);
    }
  }
});

test('an arm behind it leaves it alone, and so does one that is far before it', () => {
  const { hug } = pressed(null);
  for (const before of [-0.12, 0.2])
    assert.ok(
      pressed(across(hug, before)).points.every((v) => Math.abs(v.far) < 1e-6),
      String(before),
    );
  assert.ok(
    pressed(null).points.every((v) => v.far === 0),
    'nobody is there',
  );
});

test('it gives way gradually when it is taken, and is as before when it was put down', () => {
  const home = open(),
    use = home.things.sofa.uses.find((u) => u.holds === 'cushion_a'),
    frame = { dt: 1 / 30, view: [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, -1, -1, 0, -1.5, 0, 0], casters: [] },
    soft = (id) => home.frame.parts[home.groups.find((g) => g.thing === id).k * (home.frame.parts.length / home.groups.length) + 13],
    picture = () => (home.person(sitting(use.seat, 0.8)), home.prepare({}, frame));
  picture();
  assert.equal(home.hugs, undefined);
  home.carry('mug', HELD);
  home.carry('cushion_a', [1, 0, 0, -1.8, 0, 1, 0, 0.6, 0, 0, 1, 1]);
  picture();
  const first = home.frame.hug[7];
  assert.ok(first > 0 && first < 0.5, `${first} at once`);
  for (let i = 0; i < 60; i++) picture();
  assert.equal(home.hugs, 'cushion_a');
  assert.ok(home.frame.hug[7] > 0.95);
  assert.ok(
    home.frame.limbs.some((v) => v),
    'the arms are known',
  );
  home.carry('cushion_a', null);
  picture();
  assert.ok(home.frame.hug[7] < 0.95 && home.frame.hug[7] > 0.3, 'not all at once');
  for (let i = 0; i < 200; i++) picture();
  assert.equal(home.hugs, undefined);
  if (home.frame.show[home.groups.find((g) => g.thing === 'cushion_a').k]) assert.equal(soft('cushion_a'), 0);
});
