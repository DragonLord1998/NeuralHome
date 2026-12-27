// Somebody in the home, roughly: balls that press into cushions and throw a soft shadow, rods a blanket lies on, and the solid body that
// water meets.
// places: { hips: [x, y, z], chest: [...], head: [...], ... } by the roles of the Neural series; what is missing is left out.
import { add, dist, norm, sub } from './math.js';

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
