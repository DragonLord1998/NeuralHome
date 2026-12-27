// node --test tests/water.test.mjs     The water anybody can feel: where it runs, what stands, and that Python says the same.
import assert from 'node:assert';
import { execFileSync } from 'node:child_process';
import { test } from 'node:test';
import { open, root } from './home.mjs';
import { lying } from './somebody.js';

const MOMENT = 1 / 30;

function pass(home, seconds, places) {
  for (let t = 0; t < seconds; t += MOMENT) {
    if (places !== undefined) home.person(places);
    home.step(MOMENT);
  }
}

// somebody upright at a place, both hands in front of them at another one
function standing([x, z], hands) {
  const both = (role, high, side) => ({ [`${role}_l`]: [x + side, high, z], [`${role}_r`]: [x - side, high, z] });
  return {
    ...{ hips: [x, 0.95, z], spine: [x, 1.1, z], chest: [x, 1.25, z], neck: [x, 1.45, z], head: [x, 1.55, z] },
    ...{ ...both('upper_arm', 1.4, 0.17), ...both('forearm', 1.12, 0.2), ...both('hand', 0.87, 0.2) },
    ...{ ...both('thigh', 0.9, 0.09), ...both('shin', 0.48, 0.09), ...both('foot', 0.07, 0.09), ...both('toes', 0.02, 0.09) },
    ...(hands && {
      hand_l: hands,
      hand_r: hands,
      forearm_l: [hands[0] + 0.25, hands[1] + 0.05, hands[2]],
      forearm_r: [hands[0] + 0.25, hands[1] + 0.05, hands[2]],
    }),
  };
}

test('nothing runs, nothing stands, nobody rubs', () => {
  const home = open();
  assert.deepEqual(home.water(), { streams: [], still: [], rubs: [] });
  pass(home, 1);
  assert.deepEqual(home.water(), { streams: [], still: [], rubs: [] });
  const small = open('cabin'); // a home without water
  pass(small, 1, standing([0, 0]));
  assert.deepEqual(small.water(), { streams: [], still: [], rubs: [] });
});

test('a tap runs into its basin, as warm as one likes, and ends at a hand', () => {
  const home = open(),
    tap = home.plan.water.taps.find((t) => t.thing === 'basin');
  home.use('basin', 'tap');
  pass(home, 2, null);
  let [s] = home.water().streams;
  assert.equal(home.water().streams.length, 1);
  assert.deepEqual([s.thing, s.part, s.from, s.meets, s.warmth], ['basin', 'tap', tap.at, null, tap.warmth]);
  assert.deepEqual(s.to, [tap.at[0], tap.low, tap.at[2]]);
  // what comes out arrives: thinner, because it is faster
  const flow = (r, v) => Math.PI * r * r * v * 60000,
    end = Math.sqrt(s.speed ** 2 + 2 * 9.81 * (s.from[1] - s.to[1]));
  assert.ok(Math.abs(flow(s.radius[0], s.speed) - s.flow) < 0.01 && Math.abs(flow(s.radius[1], end) - s.flow) < 0.01);

  home.warm('basin', 'tap', 12);
  const hand = [tap.at[0] + 0.05, tap.low + 0.09, tap.at[2]];
  pass(home, 0.2, standing([tap.at[0] + 0.5, tap.at[2]], hand));
  [s] = home.water().streams;
  assert.equal(s.warmth, 12);
  assert.ok(s.meets.role.startsWith('hand'), s.meets.role);
  assert.ok(s.meets.at[1] > hand[1] && s.meets.at[1] < hand[1] + 0.06);
  assert.equal(s.to[1], tap.low, 'where it would end without them stays');
  home.use('basin', 'tap');
  pass(home, 2);
  assert.deepEqual(home.water().streams, []);
});

test('the shower gets wider on its way, and meets the head first', () => {
  const home = open(),
    { shower } = home.plan.water,
    [x, y, z] = shower.at;
  home.use('bathtub', 'shower');
  pass(home, 2, standing([x, z]));
  const [s] = home.water().streams;
  assert.equal(s.part, 'shower');
  assert.ok(s.radius[0] === shower.wide && s.radius[1] > shower.wide * 1.1 && s.radius[1] < shower.wide * 1.4);
  assert.ok(s.meets.role === 'head' && s.meets.at[1] > 1.6 && s.meets.at[1] < 1.8, JSON.stringify(s.meets));
  assert.deepEqual(home.water().still, [], 'the drain is open');
  assert.ok(s.from[1] === y && s.to[1] < 0.2);
});

test('the bath rises when somebody gets in, and not by more than they are', () => {
  const home = open(),
    use = home.things.bathtub.uses.find((u) => u.lie),
    there = lying(use.seat);
  home.use('bathtub', 'tap');
  pass(home, 40, null);
  const [before] = home.water().still;
  assert.ok(before.height > 0.4 && before.floor < 0.13 && before.warmth === 38);
  const xs = before.outline.map((p) => p[0]),
    zs = before.outline.map((p) => p[1]),
    { at, half } = home.plan.water.bath;
  assert.ok(Math.abs(Math.max(...xs) - at[0] - half[1][0]) < 1e-9 && Math.abs(at[1] - Math.min(...zs) - half[1][1]) < 1e-9);

  const highest = [];
  for (let k = 0; k < 60; k++) {
    pass(home, MOMENT / 2, there);
    highest.push(home.water().still[0].height);
  }
  assert.ok(
    highest.every((h, k) => !k || Math.abs(h - highest[k - 1]) < 0.01),
    'nothing jumps',
  );
  const litres = (home.water().still[0].height - home.level) * 4 * half[1][0] * half[1][1] * 1000;
  assert.ok(litres > 15 && litres < 70, `${litres} litres`);
  pass(home, 60, there);
  assert.ok(home.water().still.length, 'it stays while somebody lies in it');
  pass(home, 1, null);
  assert.ok(Math.abs(home.water().still[0].height - home.level) < 1e-6, 'and falls when they have got out');
  pass(home, 60, null);
  assert.deepEqual(home.water().still, []);
});

test('a towel counts while it is used, and takes the water of whoever is wet', () => {
  const home = open(),
    wet = standing([home.plan.water.shower.at[0], home.plan.water.shower.at[2]]),
    hand = [1, 0, 0, 1, 0, 1, 0, 1.6, 0, 0, 1, 2];
  home.use('bathtub', 'shower');
  pass(home, 6, wet);
  home.use('bathtub', 'shower');
  home.carry('towel', hand);
  pass(home, 1, wet);
  assert.deepEqual(home.water().rubs, [], 'only carried');
  home.carry('towel', hand, true);
  pass(home, 10, wet);
  const [r] = home.water().rubs;
  assert.ok(r.thing === 'towel' && Math.abs(r.at[1] - 1.64) < 1e-9 && r.reach > 0.1);
  assert.ok(r.dry < 0.85 && r.dry > 0.7, `${r.dry}`);
  pass(home, 60, wet);
  assert.ok(home.water().rubs[0].dry > 0.55, 'one person does not soak it');
  home.carry('towel', null);
  assert.deepEqual(home.water().rubs, []);
});

test('Python says the same', () => {
  const home = open(),
    { taps, shower } = home.plan.water,
    use = home.things.bathtub.uses.find((u) => u.lie),
    basin = taps.find((t) => t.thing === 'basin').at,
    moments = [];
  // a wash, a shower, a bath and a towel, moment by moment
  const go = (seconds, places, before, towel) => {
    before?.();
    for (let t = 0; t < seconds; t += MOMENT) {
      home.person(places);
      if (towel) home.carry('towel', towel, true);
      else home.carry('towel', null);
      home.waters.step(0); // what is shown is what these taps give
      const stand = [...taps, shower].map((q) => [q.thing, q.part, home.at(q.thing, q.part)]);
      home.waters.step(MOMENT);
      moments.push({ places, stand, bathes: home.settled ? 'loop' : null, towel: towel || null, says: home.water() });
      for (const p of Object.values(home.parts)) p.at += (p.to - p.at) * 0.2;
    }
  };
  go(1, null);
  go(2, standing([basin[0] + 0.5, basin[2]], [basin[0] + 0.03, basin[1] - 0.08, basin[2]]), () => home.set('basin', 'tap', 1));
  go(2, standing([shower.at[0], shower.at[2]]), () => (home.set('basin', 'tap', 0), home.set('bathtub', 'shower', 1)));
  go(3, lying(use.seat), () => (home.set('bathtub', 'shower', 0), home.set('bathtub', 'tap', 1), home.phase('bathtub', use.do, 'loop')));
  go(2, standing([-1, -3]), () => home.phase('bathtub', use.do, 'out'), [1, 0, 0, -1, 0, 1, 0, 1.6, 0, 0, 1, -3]);
  go(30, null);
  const code = `
import json, sys
sys.path.insert(0, "python")
from neuralhome import Flat, Water
W, out = Water(Flat("home/flat.json")), []
for m in json.load(sys.stdin):
    parts = {(a, b): v for a, b, v in m["stand"]}
    W.step(0, dict(parts), m["places"], m["bathes"], m["towel"])
    W.step(1 / 30, parts, m["places"], m["bathes"], m["towel"])
    out.append(W.now())
print(json.dumps(out))`;
  const input = JSON.stringify(moments.map(({ says, ...m }) => m)),
    theirs = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['-c', code], { cwd: root, input, maxBuffer: 1e8 }));
  const same = (a, b, where) => {
    if (typeof a === 'number') return assert.ok(Math.abs(a - b) < 1e-6, `${where}: ${a} ${b}`);
    if (a === null || typeof a !== 'object') return assert.equal(a, b, where);
    assert.deepEqual(Object.keys(a).sort(), Object.keys(b ?? {}).sort(), where);
    for (const k of Object.keys(a)) same(a[k], b[k], `${where}.${k}`);
  };
  moments.forEach((m, k) => same(m.says, theirs[k], `moment ${k}`));
  const some = (what) => moments.filter((m) => m.says[what].length).length;
  assert.ok(some('streams') > 100 && some('still') > 100 && some('rubs') > 50);
});
