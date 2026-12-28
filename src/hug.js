// How a loose cushion gives way to whoever hugs it: to the arms round it, and to the body it is pressed to. It is a sheet with two sides; both move
// along one direction, `front`, which looks away from the body. So it can also bend round an arm that lies across its edge.
import { add, clamp, dist, dot, norm, sub } from './math.js';

// From joint to joint, how thick somebody is there: parts of the length of a forearm, which is about the same in every skeleton
const TRUNK = [
    ['hips', 'spine', 0.55, 0.55],
    ['spine', 'chest', 0.55, 0.6],
    ['chest', 'neck', 0.6, 0.3],
    ['thigh_l', 'shin_l', 0.32, 0.25],
    ['thigh_r', 'shin_r', 0.32, 0.25],
  ],
  ARM = [
    ['upper_arm', 'forearm', 0.17, 0.15],
    ['forearm', 'hand', 0.145, 0.095],
    ['hand', 'index_1', 0.07, 0.06],
    ['hand', 'little_1', 0.07, 0.055],
    ['index_1', 'index_3', 0.045, 0.04],
    ['little_1', 'little_3', 0.045, 0.04],
  ];
export const LIMBS = [...TRUNK, ...['_l', '_r'].flatMap((s) => ARM.map(([a, b, ...r]) => [a + s, b + s, ...r]))],
  DEEP = 0.05, // metres that each side of a cushion gives way at most, where it is thickest
  BENT = [0.07, 0.11], // metres that an arm would have to press its front back: more than that, and the arm goes round behind it
  LEFT = 0.35, // so much of its thickness is always left
  ROUND = 0.012; // metres: so gently the cloth goes over into the dent

const ease = (t) => ((t = clamp(t, 0, 1)), t * t * (3 - 2 * t));

// two rows for each limb, x, y, z and radius of both ends; a radius of 0 where somebody has no such joint
export function limbsOf(places, out = new Float32Array(LIMBS.length * 8)) {
  out.fill(0);
  const [a, b] = ['l', 'r'].map((s) => (places?.['forearm_' + s] && places['hand_' + s] ? dist(places['forearm_' + s], places['hand_' + s]) : 0)),
    long = Math.max(a, b);
  if (long)
    LIMBS.forEach(([from, to, r0, r1], k) => {
      if (places[from] && places[to]) out.set([...places[from], r0 * long, ...places[to], r1 * long], k * 8);
    });
  return out;
}

// How far a point of a cushion goes along `front`, the way out of the cushion on the side of the arms. middle: of the cushion; half: how thick one
// side of it is there; soft: how thick it is at this point, 0 at the seam to 1; much: how far it is held, 0 to 1. The graphics card does this with
// every point that is drawn, see HUGGED below; this one is for tests
export function hugged(p, soft, { middle, front, half, much = 1 }, limbs) {
  const own = dot(sub(p, middle), front),
    high = own > 0 ? own : half * soft; // of its front here, and its back is about as far behind the seam
  let press = 0,
    body = -1;
  for (let k = 0; k < limbs.length / 8; k++) {
    const a = limbs.slice(k * 8, k * 8 + 3),
      r0 = limbs[k * 8 + 3];
    if (!r0) continue;
    // seen from the front: how far the point is beside the limb, and how high the limb is over the seam
    const flat = (v) => add(v, front, -dot(v, front)),
      along = sub(limbs.slice(k * 8 + 4, k * 8 + 7), a),
      way = flat(along),
      to = flat(sub(p, a)),
      u = clamp(dot(to, way) / Math.max(dot(way, way), 1e-6), 0, 1),
      r = r0 + (limbs[k * 8 + 7] - r0) * u,
      aside = Math.hypot(...add(to, way, -u)),
      over = dot(add(sub(a, middle), along, u), front);
    if (k < TRUNK.length) {
      if (aside < r) body = Math.max(body, over + Math.sqrt(r * r - aside * aside));
      continue;
    }
    const deep = high - over + r,
      x = deep - (aside * aside) / (2 * r);
    if (x > -ROUND) press = Math.max(press, (x > ROUND ? x : (x + ROUND) ** 2 / (4 * ROUND)) * (1 - ease((deep - BENT[0]) / (BENT[1] - BENT[0]))));
  }
  // An arm presses the front back, but not into the body behind it. The body itself may press it out a little; a leg that lies before the cushion
  // does not. What is in between keeps some of its thickness
  const out = body + 0.005 - high,
    bulge = DEEP * soft * 0.6,
    now = high + Math.max(-press, out > bulge ? bulge * (1 - ease((out - bulge) / DEEP)) : out),
    back = Math.min(clamp(body, -high, -high + DEEP * soft), now - 2 * high * LEFT);
  return much * (own > 0 ? now - high : back + high);
}

// The same in the shader. H.hug: middle and half, H.front: front and much, H.limbs: what limbsOf() gives
const f = (v) => v.toFixed(5);
export const HUGGED = /* wgsl */ `
fn hugged(p: vec3f, soft: f32) -> f32 {
  let front = H.front.xyz; let own = dot(p - H.hug.xyz, front); let high = select(H.hug.w * soft, own, own > 0.0);
  var press = 0.0; var body = -1.0;
  for (var k = 0u; k < ${LIMBS.length}u; k++) {
    let a = H.limbs[2u * k]; let b = H.limbs[2u * k + 1u];
    if (a.w <= 0.0) { continue; }
    let along = b.xyz - a.xyz; let way = along - front * dot(along, front);
    let to = p - a.xyz - front * dot(p - a.xyz, front);
    let u = clamp(dot(to, way) / max(dot(way, way), 1e-6), 0.0, 1.0);
    let r = mix(a.w, b.w, u); let aside = length(to - way * u); let over = dot(a.xyz + along * u - H.hug.xyz, front);
    if (k < ${TRUNK.length}u) {
      if (aside < r) { body = max(body, over + sqrt(r * r - aside * aside)); }
      continue;
    }
    let deep = high - over + r;
    let x = deep - aside * aside / (2.0 * r);
    if (x > ${f(-ROUND)}) {
      let gently = select((x + ${f(ROUND)}) * (x + ${f(ROUND)}) / ${f(4 * ROUND)}, x, x > ${f(ROUND)});
      press = max(press, gently * (1.0 - smoothstep(${f(BENT[0])}, ${f(BENT[1])}, deep)));
    }
  }
  let out = body + 0.005 - high; let bulge = ${f(DEEP * 0.6)} * soft;
  let now = high + max(-press, select(out, bulge * (1.0 - smoothstep(0.0, ${f(DEEP)}, out - bulge)), out > bulge));
  let back = min(clamp(body, -high, -high + ${f(DEEP)} * soft), now - ${f(2 * LEFT)} * high);
  return H.front.w * select(back + high, now - high, own > 0.0);
}`;

// what hugged() has to know of a cushion, in the frame its points are in. points: x, y, z, the way out of it, and how thick it is there, 0 to 1
export function formOf(points) {
  const soft = points.filter((p) => p[6] > 0),
    sides = soft.filter((p) => p[6] > 0.6),
    mean = (list) => list.reduce((s, p) => s.map((v, i) => v + p[i] / list.length), [0, 0, 0]),
    middle = mean(soft),
    first = sides[0].slice(3, 6),
    front = norm(mean(sides.map((p) => p.slice(3, 6).map((v) => v * Math.sign(dot(p.slice(3, 6), first))))));
  return { middle, front, half: Math.max(...sides.map((p) => Math.abs(dot(sub(p, middle), front)))) };
}
