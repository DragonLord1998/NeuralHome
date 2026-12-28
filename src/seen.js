// Which rooms can be seen from where the eye is: through doors, windows and openings. A room seen through a doorway counts only as far as that
// doorway reaches in the picture, so most of its things need not be drawn. A door that is shut counts like an open one: beside its hinges is a
// slit, and what a door hides costs little (draw.js).
import { clamp, dot, sub } from './math.js';

const OUT = 'outside', // everything that is not a room, and the balcony
  SLIGHT = 0.06, // metres round a wall or a doorway that still belong to it
  CLOSE = 0.02, // metres ahead of the eye: what is nearer is not in the picture
  WHOLE = [-1, 1, -1, 1]; // left, right, bottom and top of the picture

export class Seen {
  constructor(plan) {
    this.rooms = plan.rooms.filter((r) => !r.outdoor);
    this.walls = plan.walls.map(([x0, z0, x1, z1, high, thick]) => [
      Math.min(x0, x1),
      Math.min(z0, z1),
      Math.max(x0, x1),
      Math.max(z0, z1),
      high,
      thick,
    ]);
    this.openings = plan.openings.map(({ id, kind, at: [x, z], along, wide, sill, top, thick }) => {
      const [a, b] = along === 'x' ? [wide / 2, thick / 2] : [thick / 2, wide / 2],
        beyond = thick / 2 + 0.15,
        sides = [-beyond, beyond].map((d) => this.spaceAt(along === 'x' ? [x, 0, z + d] : [x + d, 0, z]));
      return { id, kind, sides, lo: [x - a, sill, z - b], hi: [x + a, top, z + b], across: along === 'x' ? 2 : 0 };
    });
  }

  spaceAt([x, , z]) {
    return this.rooms.find(({ box: b }) => x >= b[0] && x <= b[2] && z >= b[1] && z <= b[3])?.id || OUT;
  }

  // In a wall one looks at walls from behind, and those are not drawn; so everything can be seen from there
  inWall([x, y, z]) {
    return this.walls.some(
      ([x0, z0, x1, z1, high, thick]) => y < high && Math.hypot(x - clamp(x, x0, x1), z - clamp(z, z0, z1)) < thick / 2 + SLIGHT,
    );
  }

  // Leaves behind which part of the picture each space can be seen in, the nearest space first
  look(camera) {
    const [x, , z] = camera.eye,
      here = this.spaceAt(camera.eye),
      // who stands in a doorway sees both sides; and nothing is left out for whoever is not in a room
      among = this.openings.filter((o) => x > o.lo[0] - SLIGHT && x < o.hi[0] + SLIGHT && z > o.lo[2] - SLIGHT && z < o.hi[2] + SLIGHT),
      everything = here === OUT || this.inWall(camera.eye),
      next = [here, ...(everything ? [...this.rooms.map((r) => r.id), OUT] : among.flatMap((o) => o.sides))];
    this.parts = new Map(next.map((s) => [s, WHOLE]));
    while (next.length) {
      const space = next.shift();
      for (const o of this.openings) {
        const k = o.sides.indexOf(space),
          there = o.sides[1 - k];
        if (k < 0 || there === space) continue;
        // one looks through it only from the side of this space
        if (k ? camera.eye[o.across] < o.lo[o.across] : camera.eye[o.across] > o.hi[o.across]) continue;
        const [a, b] = [this.parts.get(space), reach(camera, o)],
          w = b && [Math.max(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.min(a[3], b[3])];
        if (!w || w[0] >= w[1] || w[2] >= w[3]) continue;
        const old = this.parts.get(there),
          more = both(old, w);
        if (old && more.every((v, i) => v === old[i])) continue;
        this.parts.set(there, more);
        next.push(there);
      }
    }
    this.order = [...this.parts.keys()];
  }

  // the part of the picture in which something can be; null: it is out of sight. A door or a window is seen from both its sides
  part(room, thing) {
    const o = this.openings.find((v) => v.id === thing);
    if (o) return o.sides.map((s) => this.parts.get(s)).reduce(both, null);
    const space = this.space(room),
      inside = this.parts.get(space) || null;
    if (thing !== 'room') return inside;
    // the front of the house belongs to the walls of its rooms; it can be seen by all who see what is outside
    return both(inside, this.parts.get(OUT));
  }

  space(room) {
    return this.rooms.some((r) => r.id === room) ? room : OUT;
  }
}

const both = (a, b) => (a && b ? [Math.min(a[0], b[0]), Math.max(a[1], b[1]), Math.min(a[2], b[2]), Math.max(a[3], b[3])] : a || b || null);

// the corners of a box as the camera sees them: to the right, up, and how far ahead
export function corners({ eye, right, up, ahead }, lo, hi, pad = 0) {
  const rx = dot(right, right),
    uy = dot(up, up),
    out = [];
  for (let k = 0; k < 8; k++) {
    const d = sub(
      [0, 1, 2].map((i) => (k & (1 << i) ? hi[i] + pad : lo[i] - pad)),
      eye,
    );
    out.push([dot(d, right) / rx, dot(d, up) / uy, dot(d, ahead)]);
  }
  return out;
}

// how far an opening reaches in the picture: its corners, and where its edges come from behind the eye
function reach(camera, { lo, hi }) {
  const all = corners(camera, lo, hi, 0.02),
    ahead = all.filter((c) => c[2] >= CLOSE);
  if (!ahead.length) return null;
  for (let a = 0; a < 8; a++)
    for (const bit of [1, 2, 4]) {
      const [p, q] = [all[a], all[a ^ bit]];
      if (p[2] < CLOSE || q[2] >= CLOSE) continue;
      const k = (p[2] - CLOSE) / (p[2] - q[2]);
      ahead.push(p.map((v, i) => v + (q[i] - v) * k));
    }
  const [x, y] = [0, 1].map((i) => ahead.map((c) => c[i] / c[2]));
  return [Math.min(...x), Math.max(...x), Math.min(...y), Math.max(...y)];
}
