// node --test tests/eye.test.mjs     What a visitor sees: whoever uses something, whoever walks from room to room, and whoever is thrown over.
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';
import { Eye, using } from '../src/eye.js';
import { norm, perspective } from '../src/math.js';
import { open as whole } from './home.mjs';

const root = fileURLToPath(new URL('..', import.meta.url)),
  MOMENT = 1 / 30,
  WIDE = 1366 / 1024,
  PHONE = 390 / 844,
  LYING = JSON.parse(readFileSync(`${root}tests/lying.json`)); // where both example characters have their heads when they lie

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

// somebody uses a thing, and the eye has had time to look for a place: the picture, and whoever is in it
function watching(home, thing, u, aspect, body = {}, turn = 0.6) {
  const eye = new Eye(home, aspect),
    parts = using(u),
    [head, hips, ...rest] = parts.map(([p]) => p),
    legs = rest.slice(-4),
    names = ['shin_l', 'shin_r', 'foot_l', 'foot_r'],
    front = (u.seat0 || u.seat || [0, 0, 0, u.stand[2]])[3] + (u.lie ? Math.PI : 0), // with `lie` the angle is the way from feet to head
    thigh = (d) => [hips[0] + Math.cos(front) * d, hips[1], hips[2] - Math.sin(front) * d];
  eye.up = eye.upTo = aspect === PHONE ? 0.16 : 0.07; // NeuralStudio has a bar there
  eye.view(aspect);
  eye.at = [u.stand[0], 0.95, u.stand[1]];
  eye.yaw = u.stand[2] + turn;
  home.places = { head, hips, thigh_l: thigh(0.09), thigh_r: thigh(-0.09), ...Object.fromEntries(names.map((n, k) => [n, legs[k]])), ...body };
  eye.watch(thing, u.do, 'in');
  for (let t = 0; t < 4; t += MOMENT) eye.step(MOMENT);
  return { eye, v: eye.view(aspect), places: home.places };
}
// where a place is in the picture: x and y from -1 to 1
const seen = (v, p) => {
  const way = p.map((c, i) => c - v.eye[i]),
    [x, y, z] = [v.right, v.above, v.ahead].map((a) => a[0] * way[0] + a[1] * way[1] + a[2] * way[2]);
  return z > 0.05 ? [x / z / v.high / v.aspect, y / z / v.high] : [9, 9];
};

for (const [aspect, how] of [
  [1180 / 820, 'in a wide picture'],
  [820 / 1180, 'in an upright picture'],
  [PHONE, 'on a phone'],
])
  test(`${how} the face of whoever uses something is always in it, with room above`, () => {
    for (const name of ['flat', 'cabin', 'studio']) {
      const home = open(name);
      for (const t of home.plan.things) {
        for (const u of t.uses) {
          const { v, places } = watching(home, t.id, u, aspect),
            { head, hips } = places,
            long = Math.hypot(...head.map((c, i) => c - hips[i])),
            above = head.map((c, i) => c + ((c - hips[i]) / long) * 0.25);
          for (const p of [head, above]) {
            const [x, y] = seen(v, p);
            assert.ok(Math.abs(x) < 0.97 && y < 0.97 && y > -0.85, `${name}, ${t.id} ${u.do}: ${x.toFixed(2)} ${y.toFixed(2)}`);
          }
        }
      }
    }
  });

for (const [aspect, how] of [
  [1180 / 820, 'in a wide picture'],
  [820 / 1180, 'in an upright picture'],
  [PHONE, 'on a phone'],
])
  test(`${how} both characters are seen in the bath from above the head to the knees, wherever the eye was before`, () => {
    for (const [who, { head }] of Object.entries(LYING.bath_lie)) {
      for (let turn = 0; turn < 6; turn += 0.8) {
        const home = open(),
          use = home.things.bathtub.uses.find((u) => u.do === 'bathe'),
          [x, y, z, a] = use.seat,
          // lying.py measured from the hips, looking the other way
          real = [x - head[2] * Math.sin(a), y + head[1], z - head[2] * Math.cos(a)],
          { v, places } = watching(home, 'bathtub', use, aspect, { head: real }, turn),
          points = { ...places, above: [real[0], real[1] + 0.22, real[2]] };
        for (const n of ['above', 'head', 'hips', 'shin_l', 'shin_r']) {
          const [x, y] = seen(v, points[n]);
          assert.ok(Math.abs(x) < 0.97 && Math.abs(y) < 0.97, `${who}, ${turn.toFixed(1)}, ${n}: ${x.toFixed(2)} ${y.toFixed(2)}`);
        }
        assert.ok(v.eye[1] > 1.3, `${who}, ${turn.toFixed(1)}: it looks over the edge, not along the legs, ${v.eye[1].toFixed(2)} m`);
      }
    }
  });

test('nothing stands large in front of whoever eats', () => {
  const home = open();
  for (const aspect of [1180 / 820, 820 / 1180, PHONE]) {
    for (const t of home.plan.things.filter((t) => t.uses.some((u) => u.clip === 'chair_eat'))) {
      for (let turn = 0; turn < 6; turn += 0.52) {
        const use = t.uses.find((u) => u.clip === 'chair_eat'),
          { eye, v, places } = watching(home, t.id, use, aspect, {}, turn),
          near = 0.4 * Math.hypot(...places.hips.map((c, i) => c - v.eye[i])),
          boxes = eye.around(eye.at);
        let large = 0; // of a hundred points of the picture
        for (let x = -0.9; x < 1; x += 0.2) for (let y = -0.9; y < 1; y += 0.2) large += eye.sees(v.eye, Eye.ray(v, x, y), near, boxes) < near;
        assert.ok(large < 9, `${t.id}, ${aspect.toFixed(2)}, ${turn.toFixed(1)}: ${large} of 100`);
      }
    }
  }
});

test('one sees over the table what somebody does there', () => {
  const home = open();
  for (const aspect of [1180 / 820, 820 / 1180, PHONE]) {
    for (const [id, what] of [...['chair_nw', 'chair_ne', 'chair_sw', 'chair_se'].map((id) => [id, 'eat']), ['laptop', 'work']]) {
      for (let turn = 0; turn < 6; turn += 0.8) {
        const use = home.things[id].uses.find((u) => u.do === what),
          { eye, v, places } = watching(home, id, use, aspect, {}, turn),
          chest = places.head.map((c, i) => 0.55 * c + 0.45 * places.hips[i]),
          hands = [use.touch[0], use.touch[1] + 0.1, use.touch[2]],
          seen = eye.shows(
            v.eye,
            [places.head, chest, hands].map((p) => [p, 1]),
            eye.around(eye.at),
          );
        assert.ok(
          seen === 1 && v.eye[1] > use.touch[1] + 0.02,
          `${id}, ${aspect.toFixed(2)}, ${turn.toFixed(1)}: ${seen.toFixed(2)}, ${v.eye[1].toFixed(2)} m high`,
        );
      }
    }
  }
});

// NeuralStudio had this: the lamp over the dining table filled the upper part of the picture
test('no lamp hangs large in front of whoever sweeps', () => {
  const home = open(),
    use = home.things.broom.uses.find((u) => u.do === 'sweep'),
    { at, size } = home.things.dining_lamp,
    lamp = { x: at[0], y: at[1] + size[1] / 2, z: at[2], w: size[0] / 2, h: size[1] / 2, d: size[2] / 2, s: 0, c: 1 };
  for (const aspect of [1180 / 820, 820 / 1180, PHONE]) {
    for (let turn = 0; turn < 6; turn += 0.52) {
      const { eye, v } = watching(home, 'broom', use, aspect, {}, turn);
      let large = 0; // of four hundred points of the picture
      for (let x = -0.95; x < 1; x += 0.1)
        for (let y = -0.95; y < 1; y += 0.1) large += eye.sees(v.eye, Eye.ray(v, x, y), 2, [lamp]) < eye.sees(v.eye, Eye.ray(v, x, y), 2, []) - 0.01;
      assert.ok(large < 0.06 * 400, `${aspect.toFixed(2)}, ${turn.toFixed(1)}: ${((large / 400) * 100).toFixed(0)} %`);
    }
  }
});

// places all over whoever does something there: head, shoulders, chest, hips, hands, knees and feet, on both sides
function figure({ stand, seat, seat0, step, lie, touch }) {
  const [x, y, z, front] = seat || seat0 || [stand[0], step?.y || 0, stand[1], stand[2]],
    both = (ahead, up, side) =>
      [side, -side].map((s) => [x + Math.sin(front) * ahead + Math.cos(front) * s, y + up, z + Math.cos(front) * ahead - Math.sin(front) * s]),
    hands = touch && !lie && Math.hypot(touch[0] - x, touch[2] - z) < 0.8 ? [[touch[0], touch[1] + 0.05, touch[2]]] : [];
  if (lie && step) return [...both(0.3, 0.57, 0.08), ...both(0.15, 0.35, 0.18), ...both(0, 0.12, 0.15), ...both(-0.45, 0.25, 0.1)];
  if (lie) return [...both(0.62, 0.14, 0.08), ...both(0.4, 0.14, 0.18), ...both(0, 0.14, 0.15), ...both(-0.45, 0.12, 0.1), ...both(-0.85, 0.12, 0.1)];
  if (seat || seat0)
    return [...both(0, 0.72, 0.08), ...both(0, 0.55, 0.18), ...both(0.03, 0.4, 0.1), ...(hands.length ? hands : both(0.45, 0.08, 0.1))];
  return [...both(0, 1.6, 0.08), ...both(0, 1.38, 0.19), ...both(0, 0.95, 0.15), ...hands, ...both(0, 0.5, 0.1), ...both(0, 0.1, 0.1)];
}

// how much of them one sees: in the picture, and with nothing before it
function visible(eye, u, aspect) {
  const v = eye.view(aspect),
    points = figure(u),
    clear = points.filter((p) => seen(v, p).every((c) => Math.abs(c) < 1) && eye.shows(v.eye, [[p, 1]], [...eye.boxes, ...eye.doors]) === 1);
  return clear.length / points.length;
}

test('one sees more than half of whoever uses something, wherever one looked from before', () => {
  for (const name of ['flat', 'cabin', 'studio']) {
    const home = open(name);
    for (const aspect of [1180 / 820, 820 / 1180, PHONE]) {
      for (const t of home.plan.things) {
        // cupboards on both sides make the kitchen the hardest place
        const turns = t.id.startsWith('worktop') ? [0, 1, 2, 3, 4, 5, 6, 7].map((k) => (k * Math.PI) / 4) : [0.6];
        for (const u of t.uses) {
          for (const turn of turns) {
            const part = visible(watching(home, t.id, u, aspect, {}, turn).eye, u, aspect);
            assert.ok(
              part > 0.5,
              `${name}: ${(100 * part).toFixed(0)} % of whoever does "${u.do}" at ${t.id}, ${aspect.toFixed(2)}, from ${turn.toFixed(1)}`,
            );
          }
        }
      }
    }
  }
});

test('what somebody uses is drawn, wherever the eye stands', () => {
  for (const name of ['flat', 'cabin', 'studio']) {
    const home = whole(name);
    for (const aspect of [1180 / 820, 820 / 1180, PHONE]) {
      for (const t of home.plan.things) {
        for (const u of t.uses) {
          const v = watching(home, t.id, u, aspect).eye.view(aspect),
            [w, h, d] = t.size,
            [c, s] = [Math.cos(t.turn), Math.sin(t.turn)];
          let there = false; // is a part of it in the picture?
          for (const [a, b, e] of [0, 1, 2, 3, 4, 5, 6, 7, 8].map((k) => [((k % 3) - 1) * 0.4 * w, h / 2, (Math.floor(k / 3) - 1) * 0.4 * d])) {
            const [x, y] = seen(v, [t.at[0] + a * c + e * s, t.at[1] + b, t.at[2] - a * s + e * c]);
            there ||= Math.abs(x) < 0.9 && Math.abs(y) < 0.9;
          }
          home.prepare(null, { view: v.matrix, dt: 0 });
          const g = home.groups.find((g) => g.thing === t.id && !g.part);
          assert.ok(!there || !g || home.frame.show[g.k], `${name}: ${t.id} is not drawn while somebody does "${u.do}", ${aspect.toFixed(2)}`);
        }
      }
    }
  }
});

test('the room inside a thing is empty: only what is right in front of the eye is left out', () => {
  for (const name of ['flat', 'cabin', 'studio']) {
    const home = whole(name);
    for (const t of home.plan.things.filter((t) => t.boxes?.length > 1 && t.kind !== 'plant')) {
      const g = home.groups.find((g) => g.thing === t.id && !g.part),
        [w, h, d] = t.size,
        [c, s] = [Math.cos(t.turn), Math.sin(t.turn)];
      for (let k = 0; g && k < 7 ** 3; k++) {
        const [a, b, e] = [k % 7, Math.floor(k / 7) % 7, Math.floor(k / 49)].map((i) => (i - 3) / 7),
          eye = [t.at[0] + a * w * c + e * d * s, t.at[1] + (b + 0.5) * h, t.at[2] - a * w * s + e * d * c],
          far = Math.min(
            ...t.boxes.map(([x, y, z, wide, high, deep, turn]) => {
              const [p, q, m, n] = [eye[0] - x, eye[2] - z, Math.cos(turn), Math.sin(turn)];
              return Math.max(Math.abs(eye[1] - y) - high / 2, Math.abs(p * m - q * n) - wide / 2, Math.abs(p * n + q * m) - deep / 2);
            }),
          );
        if (far > 0.05) assert.ok(!home.before(eye, g), `${name}: ${t.id} is gone, ${far.toFixed(2)} m from it`);
        if (far < 0 && !['door', 'slider', 'window'].includes(t.kind)) assert.ok(home.before(eye, g), `${name}: ${t.id} fills the picture`);
      }
    }
  }
});

test('the bath is there for an eye above its foot end', () => {
  const home = whole('flat'),
    bath = home.groups.find((g) => g.thing === 'bathtub' && !g.part),
    eye = [-2.64, 0.72, -4.91],
    ahead = norm([0.9, -0.42, -0.1]);
  home.prepare(null, { view: perspective(eye, ahead, 0.38, 1180 / 820, 0.05), dt: 0 });
  assert.ok(home.frame.show[bath.k]);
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

test('a sheet over the lower half of a phone leaves the whole figure above it', () => {
  const home = open(),
    eye = new Eye(home, PHONE),
    [x, z] = home.plan.start,
    on = (h, dx = 0) => [x + dx, h, z];
  home.places = { head: on(1.6), chest: on(1.3), hips: on(0.95), foot_l: on(0.05, 0.12), foot_r: on(0.05, -0.12), shin_l: on(0.45, 0.1), shin_r: on(0.45, -0.1) };
  const high = (covered) => {
    eye.upTo = covered;
    for (let t = 0; t < 4; t += MOMENT) eye.step(MOMENT);
    const v = eye.view(PHONE);
    return [seen(v, home.places.head)[1], Math.min(...['foot_l', 'foot_r'].map((n) => seen(v, home.places[n])[1])), eye.back];
  };
  const [, , near] = high(0.16);
  for (const covered of [0.35, 0.43]) {
    const [head, feet, far] = high(covered),
      sheet = 2 * covered - 0.8; // where it ends
    assert.ok(head < 0.95 && feet > sheet, `head ${head.toFixed(2)}, feet ${feet.toFixed(2)}, the sheet ends at ${sheet.toFixed(2)}`);
    assert.ok(far > near, `${far.toFixed(2)} m instead of ${near.toFixed(2)}`);
  }
  assert.ok(Math.abs(high(0.16)[2] - near) < 0.05, 'and it comes back again');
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
