// node --test tests/seen.test.mjs     What is not drawn cannot be seen
import assert from 'node:assert';
import { test } from 'node:test';
import { cameraOf, perspective } from '../src/math.js';
import { open } from './home.mjs';

const camera = (eye, ahead) => cameraOf(perspective(eye, ahead, 0.6, 1.5));
const towards = (turn, tilt) => [Math.sin(turn) * Math.cos(tilt), Math.sin(tilt), Math.cos(turn) * Math.cos(tilt)];

test('a room beyond a doorway is drawn only as far as the doorway reaches', () => {
  const home = open();
  home.seen.look(camera([-1.8, 1.6, -3.1], [1, 0, 0])); // in the bathroom, towards its door
  assert.ok(home.seen.part('bath', 'door_bath') && home.seen.part('bath', 'basin'));
  const [left, right] = home.seen.part('entrance', 'a lamp');
  assert.ok(left > -0.9 && right < 0.9, `${left} ${right}`);
  home.seen.look(camera([-1.8, 1.6, -3.1], [-1, 0, 0])); // away from it
  assert.deepEqual(home.seen.order, ['bath']);
  assert.equal(home.seen.part('hall', 'sofa'), null);
});

test('in a wall, on the balcony and beside the house nothing is left out', () => {
  const home = open(),
    all = (eye) => (home.seen.look(camera(eye, [1, 0, 0])), home.plan.rooms.every((r) => home.seen.part(r.id, 'a lamp')));
  for (const eye of [
    [-6.3, 1.6, 0], // the wall of the house
    [-2.8, 1.6, 1], // the one between two rooms
    [-9, 1.6, 0],
    [0, 1.6, 3.4],
  ])
    assert.ok(all(eye), `${eye}`);
  assert.ok(!all([0, 1.6, 0]));
});

test('in a doorway one sees both sides', () => {
  const home = open();
  for (const x of [-2.86, -2.8, -2.74]) {
    home.seen.look(camera([x, 1.6, -0.8], [0, 0, 1]));
    for (const r of ['hall', 'bedroom']) assert.ok(home.seen.part(r, 'a lamp'), `${r} from ${x}`);
    assert.equal(home.seen.part('study', 'a lamp'), null);
  }
});

test('from over the bath one does not look through the frame of its screen', () => {
  const home = open(),
    screen = home.groups.find((g) => g.part === 'screen'),
    shown = (eye, ahead) => {
      const c = camera(eye, ahead);
      home.seen.look(c);
      return home.shown(screen, c);
    };
  assert.equal(shown([-2.4, 1.9, -5.2], [0, 0, 1]), false);
  assert.equal(shown([-2.4, 1.9, -3.2], [0, 0, -1]), true);
});

// from many places to many places: whenever only air, glass and doors lie between them, the second is in the part of the picture that is drawn
test('nothing that can be seen is left away', () => {
  let state = 7;
  const chance = () => (state = (state * 48271) % 2147483647) / 2147483647;
  for (const name of ['flat', 'cabin', 'studio']) {
    const home = open(name),
      { rooms, walls, openings } = home.plan,
      into = ([x0, z0, x1, z1], y = 0.1 + 2.3 * chance()) => [x0 + (x1 - x0) * chance(), y, z0 + (z1 - z0) * chance()];
    // walls have gaps where a door or a window is; what is over and under those is wall, too
    const solid = (x0, z0, x1, z1, thick, [x, , z]) => {
      const [a, b] = z0 === z1 ? [0, thick / 2] : [thick / 2, 0];
      return x > Math.min(x0, x1) - a && x < Math.max(x0, x1) + a && z > Math.min(z0, z1) - b && z < Math.max(z0, z1) + b;
    };
    const air = (p) =>
      !walls.some(([x0, z0, x1, z1, high, thick]) => p[1] < high && solid(x0, z0, x1, z1, thick, p)) &&
      !openings.some(({ at: [x, z], along, wide, sill, top, thick }) => {
        const [a, b] = along === 'x' ? [wide / 2, 0] : [0, wide / 2];
        return (p[1] < sill || p[1] > top) && solid(x - a, z - b, x + a, z + b, thick, p);
      });
    let through = 0;
    for (let n = 0; n < 1500; n++) {
      const from = rooms[Math.floor(chance() * rooms.length)],
        eye = into(from.box, 1 + chance()),
        c = camera(eye, towards(chance() * 6.283, chance() - 0.6));
      home.seen.look(c);
      for (let m = 0; m < 12; m++) {
        const room = rooms[Math.floor(chance() * rooms.length)],
          p = into(room.box),
          d = p.map((v, i) => v - eye[i]),
          [x, y, z] = [c.right, c.up, c.ahead].map(
            (v) => (d[0] * v[0] + d[1] * v[1] + d[2] * v[2]) / (v === c.ahead ? 1 : v[0] ** 2 + v[1] ** 2 + v[2] ** 2),
          );
        if (z < 0.05 || Math.abs(x) > z || Math.abs(y) > z) continue;
        const steps = Math.ceil(Math.hypot(...d) / 0.02);
        let free = true;
        for (let k = 0; free && k <= steps; k++) free = air(eye.map((v, i) => v + (d[i] * k) / steps));
        if (!free) continue;
        through += room !== from; // seen from another room
        const part = home.seen.part(room.id, '');
        assert.ok(part, `${name}: from ${eye} in ${from.id} one sees ${p} in ${room.id}`);
        assert.ok(x / z >= part[0] && x / z <= part[1] && y / z >= part[2] && y / z <= part[3], `${name}: ${p} in ${room.id} from ${eye}: ${part}`);
      }
    }
    assert.ok(name !== 'flat' || through > 100, `${through}`);
  }
});
