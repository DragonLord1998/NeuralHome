// node --test tests/held.test.mjs     What somebody holds is there once: at its place or in the hand.
import assert from 'node:assert';
import { test } from 'node:test';
import { cameraOf, norm, perspective } from '../src/math.js';
import { open } from './home.mjs';

const uses = (home) => home.plan.things.flatMap((t) => t.uses.filter((u) => u.holds).map((u) => ({ thing: t, holds: u.holds })));
// what is drawn of somebody's things, seen from half a metre away, from the middle of the room
function drawn(home, name, { room, lo, hi }) {
  const mid = lo.map((v, i) => (v + hi[i]) / 2),
    [x0, z0, x1, z1] = home.rooms[room].box,
    ahead = norm([mid[0] - (x0 + x1) / 2, -1, mid[2] - (z0 + z1) / 2]),
    camera = cameraOf(
      perspective(
        mid.map((v, i) => v - ahead[i] / 2),
        ahead,
        1,
        1.6,
      ),
    );
  home.seen.look(camera);
  return home.groups.filter((g) => (g.thing === name || g.part === name) && home.shown(g, camera));
}

test('while it is held its place is empty, and afterwards it lies there again', () => {
  for (const at of ['flat', 'cabin']) {
    const home = open(at),
      found = new Set();
    for (const { holds } of uses(home))
      for (const place of home.groups.filter((g) => g.room !== 'props' && (g.part === holds || g.thing === holds))) {
        const hand = [1, 0, 0, place.lo[0], 0, 1, 0, place.hi[1], 0, 0, 1, place.lo[2]];
        assert.deepEqual(drawn(home, holds, place), [place], `${holds} lies at its place`);
        for (const used of [false, true]) {
          home.carry(holds, hand, used);
          const now = drawn(home, holds, place);
          assert.equal(now.length, 1, `${holds} is there ${now.length} times`);
          assert.ok(now[0].room === 'props' || home.place(now[0])[3], `${holds} is not in the hand`);
        }
        home.carry(holds, null);
        assert.deepEqual(drawn(home, holds, place), [place], `${holds} lies there again`);
        if (place.part === holds) found.add(`${place.thing} ${holds}`);
      }
    assert.deepEqual([...found].sort(), at === 'flat' ? ['basin toothbrush', 'board knife', 'fruit apple', 'worktop_e spoon'] : []);
  }
});
