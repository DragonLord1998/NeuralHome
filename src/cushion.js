// Loose cushions stand where the head of somebody who lies down there would be. So one of them is laid flat under the head, and is put back
// when they have got up. And what hair comes to lie on, on cushions, seats and beds.
import { cross, dot, norm } from './math.js';

const NEAR = 0.45, // metres from the head: this one is in the way
  LONG = 0.9, // seconds until it lies there
  LIFT = 0.1, // metres that it is lifted on the way
  FLAT = 0.7, // a cushion that lies is not as thick as one that stands
  CLOTH = 0.008, // metres from the box of a seat up to its cloth
  PILLOW = 0.15, // metres: a box of a bed that is no higher than this is a pillow,
  STUFFED = 0.065, // and so much of it is above the box
  // it is round: three steps, as wide and as high as the drawn one
  STEPS = [
    [1, 0.73],
    [0.84, 0.84],
    [0.58, 0.96],
  ],
  UP = [0, 1, 0];

const mix = (a, b, u) => a.map((v, i) => v + (b[i] - v) * u),
  higher = ([x, y, z, w, h, d, turn], more) => [x, y + more / 2, z, w, h + more, d, turn],
  round = ([x, y, z, w, h, d, turn]) => STEPS.map(([part, up]) => [x, y - (h * (1 - up)) / 2, z, w * part, h * up, d * part, turn]);

// what hair can lie on, of a thing of a plan
export const surfaces = (t) => (t.boxes || []).flatMap((b) => (t.kind === 'bed' && b[4] <= PILLOW ? round(higher(b, STUFFED)) : [higher(b, CLOTH)]));

export class Cushions {
  // home: { plan, things, held: names of what somebody carries, move(name, matrix or null) }
  constructor(home) {
    this.home = home;
    this.all = home.plan.things.filter((t) => t.kind === 'cushion' && t.on);
    this.laid = new Map(); // name: { to, ahead, u }: where the head comes to lie, the way from feet to head, and how far it is on its way, 0 to 1
  }

  // use: what somebody lies down for, or null. places: joints of whoever is there by their roles, or null
  // -> true when one has come to lie somewhere, or lies there no longer: `boxes` is another list then
  step(dt, use, places) {
    const { held, things } = this.home,
      hips = places?.hips,
      head = places?.head;
    if (!hips || !head) use = null;
    if (use?.lie && use.seat && !this.laid.size) {
      const [x, , z, a] = use.seat,
        ahead = [Math.sin(a), 0, Math.cos(a)],
        long = Math.hypot(...head.map((v, i) => v - hips[i])),
        to = [x + ahead[0] * long, z + ahead[2] * long],
        far = (t) => Math.hypot(t.at[0] - to[0], t.at[2] - to[1]),
        [first] = this.all.filter((t) => far(t) < NEAR && !held.has(t.id)).sort((p, q) => far(p) - far(q));
      if (first) this.laid.set(first.id, { to, ahead, u: 0 });
    }
    let changed = false;
    for (const [name, c] of this.laid) {
      const was = c.u,
        gone = !use && !(head && Math.hypot(head[0] - c.to[0], head[2] - c.to[1]) < NEAR);
      c.u = Math.max(0, Math.min(1, c.u + (use ? dt : gone ? -dt : 0) / LONG));
      if (held.has(name)) this.laid.delete(name);
      else if (gone && !c.u) {
        this.laid.delete(name);
        this.home.move(name, null);
      } else this.home.move(name, this.matrix(things[name], c));
      changed ||= (was === 1) !== (this.laid.get(name)?.u === 1);
    }
    return changed;
  }

  // the names of those that lie somewhere, and their form as surfaces() gives it
  get lying() {
    return [...this.laid.keys()].filter((name) => this.laid.get(name).u === 1);
  }

  get boxes() {
    return this.lying.flatMap((name) => {
      const c = this.laid.get(name),
        { at, size, turn } = this.home.things[name],
        [x] = axes(turn, c.ahead);
      return round([c.to[0], at[1] + (size[2] / 2) * FLAT, c.to[1], size[0], size[2] * FLAT, size[1], Math.atan2(-x[2], x[0])]);
    });
  }

  // where it is on its way: three rows of a matrix from its own frame, its foot at zero and its front to +z, to the room
  matrix(t, { to, ahead, u: part }) {
    const u = part * part * (3 - 2 * part),
      [flat, back, wide] = axes(t.turn, ahead),
      x = norm(mix(wide, flat, u)),
      rough = mix(UP, back, u),
      y = norm(rough.map((v, i) => v - dot(rough, x) * x[i])),
      z = cross(x, y).map((v) => v * (1 + (FLAT - 1) * u)),
      half = t.size[1] / 2,
      lies = [to[0] - back[0] * half, t.at[1] + (t.size[2] / 2) * FLAT, to[1] - back[2] * half],
      at = mix(t.at, lies, u);
    at[1] += LIFT * Math.sin(Math.PI * u);
    return [0, 1, 2].flatMap((i) => [x[i], y[i], z[i], at[i]]);
  }
}

// How a cushion lies: where its width and its height point then, and where its width points while it stands. It tips over with as little turning
// as possible, its front upwards
function axes(turn, ahead) {
  const wide = [Math.cos(turn), 0, -Math.sin(turn)],
    side = cross(UP, ahead),
    flat = [ahead, side, ahead.map((v) => -v), side.map((v) => -v)].sort((a, b) => dot(b, wide) - dot(a, wide))[0];
  return [flat, cross(UP, flat), wide];
}
