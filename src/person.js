// Somebody in the home, roughly: balls that press into cushions and throw a soft shadow, rods a blanket lies on, and the solid body that
// water meets.
// places: { hips: [x, y, z], chest: [...], head: [...], ... } by the roles of the Neural series; what is missing is left out.
import { add, clamp, dist, inBox, norm, sub } from './math.js';
import { CELLS } from './shaders.js';

// role, radius, as parts of the distance from hips to neck (about half a metre on an adult)
const BALLS = [
    ['hips', 0.25],
    ['spine', 0.24],
    ['chest', 0.25],
    ['head', 0.2],
    ['thigh_l', 0.17],
    ['thigh_r', 0.17],
    ['shin_l', 0.12],
    ['shin_r', 0.12],
    ['foot_l', 0.1],
    ['foot_r', 0.1],
    ['forearm_l', 0.085],
    ['forearm_r', 0.085],
    ['hand_l', 0.08],
    ['hand_r', 0.08],
    ['upper_arm_l', 0.11],
    ['upper_arm_r', 0.11],
  ],
  RODS = [
    ['hips', 'spine', 0.25],
    ['spine', 'chest', 0.25],
    ['chest', 'neck', 0.2],
    ['neck', 'head', 0.2],
    ['thigh_l', 'thigh_r', 0.24],
    ...['_l', '_r'].flatMap((s) => [
      ['thigh' + s, 'shin' + s, 0.16],
      ['shin' + s, 'foot' + s, 0.11],
      ['foot' + s, 'toes' + s, 0.085],
      ['upper_arm' + s, 'forearm' + s, 0.09],
      ['forearm' + s, 'hand' + s, 0.075],
    ]),
  ],
  // what goes on beyond its joint, in the direction from another one: how long, and its radius
  HEAD_AND_HANDS = [
    ['head', 'neck', 0.2, 0.18],
    ['hand_l', 'forearm_l', 0.28, 0.07],
    ['hand_r', 'forearm_r', 0.28, 0.07],
  ];

export function personOf(places) {
  if (!places?.hips) return null;
  const rods = RODS.filter(([a, b]) => places[a] && places[b]),
    top = places.neck || places.head || add(places.hips, [0, 0.5, 0]),
    size = Math.max(0.2, dist(places.hips, top));
  return {
    middle: places.hips,
    chest: places.chest || places.hips,
    balls: BALLS.filter(([a]) => places[a]).map(([a, r]) => [...places[a], r * size]),
    rods: rods.map(([a, b, r]) => [...places[a], ...places[b], r * size]),
    solid: [
      ...rods.map(([a, b, r]) => ({ role: a, from: places[a], to: places[b], radius: r * size })),
      ...HEAD_AND_HANDS.filter(([a, b]) => places[a] && places[b]).map(([a, b, long, r]) => ({
        ...{ role: a, from: places[a], to: add(places[a], norm(sub(places[a], places[b])), long * size), radius: r * size },
      })),
    ],
  };
}

// The height of a table that a hand of theirs is on, or a little above, while a leg of theirs is under it: seen from below the leg hides the
// hand there. Infinity when there is none. boxes: x, y, z of the middle, width, height, depth, turn
const LEG = /^(thigh|shin|foot)/,
  ALONG = [0, 0.25, 0.5, 0.75, 1];
export function tableOverLegs(someone, boxes) {
  if (!someone) return Infinity;
  const legs = someone.solid.filter((s) => LEG.test(s.role)),
    hands = someone.solid.filter((s) => /^hand/.test(s.role)),
    along = (s, u) => s.from.map((v, i) => v + (s.to[i] - v) * u);
  const legsUnder = (p, top) =>
    legs.some((leg) => ALONG.map((u) => along(leg, u)).some((q) => q[1] < top && Math.hypot(q[0] - p[0], q[2] - p[2]) < leg.radius + 0.1));
  let table = Infinity;
  for (const p of hands.flatMap((hand) => ALONG.map((u) => along(hand, u))))
    for (const b of boxes) {
      const top = b[1] + b[4] / 2;
      if (top < table && p[1] > top - 0.05 && p[1] < top + 0.25 && inBox(b, [p[0], b[1], p[2]]) && legsUnder(p, top)) table = top;
    }
  return table;
}

// How far the balls of somebody keep light off, as part of their radius (`under` in shaders.js), and a list of the ones that reach a place: the
// box round all of them is divided into cells, and every cell has a bit for each ball. Most of a room is out of reach of all of them.
// cells: 16 bits for every cell, two of them in a number. Gives the corner of the box and 1 / size of a cell
const REACHES = Math.sqrt(14) + 1e-3;
export function near(balls, cells) {
  cells.fill(0);
  if (!balls.length) return [0, 0, 0, 0, 0, 0, 0, 0];
  const low = [0, 1, 2].map((a) => Math.min(...balls.map((b) => b[a] - REACHES * b[3])) - 0.01),
    high = [0, 1, 2].map((a) => Math.max(...balls.map((b) => b[a] + REACHES * b[3])) + 0.01),
    size = low.map((v, a) => (high[a] - v) / CELLS);
  balls.forEach((b, bit) => {
    const far = REACHES * b[3] + 1e-3,
      [from, to] = [-far, far].map((d) => size.map((s, a) => clamp(Math.floor((b[a] + d - low[a]) / s), 0, CELLS - 1))),
      // how far a cell is away along one side
      off = (a, i) => Math.max(low[a] + i * size[a] - b[a], 0, b[a] - low[a] - (i + 1) * size[a]);
    for (let z = from[2]; z <= to[2]; z++)
      for (let y = from[1]; y <= to[1]; y++)
        for (let x = from[0]; x <= to[0]; x++) {
          if (Math.hypot(off(0, x), off(1, y), off(2, z)) > far) continue;
          const k = x + CELLS * (y + CELLS * z);
          cells[k >> 1] |= 1 << (bit + 16 * (k & 1));
        }
  });
  return [...low, 0, ...size.map((s) => 1 / s), 0];
}
