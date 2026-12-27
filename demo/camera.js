// The eye of the visitor: walking through the rooms, or looking at the whole flat from above like at a model.
import { add, clamp, norm, perspective } from '../src/math.js';

const EYE = 1.6, // metres above the floor
  PACE = 1.5; // metres a second

export class Camera {
  constructor(home) {
    const [x, z, turn] = home.plan.start;
    Object.assign(this, { home, x, z, turn, tilt: -0.12, zoom: 1, route: [], outside: false });
    const w = home.plan.walls.flatMap((a) => [
        [a[0], a[1]],
        [a[2], a[3]],
      ]),
      mid = (k) => (Math.min(...w.map((p) => p[k])) + Math.max(...w.map((p) => p[k]))) / 2;
    this.middle = [mid(0), 0.6, mid(1)];
    this.orbit = { turn: 0.5, tilt: 0.85, far: 16 };
  }

  get eye() {
    const { turn, tilt, far } = this.orbit;
    if (this.outside) return add(this.middle, [Math.sin(turn) * Math.cos(tilt), Math.sin(tilt), Math.cos(turn) * Math.cos(tilt)], far);
    return [this.x, EYE, this.z];
  }

  get ahead() {
    if (this.outside) return norm(this.middle.map((v, i) => v - this.eye[i]));
    return [Math.sin(this.turn) * Math.cos(this.tilt), Math.sin(this.tilt), Math.cos(this.turn) * Math.cos(this.tilt)];
  }

  // a narrow picture (a phone held upright) sees more upwards and downwards instead of less to the sides
  high(aspect) {
    return (this.outside ? 0.36 : 0.62 / this.zoom) * Math.max(1, 1.15 / aspect) ** 0.7;
  }

  view(aspect) {
    return perspective(this.eye, this.ahead, this.high(aspect), aspect, this.outside ? 0.5 : 0.05);
  }

  // the way into the picture at a point: x, y from -1 to 1, y upwards
  way(x, y, aspect) {
    const a = this.ahead,
      r = norm([-a[2], 0, a[0]]),
      u = [r[1] * a[2] - r[2] * a[1], r[2] * a[0] - r[0] * a[2], r[0] * a[1] - r[1] * a[0]],
      h = this.high(aspect);
    return norm(add(add(a, r, x * h * aspect), u, y * h));
  }

  look(dx, dy) {
    if (this.outside) {
      this.orbit.turn -= dx;
      this.orbit.tilt = clamp(this.orbit.tilt + dy, 0.35, 1.45);
    } else {
      this.turn += dx / this.zoom;
      this.tilt = clamp(this.tilt + dy / this.zoom, -1.3, 1.2);
    }
  }

  closer(k) {
    if (this.outside) this.orbit.far = clamp(this.orbit.far / k, 5, 30);
    else this.zoom = clamp(this.zoom * k, 0.75, 3);
  }

  goTo(x, z) {
    const way = this.home.ways.way([this.x, this.z], this.home.ways.near([x, z]));
    this.route = way ? way.slice(1) : [];
    return this.route.length > 0;
  }

  // one step along the way, or where the keys push: ahead, side from -1 to 1
  step(dt, ahead, side) {
    if (this.outside) return;
    const s = Math.sin(this.turn),
      c = Math.cos(this.turn);
    if (ahead || side) {
      this.route = [];
      const k = (PACE * dt) / Math.max(1, Math.hypot(ahead, side)),
        to = this.home.ways.slide([this.x, this.z], [this.x + (s * ahead - c * side) * k, this.z + (c * ahead + s * side) * k]);
      [this.x, this.z] = to;
    } else if (this.route.length) {
      const [x, z] = this.route[0],
        far = Math.hypot(x - this.x, z - this.z),
        last = this.route.length === 1,
        k = Math.min(1, (PACE * dt * (last ? Math.min(1, 0.25 + far) : 1)) / Math.max(far, 1e-6));
      // the eyes turn to where the way leads
      if (far > 0.35 && !this.held) {
        const to = Math.atan2(x - this.x, z - this.z),
          off = Math.atan2(Math.sin(to - this.turn), Math.cos(to - this.turn));
        this.turn += off * (1 - Math.exp(-dt * 2.5));
      }
      this.x += (x - this.x) * k;
      this.z += (z - this.z) * k;
      if (far < 0.03 || k === 1) this.route.shift();
    }
    this.openDoors();
  }

  // a door on the way opens before one gets there
  openDoors() {
    const { home, route } = this;
    for (const o of home.plan.openings) {
      if (!home.things[o.id]?.parts.some((p) => p.id === 'leaf') || home.state[o.id + '.leaf'] > 0.5) continue;
      const near = Math.hypot(o.at[0] - this.x, o.at[1] - this.z) < 1.4,
        a = o.along === 'x' ? 1 : 0,
        side = [this.x, this.z][a] < o.at[a];
      if (near && route.some((p) => p[a] < o.at[a] !== side)) home.set(o.id, 'leaf', 1);
    }
  }

  get moving() {
    return this.route.length > 0;
  }
}
