// node --test tests/eye.test.mjs     What a visitor sees: whoever uses something, whoever walks from room to room, and whoever is thrown over.
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';
import { Eye, using } from '../src/eye.js';

const root = fileURLToPath(new URL('..', import.meta.url)),
  MOMENT = 1 / 30,
  WIDE = 1366 / 1024,
  PHONE = 390 / 844;

// as much of a home as the eye asks for
function open(name = 'flat') {
  const plan = JSON.parse(readFileSync(`${root}home/${name}.json`)),
    doors = {};
  return { plan, doors, places: null, things: Object.fromEntries(plan.things.map((t) => [t.id, t])), at: (thing) => doors[thing] || 0 };
}

// somebody who stands there, by the roles of their joints
function standing(x, z, front) {
  const p = (side, high) => [x + Math.cos(front) * side, high, z - Math.sin(front) * side];
  return {
    ...{ hips: p(0, 0.95), chest: p(0, 1.25), head: p(0, 1.55), thigh_l: p(0.09, 0.9), thigh_r: p(-0.09, 0.9) },
    ...{ shin_l: p(0.1, 0.5), shin_r: p(-0.1, 0.5), foot_l: p(0.1, 0.08), foot_r: p(-0.1, 0.08) },
  };
}

for (const [name, aspect, how] of [
  ['flat', WIDE, 'in the flat'],
  ['flat', PHONE, 'in the flat, on a phone'],
  ['cabin', WIDE, 'in the cabin'],
])
  test(`${how} it sees whoever uses something, from the same room`, () => {
    const home = open(name),
      poor = [];
    let many = 0;
    for (const t of home.plan.things) {
      for (const u of t.uses) {
        for (const turn of [0.6, 3.5]) {
          const eye = new Eye(home, aspect);
          eye.at = [u.stand[0], 0.95, u.stand[1]];
          eye.yaw = u.stand[2] + turn;
          eye.back = eye.reach(eye.away(eye), eye.far);
          const points = using(u),
            best = eye.choose(points, u.stand[2]),
            at = points[1][0],
            out = eye.away(best),
            place = at.map((v, k) => v + out[k] * eye.reach(out, best.near, 0.05, at)),
            room = eye.spaceAt(at); // less than 0: a doorway belongs to no room
          many++;
          if (eye.shows(place, points, eye.around(at)) < 0.75 || (room >= 0 && eye.spaceAt(place) !== room)) poor.push(`${t.id} ${u.do}`);
        }
      }
    }
    // the inside of a bath hides legs from everywhere
    const others = poor.filter((p) => !p.startsWith('bathtub'));
    assert.ok(others.length <= 0.01 * many, `${others.length} of ${many}: ${[...new Set(others)]}`);
  });

test('it looks at what somebody begins to do, and lets the visitor turn it away', () => {
  const home = open(),
    eye = new Eye(home, WIDE),
    use = home.things.sofa.uses.find((u) => u.do === 'sit'),
    [x, y, z, a] = use.seat;
  const wait = (seconds) => {
      for (let t = 0; t < seconds; t += MOMENT) eye.step(MOMENT);
      return eye.view(WIDE).eye;
    },
    sees = (place) => eye.shows(place, using(use), eye.around(eye.at));
  home.places = standing(...use.stand);
  eye.yaw = a + Math.PI; // from behind the sofa there is only a wall
  wait(4.5);
  eye.watch('sofa', 'sit', 'in');
  home.places = { hips: [x, y + 0.1, z], head: [x, y + 0.75, z], chest: [x, y + 0.4, z] };
  assert.ok(sees(wait(4)) > 0.7);
  const before = eye.yaw;
  eye.turn(0.2, 0);
  wait(2);
  assert.ok(Math.abs(eye.yaw - (before - 0.2)) < 1e-6, 'it stays where the visitor has turned it');
  assert.equal(home.outside, null);
  eye.leave(true);
  wait(0.1);
  assert.deepEqual(home.outside, eye.middle, 'and from outside the home is drawn as a model');
});

for (const [turning, how] of [
  [0, 'it comes along through a door'],
  [0.02, 'a finger that turns the view does not lead it out of the room'],
])
  test(how, () => {
    const home = open(),
      eye = new Eye(home, WIDE),
      path = [
        [0.5, 1.6], // from the door of the balcony through the hall into the bedroom
        [1.6, 0.2],
        [-1.6, -0.8],
        [-3.6, -0.8],
        [-4.6, -0.6],
      ],
      balcony = eye.spaceAt([1, 0, 3.3]);
    eye.at = [path[0][0], 0.95, path[0][1]];
    let apart = 0,
      longest = 0,
      outside = 0;
    const go = ([ax, az], [bx, bz], front, seconds) => {
      for (let t = 0; t < seconds; t += MOMENT) {
        const u = t / seconds;
        if (turning) eye.turn(turning, 0);
        home.places = standing(ax + (bx - ax) * u, az + (bz - az) * u, front);
        eye.step(MOMENT);
        const there = eye.spaceAt(eye.at.map((v, k) => v + eye.away(eye)[k] * eye.back)),
          here = eye.spaceAt(eye.at);
        if (there === balcony) outside++;
        apart = here >= 0 && there !== here ? apart + MOMENT : 0;
        longest = Math.max(longest, apart);
      }
    };
    if (turning) go(path[0], path[0], 0, 12); // once all the way round
    for (let k = 1; k < path.length; k++) {
      const [a, b] = [path[k - 1], path[k]];
      go(a, b, Math.atan2(b[0] - a[0], b[1] - a[1]), Math.hypot(b[0] - a[0], b[1] - a[1]) / 1.2);
    }
    go(path.at(-1), path.at(-1), 0, 6);
    assert.equal(outside, 0, 'on the balcony');
    assert.ok(turning || longest < 4, `${longest.toFixed(1)} s in another room`);
  });

// falls.py wrote down where the body is in twenty falls. The eye plays along from any side, as a visitor may stand anywhere
for (const [aspect, covered, hand, how] of [
  [1180 / 820, 0.07, false, 'in a wide picture'],
  [820 / 1180, 0.07, false, 'in an upright picture'],
  [PHONE, 0.27, false, 'on a phone with a sheet'],
  [1180 / 820, 0.07, true, 'while a finger turns the view'],
])
  test(`whoever is thrown over stays in view, from above, ${how}`, () => {
    const { every, roles, falls } = JSON.parse(gunzipSync(readFileSync(root + 'tests/falls.json.gz'))),
      LOW = ['falling', 'lying', 'getting up'],
      at = (row) => Object.fromEntries(roles.map((r, k) => [r, row[1].slice(3 * k, 3 * k + 3).map((v) => v / 100)])),
      heights = [];
    let pictures = 0,
      seen = 0;
    for (const [n, rows] of falls.entries()) {
      const home = open(),
        eye = new Eye(home, aspect);
      eye.up = eye.upTo = covered;
      home.places = at(rows[0]);
      eye.at = [...home.places.hips];
      eye.yaw = 2.4 * n;
      for (let k = 0; k < 150; k++) eye.step(MOMENT);
      let began = null, // when they began to fall, and how high the eye was then
        high = 0;
      for (let time = 0; time < every * (rows.length - 1); time += MOMENT) {
        const k = Math.floor(time / every),
          t = time / every - k,
          [a, b] = [at(rows[k]), at(rows[k + 1])],
          low = LOW.includes(rows[k][0]);
        home.places = Object.fromEntries(roles.map((r) => [r, a[r].map((v, i) => v + t * (b[r][i] - v))]));
        if (low && began === null) [began, high] = [time, eye.view(aspect).eye[1]];
        if (hand && low && time < began + 0.4) eye.turn(0.02, 0);
        eye.step(MOMENT, low);
        if (!low) continue;
        const v = eye.view(aspect),
          most = [home.places.head, home.places.chest].map((q) => [q, 1]);
        pictures++;
        // it may have been lower when it began, but goes up from there, and never down with them. Only a finger can hold it for a moment where
        // there is no room above them: in one of the falls somebody lands in a curtain
        assert.ok(
          hand || v.eye[1] > Math.min(high, 1) - 0.1,
          `fall ${n}: ${v.eye[1].toFixed(2)} m high, ${(time - began).toFixed(1)} s after it began`,
        );
        if (time > began + 0.4) heights.push(v.eye[1]);
        if (eye.shows(v.eye, most, eye.around(eye.at)) === 1 && !eye.outsideOf(v, most)) seen++;
      }
    }
    heights.sort((a, b) => a - b);
    assert.ok(seen > 0.94 * pictures, `head and chest are in view in ${((100 * seen) / pictures).toFixed(1)} % of ${pictures} pictures`);
    const least = heights[hand ? Math.floor(0.02 * heights.length) : 0];
    assert.ok(least > 0.95 && heights.at(-1) < 2.3, `${least.toFixed(2)} to ${heights.at(-1).toFixed(2)} m`);
    assert.ok(heights[Math.floor(0.05 * heights.length)] > 1.1 && heights[Math.floor(0.95 * heights.length)] < 1.65);
  });

// NeuralStudio had this: the eye three metres away beside the kitchen, somebody falls behind a dining chair, and its back stays before their face
test('whoever falls behind a chair is not hidden for long', () => {
  const { every, roles, falls } = JSON.parse(gunzipSync(readFileSync(root + 'tests/falls.json.gz'))),
    LOW = ['falling', 'lying', 'getting up'],
    [EYE, HEAD] = [
      [1.38, 1.33, -2.55],
      [1.6, 0.54, 0.63],
    ],
    home = open(),
    inside = ([x, y, z]) =>
      home.plan.things.some((t) =>
        (t.boxes || []).some(([a, b, c, w, h, d, turn]) => {
          const [p, q, cos, sin] = [x - a, z - c, Math.cos(turn), Math.sin(turn)];
          return Math.abs(y - b) < h / 2 && Math.abs(cos * p - sin * q) < w / 2 + 0.05 && Math.abs(sin * p + cos * q) < d / 2 + 0.05;
        }),
      );
  let many = 0;
  for (const [n, rows] of falls.entries()) {
    const first = rows.findIndex(([state]) => LOW.includes(state)),
      k = 3 * roles.indexOf('head'),
      there = rows[first][1].slice(k, k + 3).map((v) => v / 100),
      move = [HEAD[0] - there[0], 0, HEAD[2] - there[2]],
      at = (row) => Object.fromEntries(roles.map((r, i) => [r, row[1].slice(3 * i, 3 * i + 3).map((v, j) => v / 100 + move[j])])),
      free = (p) => Math.abs(p[0]) < 2.6 && Math.abs(p[2]) < 2.3 && !inside(p);
    if (!rows.slice(first).every((row) => [at(row).hips, at(row).chest, at(row).head].every(free))) continue; // this one would lie in the table
    many++;
    for (const moved of [false, true]) {
      const eye = new Eye(home, 1180 / 820),
        begin = Math.max(0, first - 3);
      eye.up = eye.upTo = 0.07;
      home.places = at(rows[begin]);
      eye.at = [...home.places.hips];
      eye.yaw = Math.atan2(EYE[0] - HEAD[0], EYE[2] - HEAD[2]);
      let pictures = 0,
        hidden = 0,
        long = 0,
        longest = 0;
      for (let time = begin * every; time < every * (rows.length - 1); time += MOMENT) {
        const i = Math.floor(time / every),
          t = time / every - i,
          [a, b] = [at(rows[i]), at(rows[i + 1])],
          low = LOW.includes(rows[i][0]);
        home.places = Object.fromEntries(roles.map((r) => [r, a[r].map((v, j) => v + t * (b[r][j] - v))]));
        if (moved && time < (first + 1) * every) eye.closer(1); // a hand is at the picture until they fall
        eye.step(MOMENT, low);
        if (!low) continue;
        const v = eye.view(1180 / 820),
          most = [home.places.head, home.places.chest].map((q) => [q, 1]),
          seen = eye.shows(v.eye, most, eye.around(eye.at)) === 1 && !eye.outsideOf(v, most);
        pictures++;
        long = seen ? 0 : long + MOMENT;
        hidden += !seen;
        longest = Math.max(longest, long);
      }
      const says = `fall ${n}${moved ? ', view held by a hand until then' : ''}: hidden in ${hidden} of ${pictures} pictures, ${longest.toFixed(2)} s at once`;
      assert.ok(hidden < 0.065 * pictures && longest < 0.65, says);
    }
  }
  assert.ok(many > 5, `${many} falls`);
});
