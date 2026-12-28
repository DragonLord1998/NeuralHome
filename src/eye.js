// The eye of a visitor. It goes round whoever is at home, stays inside the rooms, and looks for a place from which it sees them well: when they
// begin something, when furniture hides them, and from above when they fall. From far away the home is seen from outside, like a model.
//     const eye = new Eye(home);
//     home.person(places);        in every picture: who is there,
//     eye.step(dt);               then the eye,
//     eye.view(aspect).matrix     and the `view` of home.prepare
import { add, clamp, cross, dot, norm, perspective } from './math.js';

const HIGH = 0.38, // tangent of half the angle that the picture is high
  FIGURE = 1.75, // metres: somebody of this height is seen whole at the start
  FILLS = 0.7, // and this much of the picture is filled
  NEAREST = 0.55, // metres
  FREE = 0.76, // so much of the height of the picture somebody needs who stands there
  EDGE = 0.06, // metres it keeps away from furniture
  THICK = { plant: 0.6, curtain: 1, lamp: 1 }, // how much of their width hides what is behind
  LEAVE = 6.5, // further away than this one is outside
  MODEL = [8, 30], // how far away outside
  ALONE = 4, // seconds after the last turn by hand until it looks for a good place by itself
  LEFT = 1.2, // and until it leaves a view by hand in which somebody is hidden
  LOOKS = 28, // directions it tries,
  QUICK = 16, // and when it has to be quick
  HEIGHTS = [0.06, 0.2, 0.38, 0.56], // and how steeply it looks down from there
  STEEP = [0.7, 0.86], // at somebody who lies also from here: over the edge of a bath one sees more
  SHARES = [1, 0.8, 0.62], // and parts of the way back to the wall
  CROWN = 0.27, // metres from the joint of the head to a little above the hair
  LYING = 0.45, // so steeply one looks best at somebody who lies
  HIDDEN = 1.2, // seconds that somebody may be hidden behind something until it looks for another place
  // Whoever falls, lies on the floor or gets up is looked at from above: the eye does not go down with them
  ABOVE = [1.4, 1.6, 1.2], // metres over the floor, the best first
  STEEPEST = 1.1, // radians,
  PASSING = 1.55, // and on the way from one place to another, where a wall is close
  LOST = 0.1, // seconds between two looks whether such a person is hidden
  SOON = 0.35, // seconds: it looks for a place for where somebody who falls will be then
  LET_GO = 0.25, // seconds after the last turn by hand until it does that
  ASIDE = 2, // so much worse is a view if the eye has to look half a picture past the figure to have the face in it
  BESIDE = 0.08, // metres
  NEARBY = 10, // so much worse is a view if something right in front of the eye fills the picture
  // places of the picture, x and y from -1 to 1, where nothing should stand close to the eye
  FRONT = [-0.92, -0.62, -0.32, 0.32, 0.62, 0.92].flatMap((x) => [-0.75, -0.3, 0.2, 0.6, 0.92].map((y) => [x, y])),
  // what one wants to see of somebody, and how much it matters: the head first and then the middle
  SIGHTS = { head: 3, hips: 3, chest: 2, shin_l: 1, shin_r: 1, foot_l: 1, foot_r: 1 };

const sights = (places) => Object.entries(SIGHTS).flatMap(([role, weight]) => (places[role] ? [[places[role], weight]] : []));

// What has to be in the picture, the most important first: some room above the face, the face, the middle, hands at work, knees, and feet last.
// points: the same as for standing(), head and middle first
function framed(points) {
  const [[head], [hips], ...rest] = points,
    way = head.map((v, i) => v - hips[i]),
    long = Math.hypot(...way) || 1,
    legs = rest
      .filter(([, weight]) => weight <= 1)
      .sort((a, b) => Math.hypot(...a[0].map((v, i) => v - head[i])) - Math.hypot(...b[0].map((v, i) => v - head[i])));
  return [[head.map((v, i) => v + (way[i] / long) * CROWN), 6], ...points.slice(0, 2), ...rest.filter(([, weight]) => weight >= 2), ...legs];
}

// Whom one sees standing there: [place, how much it matters], head first, then the middle, and the legs last. Shoulders and hips on both sides,
// else a cupboard could hide one half of them. hands: where they are at work
export function standing([x, , z], front, up = 0, hands = null) {
  const side = [0.12 * Math.cos(front), -0.12 * Math.sin(front)],
    at = (h, s = 0) => [x + side[0] * s, up + h, z + side[1] * s];
  return [
    [at(1.6), 3],
    [at(0.95), 2],
    ...[1.6, -1.6].flatMap((s) => [
      [at(1.38, s), 1.5],
      [at(0.95, s), 1.5],
    ]),
    ...(hands ? [[hands, 2]] : []),
    [at(0.5, 1), 1],
    [at(0.5, -1), 1],
    [at(0.1, 1), 1],
    [at(0.1, -1), 1],
  ];
}

// where somebody has their hands at work, if that is close to where they are then
const hands = ({ stand, seat = [stand[0], 0, stand[1]], touch, fetch }) =>
  touch && !fetch && Math.hypot(touch[0] - seat[0], touch[2] - seat[2]) < 0.8 ? [touch[0], touch[1] + 0.1, touch[2]] : null;
const atTable = (use) => !!use.seat && !use.lie && !!hands(use);

// The same for the place where somebody will be who uses a thing: use, see docs/format.md
export function using(use) {
  const { stand, seat0, seat = seat0, lie, step } = use;
  if (!seat) return standing([stand[0], 0, stand[1]], stand[2], step?.y || 0, hands(use));
  const [x, y, z, a] = seat,
    at = (ahead, up, side = 0) => [x + Math.sin(a) * ahead + Math.cos(a) * side, Math.max(0.08, up), z + Math.cos(a) * ahead - Math.sin(a) * side];
  if (lie && step)
    // half sitting in the bath, against its end
    return [
      [at(0.3, y + 0.57), 3],
      [at(0, y + 0.1), 3],
      [at(-0.45, y + 0.25, 0.1), 1],
      [at(-0.45, y + 0.25, -0.1), 1],
      [at(-0.92, y + 0.1, 0.1), 1],
      [at(-0.92, y + 0.1, -0.1), 1],
    ];
  if (lie)
    return [
      [at(0.62, y + 0.14), 3],
      [at(0, y + 0.12), 3],
      [at(-0.45, y + 0.1, 0.1), 1],
      [at(-0.45, y + 0.1, -0.1), 1],
      [at(-0.85, y + 0.1, 0.1), 1],
      [at(-0.85, y + 0.1, -0.1), 1],
    ];
  // at a table one wants to see what the hands do, and not the legs under it
  const table = atTable(use),
    legs = table ? 0 : 1;
  return [
    [at(0, y + 0.72), 3],
    [at(0, y + 0.15), table ? 0.5 : 3],
    [at(0.03, y + 0.5, 0.18), 1.5],
    [at(0.03, y + 0.5, -0.18), 1.5],
    ...(table ? [[hands(use), 3]] : []),
    [at(0.45, y + 0.06, 0.1), legs],
    [at(0.45, y + 0.06, -0.1), legs],
    [at(0.5, y - 0.35, 0.1), legs],
    [at(0.5, y - 0.35, -0.1), legs],
  ];
}

export class Eye {
  // home: what createHome gives. aspect: width of the picture as a part of its height
  constructor(home, aspect = 1) {
    Object.assign(this, {
      yaw: 0,
      pitch: 0.06,
      far: 3,
      now: 3,
      back: 3,
      at: [0, 1, 0],
      aside: 0,
      asideTo: 0, // so much of the picture, to the side and from below, is covered by something of the page: the figure stands in the rest
      up: 0,
      upTo: 0,
      level: HEIGHTS[0], // the best angle to look down, for what they do now
      tilt: [0, 0], // so far it looks past the middle of the figure, as parts of the picture, see fitting()
      outside: false,
      alone: ALONE,
      best: null, // { yaw, pitch }: where it goes by itself
      near: Infinity, // no further away than this, or something would be in between
      stays: null, // what somebody does here, if they stay for it, and where one will see them then
      spot: null,
      byHand: false, // the visitor has chosen this view; it is only left when it shows nobody any more, or something new begins
      room: null, // the space the eye has to stay in
      hidden: 0,
      low: false, // it looks at somebody on the floor,
      lost: 0,
      going: [0, 0, 0], // metres a second
      over: ABOVE[0], // from so high
      aspect: 1,
      doors: [],
    });
    this.model = { yaw: 0.5, pitch: 0.95, far: 15 };
    this.enter(home, aspect);
  }

  // into a home, also another one than before
  enter(home, aspect = this.aspect) {
    const { plan } = home;
    this.home = home;
    this.aspect = aspect;
    this.stays = this.spot = null;
    this.rooms = plan.rooms.map((r) => r.box);
    this.spaces = this.rooms.map((_, k) => k);
    for (const { kind, at, along } of plan.openings) {
      if (kind !== 'wide') continue; // a door shuts, and hides whoever is behind it
      const [a, b] = [-0.3, 0.3].map((d) => this.spaceAt(along === 'x' ? [at[0], 0, at[1] + d] : [at[0] + d, 0, at[1]]));
      this.spaces = this.spaces.map((s) => (s === b ? a : s));
    }
    this.gates = plan.openings
      .filter((o) => o.kind !== 'window')
      .map((o) => {
        const half = o.wide / 2 - 0.08,
          deep = o.thick / 2 + 0.2,
          [a, b] = o.along === 'x' ? [half, deep] : [deep, half];
        return { box: [o.at[0] - a, o.at[1] - b, o.at[0] + a, o.at[1] + b], top: o.top - 0.1 };
      });
    const all = [0, 1, 2, 3].map((k) => (k < 2 ? Math.min : Math.max)(...this.rooms.map((b) => b[k])));
    this.middle = [(all[0] + all[2]) / 2, 0.6, (all[1] + all[3]) / 2];
    this.size = Math.hypot(all[2] - all[0], all[3] - all[1]);
    const solid = ([x, y, z, w, h, d, a]) => ({ x, y, z, w: w / 2, h: h / 2, d: d / 2, s: Math.sin(a), c: Math.cos(a) }),
      whole = ({ at: [x, y, z], size: [w, h, d], turn }, k = 1) => [x, y + h / 2, z, w * k, h, d * k, turn];
    this.boxes = plan.things
      .flatMap((t) => t.boxes || [])
      // leaves, curtains and hanging lamps stop nobody, but one cannot look through them
      .concat(plan.things.filter((t) => t.kind in THICK).map((t) => whole(t, THICK[t.kind])))
      .map(solid);
    // a bath, a table or a shelf as a whole: the eye does not go into the empty room between its walls either
    this.taken = this.boxes.concat(plan.things.filter((t) => t.boxes?.length > 1).map((t) => solid(whole(t))));
    this.doors = [];
    this.best = this.room = null;
    const [x, z, turn] = plan.start;
    this.at = [x, 0.95, z];
    this.whole = (h) => FIGURE / (2 * FILLS * h);
    this.far = this.now = this.back = this.whole(this.high(aspect));
    this.pitch = 0.06;
    this.near = Infinity;
    this.byHand = false;
    this.yaw = turn + 0.45;
    const best = this.choose(standing(this.at, turn), turn);
    Object.assign(this, { yaw: best.yaw, pitch: best.pitch });
    this.tilt = [0, 0];
    this.leave(false);
  }

  // What somebody does now: thing and what as in the plan, phase 'in', 'loop', 'out' or 'once'; anything else: nothing, or on the way.
  // The eye looks for a place from which one sees that, and goes there while they still sit down
  watch(thing, what, phase) {
    const use = this.home.things[thing]?.uses.find((u) => u.do === what);
    this.stays = ['in', 'loop', 'once'].includes(phase) ? `${thing} ${what}` : null;
    this.spot = use && (phase === 'in' || phase === 'once') ? using(use) : null;
    this.work = use && this.stays ? hands(use) : null;
    this.level = use && atTable(use) ? HEIGHTS[1] : HEIGHTS[0]; // at what lies on a table it looks down a little
  }

  // may the eye be here?
  free([x, y, z]) {
    if (y < 0.12 || y > 2.4) return false;
    const inside = (b, m) => x > b[0] + m && x < b[2] - m && z > b[1] + m && z < b[3] - m;
    return this.rooms.some((b) => inside(b, 0.1)) || this.gates.some((g) => y < g.top && inside(g.box, 0));
  }

  // furniture is no wall, but nobody looks out of a cupboard, nor from under a table
  within([x, y, z]) {
    return this.taken.some((b) => {
      const p = x - b.x,
        q = z - b.z;
      return Math.abs(y - b.y) < b.h + EDGE && Math.abs(p * b.c - q * b.s) < b.w + EDGE && Math.abs(p * b.s + q * b.c) < b.d + EDGE;
    });
  }

  // how far one sees from a place in this direction, up to `most`: until furniture, an open door or a wall is in the way
  sees(from, way, most, boxes) {
    let far = most;
    for (const b of boxes) {
      const p = from[0] - b.x,
        q = from[2] - b.z,
        o = [p * b.c - q * b.s, from[1] - b.y, p * b.s + q * b.c],
        w = [way[0] * b.c - way[2] * b.s, way[1], way[0] * b.s + way[2] * b.c],
        half = [b.w, b.h, b.d];
      let near = 0,
        end = far;
      for (let k = 0; k < 3 && near < end; k++) {
        const v = Math.abs(w[k]) < 1e-9 ? 1e-9 : w[k],
          a = (-half[k] - o[k]) / v,
          e = (half[k] - o[k]) / v;
        near = Math.max(near, Math.min(a, e));
        end = Math.min(end, Math.max(a, e));
      }
      if (near < end) far = near;
    }
    for (let t = 0.1; t < far; t += 0.1) if (!this.open(add(from, way, t))) return t;
    return far;
  }

  // is there air, and no wall?
  open([x, y, z]) {
    return (
      this.rooms.some((b) => x > b[0] && x < b[2] && z > b[1] && z < b[3]) ||
      this.gates.some(({ box: b, top }) => y < top && x > b[0] && x < b[2] && z > b[1] && z < b[3])
    );
  }

  // Which part of somebody is seen from there, 0 to 1. points: [place, how much it matters]
  shows(eye, points, boxes) {
    let seen = 0,
      all = 0;
    for (const [p, weight] of points) {
      const way = p.map((v, k) => v - eye[k]),
        far = Math.max(1e-6, Math.hypot(...way)),
        most = Math.max(0, far - 0.12); // what one leans on is no obstacle
      all += weight;
      if (
        this.sees(
          eye,
          way.map((v) => v / far),
          most,
          boxes,
        ) >= most
      )
        seen += weight;
    }
    return seen / all;
  }

  // the same number for places in one room, or in rooms without a door in between; -1: in a doorway
  spaceAt([x, , z]) {
    const k = this.rooms.findIndex((b) => x > b[0] && x < b[2] && z > b[1] && z < b[3]);
    return k < 0 ? k : this.spaces[k];
  }

  around(at) {
    return [...this.boxes, ...this.doors].filter((b) => Math.hypot(b.x - at[0], b.z - at[2]) < this.far + 1.2);
  }

  // how far back it can go in this direction, up to `most`; 0: there is no good place at all
  // `space`: it has to stay in there, and not go out through a door or onto the balcony
  reach(out, most, step = 0.05, at = this.at, space = null) {
    let far = 0,
      inside = false;
    for (let t = step; t <= most + 1e-3; t += step) {
      const p = add(at, out, t);
      if (!this.free(p)) break;
      if (space !== null) {
        const here = this.spaceAt(p);
        if (here !== space && (inside || here >= 0)) break;
        inside ||= here === space;
      }
      if (t >= NEAREST && !this.within(p)) far = t;
    }
    return far;
  }

  // the same for an eye that stays so high over the floor: the closer it is, the more steeply it looks down
  above(high) {
    for (let far = this.now; far > NEAREST; far *= 0.9) {
      const pitch = this.down(high, this.at, far, PASSING);
      if (this.reach(this.away({ yaw: this.yaw, pitch }), far, 0.1, this.at, this.room) > far - 0.11) return far;
    }
    return 0;
  }

  // Everything about one picture: the eye on this side of what it looks at, so far away. aside, up: the part of the picture that a sheet covers,
  // so the figure stands in the middle of the rest. The eye turns for that and stays where it is: lower, it would look at the edge of a table
  look(at, out, far, aside = this.asideTo, up = this.upTo) {
    const high = this.high(this.aspect),
      ahead = out.map((v) => -v),
      right = norm(cross(ahead, [0, 1, 0]));
    return this.tilted({ eye: add(at, out, far), ahead, right, above: cross(right, ahead), high, aspect: this.aspect }, [aside, -up]);
  }

  // How many times as far away it stands because a sheet covers the lower part of the picture, so that whoever is there fits into the rest from head to
  // foot. A bar covers only a little: for that it stays where it is
  wider() {
    return this.upTo > 0.2 ? FREE / Math.max(0.3, 0.83 - this.upTo) : 1;
  }

  // The same eye, looking a little to the side and upwards: by so many halves of the picture
  tilted(v, [x, y]) {
    const ahead = Eye.ray(v, x, y),
      right = norm(cross(ahead, [0, 1, 0]));
    return { ...v, ahead, right, above: cross(right, ahead) };
  }

  // How far it has to look past the middle of the figure so that what matters is in the picture. Where a wall leaves no room to go further back,
  // the first of the points come first: there is always a face, with some room above it
  fitting(v, points, aside = this.asideTo, up = this.upTo) {
    const from = [-0.9, -0.76 + 2 * up],
      to = [0.9 - 2 * aside, 0.9];
    let tilt = [0, 0];
    for (let k = 0; k < 3; k++) {
      const { eye, ahead, right, above, high, aspect } = this.tilted(v, tilt),
        seen = points.map(([p]) => {
          const way = p.map((c, i) => c - eye[i]),
            deep = Math.max(0.05, dot(way, ahead)) * high;
          return [dot(way, right) / deep / aspect, dot(way, above) / deep];
        });
      tilt = tilt.map((old, i) => {
        let [least, most] = [-Infinity, Infinity];
        for (const p of seen) {
          const [a, b] = [p[i] - to[i], p[i] - from[i]];
          if (a > most || b < least) {
            least = most = a > most ? most : least; // not everything fits: as far towards it as the others allow
            break;
          }
          [least, most] = [Math.max(least, a), Math.min(most, b)];
        }
        return clamp(old + clamp(0, least, most), -1.2, 1.2);
      });
    }
    return tilt;
  }

  // how much of what matters is not in the picture at all. The bar covers a little of it below
  outsideOf({ eye, ahead, right, above, high, aspect }, points) {
    let all = 0;
    for (const [p, weight] of points) {
      const way = p.map((c, i) => c - eye[i]),
        deep = Math.max(0.05, dot(way, ahead)) * high,
        y = dot(way, above) / deep;
      if (Math.abs(dot(way, right)) > 0.95 * deep * aspect || y > 0.95 || y < -0.8) all += weight;
    }
    return all;
  }

  // how steeply it looks down at a place when it is so high over the floor and so far away
  down(high, at, far, most = STEEPEST) {
    return clamp(Math.asin(clamp((high - at[1]) / Math.max(far, NEAREST), -1, 1)), 0, most);
  }

  // metres over the floor, now
  get height() {
    return this.at[1] + this.back * Math.sin(this.pitch);
  }

  // places for the eye all round somebody: back to the wall, and a part of the way
  *places(at, low, flat) {
    const looks = low ? QUICK : LOOKS;
    for (const high of low ? ABOVE : flat ? [...HEIGHTS, ...STEEP] : HEIGHTS) {
      for (let k = 0; k < looks; k++) {
        const yaw = this.yaw + ((k - looks / 2) / looks) * 2 * Math.PI;
        if (low) {
          for (const share of SHARES) {
            const far = this.far * share,
              pitch = this.down(high, at, far),
              out = this.away({ yaw, pitch });
            if (this.reach(out, far, 0.15, at) > far - 0.16) yield { yaw, pitch, out, far, high };
          }
          continue;
        }
        const out = this.away({ yaw, pitch: high }),
          whole = this.reach(out, this.far, 0.15, at);
        for (const share of whole ? SHARES : []) {
          const far = whole * share;
          if (far >= NEAREST && (share === 1 || far >= 0.45 * this.far)) yield { yaw, pitch: high, out, far };
        }
      }
      if (low) yield null; // is there a good one already?
    }
  }

  // The best place for the eye: in the same room, with nothing between it and head, middle and feet, nothing large in the foreground; of
  // several such places the one that is close to where it is now, rather from the front.
  // low: the middle of somebody who falls, lies on the floor or gets up. Then the way there counts too, as nothing waits until the eye has arrived
  choose(points, front, low = null) {
    const at = low || points[1][0],
      space = this.spaceAt(at),
      boxes = this.around(at),
      main = points.filter(([, weight]) => weight > 1),
      frame = low ? points : framed(points),
      lying = low || Math.abs(points[0][0][1] - points[1][0][1]) < 0.3,
      flat = lying || Math.abs(points.at(-1)[0][1] - points[1][0][1]) < 0.3, // the legs, at least, as in a bath
      now = add(at, this.away(this), this.back),
      body = points[0][0].map((v, i) => v - points[1][0][i]);
    let best = { yaw: this.yaw, pitch: this.pitch, near: this.near, over: this.over },
      most = -1e9;
    for (const place of this.places(at, low, flat)) {
      if (!place && best.all) break;
      if (!place) continue;
      const { yaw, pitch, out, far, high: over } = place,
        eye = add(at, out, far);
      if (this.within(eye)) continue;
      const up = (body[0] * Math.sin(yaw) + body[2] * Math.cos(yaw)) / (Math.hypot(body[0], body[2]) || 1), // from the feet one sees no face
        face = lying ? 2.5 * Math.min(0, up + 0.3) : front === null ? 0 : 0.9 * Math.cos(yaw - front - 0.5 * Math.sign(Math.sin(yaw - front))),
        steep = low ? 1.5 * Math.abs(over - ABOVE[0]) : flat ? 1.5 * Math.abs(pitch - LYING) : 1.2 * Math.abs(pitch - this.level);
      let score =
        (1.4 * far) / this.far -
        3 * Math.max(0, 0.6 - far / this.far) +
        face * (low ? 0.4 : 1) -
        steep -
        0.22 * Math.hypot(...eye.map((v, i) => v - now[i])) -
        (low ? 0.4 : 0.12) * Math.abs(yaw - this.yaw);
      if (space >= 0 && this.spaceAt(eye) !== space) score -= 4;
      let v = this.look(at, out, far);
      if (!low) {
        const past = this.fitting(v, frame);
        v = this.tilted(v, past);
        score -= ASIDE * Math.hypot(...past); // the figure would stand at the edge of the picture
      }
      const close = 0.65 * far,
        missing = this.outsideOf(v, frame);
      score -= (low ? 0.8 : 0.35) * missing;
      if (score + 6 < most) continue; // whatever is seen from there, it cannot win
      // also from a little to the left and to the right: right at the edge of a cupboard one step would hide everything
      const seen = Math.min(...(low ? [0] : [-BESIDE, BESIDE]).map((d) => this.shows(add(v.eye, v.right, d), points, boxes)));
      score += 6 * seen;
      if (low) score -= 4 * (1 - this.shows(v.eye, main, boxes)); // of somebody who falls one wants to see head and body
      if (score < most) continue;
      for (const [x, y] of FRONT) score -= (NEARBY / FRONT.length) * (1 - this.sees(v.eye, Eye.ray(v, x, y), close, boxes) / close);
      for (const t of low && score > most ? [0.35, 0.7] : []) {
        const half = this.away({ yaw: this.yaw + (yaw - this.yaw) * t, pitch: this.pitch + (pitch - this.pitch) * t });
        score -= 1.5 * (1 - this.shows(add(at, half, this.reach(half, far, 0.15, at) || NEAREST), points, boxes));
      }
      if (score > most) [best, most] = [{ yaw, pitch, near: far, over: over ?? this.over, all: seen > 0.99 && !missing }, score];
    }
    return best;
  }

  // Whoever is there, as the eye sees them: `at`, what it goes round, and points(), what should be seen of them
  figure(low) {
    const { places } = this.home;
    if (!places?.hips) return null;
    const { hips, head = hips, thigh_l: l, thigh_r: r } = places,
      share = low ? 0.5 : 0.1; // the head of somebody on the floor is as far from the hips as the feet are
    return {
      at: hips.map((v, i) => v * (1 - share) + head[i] * share),
      front: l && r ? Math.atan2(r[2] - l[2], l[0] - r[0]) : null, // the way they look: across the line between the hips
      points: () => (!low && this.spot) || sights(places),
    };
  }

  // Time goes on by dt seconds, once in every picture, after home.person(). low: whoever is there falls, lies on the floor or gets up
  step(dt, low = false) {
    const soft = (k) => 1 - Math.exp(-dt * k),
      figure = this.figure(low),
      at = figure?.at,
      { stays } = this,
      { height } = this;
    this.doors = openDoors(this.home);
    this.home.outside = this.outside ? this.middle : null;
    if (at) {
      const from = this.last || at;
      this.going = this.going.map((v, i) => v + ((at[i] - from[i]) / Math.max(dt, 1e-3) - v) * soft(12));
      this.last = at;
      this.at = this.at.map((v, i) => v + (at[i] - v) * soft(5));
    }
    this.alone += dt;
    this.since = (this.since || 0) + dt;
    if (figure && stays !== this.stayed && stays) this.byHand = false; // something new begins
    this.floor(dt, low && figure);
    // Whoever goes through a door is followed with the eyes first; then the eye comes along and stays in that room
    const space = this.spaceAt(this.at);
    if (space >= 0) {
      if (this.spaceAt(add(this.at, this.away(this), this.back)) === space) this.room = space;
      else if (this.room !== space) this.room = null;
    }
    if (figure && !this.low && this.alone > (this.byHand ? LEFT : ALONE) && this.since > 0.4 && !this.outside) {
      const points = figure.points(),
        eye = add(this.at, this.away(this), this.back),
        settled = !this.byHand && stays !== this.stayed && (stays || this.near < Infinity || this.pitch > HEIGHTS[1]);
      if (this.best === null) {
        const lost = this.shows(eye, points, this.around(this.at)) < 0.7 || (space >= 0 && this.spaceAt(eye) !== space);
        this.hidden = lost ? this.hidden + this.since : 0;
      }
      if (settled || this.hidden > HIDDEN) {
        this.best = this.choose(points, stays ? figure.front : null);
        this.near = stays ? this.best.near : Infinity; // on the way it may stay as far behind as there is room
        this.hidden = -HIDDEN; // time to get there
        this.byHand = false;
      }
      this.stayed = stays;
      this.since = 0;
    }
    // the height counts, not the angle: else it would sink with them
    if (this.alone > LET_GO) this.over = clamp(this.over, Math.min(...ABOVE), Math.max(...ABOVE));
    const high = height + (this.over - height) * soft(7);
    if (this.low) this.pitch = this.down(high, this.at, this.back, PASSING);
    if (this.best) {
      this.yaw += (this.best.yaw - this.yaw) * soft(this.low ? 5 : 1.8);
      if (this.low) this.best.pitch = this.pitch;
      this.pitch += (this.best.pitch - this.pitch) * soft(1.8);
      if (Math.abs(this.best.yaw - this.yaw) + Math.abs(this.best.pitch - this.pitch) < 0.01) this.best = null;
    }
    this.now += (Math.min(this.far * this.wider(), this.near) - this.now) * soft(this.byHand || this.alone < 1 ? 9 : this.low ? 7 : 2.5); // a fall is over in a second
    this.aside += (this.asideTo - this.aside) * soft(7);
    this.up += (this.upTo - this.up) * soft(7);
    const free = (this.low ? this.above(high) : this.reach(this.away(this), this.now, 0.05, this.at, this.room)) || NEAREST;
    // quickly in front of a wall, slowly back again
    this.back += (free - this.back) * soft(free < this.back ? 18 : 4);
    const whole = figure && !this.low && !this.outside && this.home.places.head,
      to = whole
        ? this.fitting(
            this.look(this.at, this.away(this), this.back, this.aside, this.up),
            framed([...sights(this.home.places), ...(this.work ? [[this.work, 2]] : [])]),
            this.aside,
            this.up,
          )
        : [0, 0];
    this.tilt = this.tilt.map((v, i) => v + (to[i] - v) * soft(4));
  }

  // Somebody falls, lies on the floor or gets up: the eye stays above them, and goes where it sees them well. figure: null if nobody does
  floor(dt, figure) {
    const low = !!figure && !this.outside;
    if (low !== this.low) {
      this.low = low;
      this.near = Infinity;
      this.lost = LOST;
      if (low) Object.assign(this, { best: null, over: ABOVE[0] });
    }
    this.lost += dt;
    if (!low || this.alone < LET_GO || this.lost < LOST) return;
    this.lost = 0;
    const soon = (p) => [p[0] + SOON * this.going[0], p[1], p[2] + SOON * this.going[2]],
      points = figure.points(),
      at = soon(this.at),
      boxes = this.around(at),
      o = this.best ? { yaw: this.best.yaw, pitch: this.down(this.over, at, this.best.near) } : this,
      v = this.look(at, this.away(o), this.best ? this.best.near : this.back),
      // where they are now, and where that is on the floor: somebody who falls is there in a moment
      all = [...points, ...points.map(([p, weight]) => [soon([p[0], Math.min(p[1], 0.15), p[2]]), weight])],
      most = all.filter(([, weight]) => weight > 1),
      room = this.best || this.height > this.over - 0.3; // for the eye above them. In a curtain there is none, and it looks for another place
    if (room && this.shows(v.eye, most, boxes) > 0.99 && !this.outsideOf(v, most.slice(0, most.length / 2))) return;
    this.best = this.choose(all, null, at);
    if (!this.best.all) this.lost = -LOST; // there is nothing better for the moment, but they still move
    this.near = this.best.near;
    this.over = this.best.over;
    this.byHand = false;
  }

  away({ yaw, pitch }) {
    return [Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)];
  }

  // a narrow picture, a phone held upright, sees more upwards and downwards instead of less to the sides
  high(aspect) {
    return (this.outside ? 0.3 : HIGH) * Math.max(1, 0.95 / aspect) ** (this.outside ? 1 : 0.45);
  }

  // the picture as it is now
  view(aspect) {
    this.aspect = aspect;
    const out = this.away(this.outside ? this.model : this),
      far = this.outside ? (this.model.far * this.size) / 11.5 : this.back,
      v = this.look(this.outside ? this.middle : this.at, out, far, this.aside, this.up);
    const w = this.outside ? v : this.tilted(v, this.tilt);
    return { ...w, matrix: perspective(w.eye, w.ahead, w.high, aspect, this.outside ? 0.5 : 0.05) };
  }

  // the way into the picture at a point: x, y from -1 to 1, y upwards
  static ray(v, x, y) {
    return norm(add(add(v.ahead, v.right, x * v.high * v.aspect), v.above, y * v.high));
  }

  turn(dx, dy) {
    this.mine();
    if (this.low) this.over = clamp(this.over + dy * this.back, 0.3, 2.2);
    const o = this.outside ? this.model : this;
    o.yaw -= dx;
    o.pitch = this.outside ? clamp(o.pitch + dy, 0.35, 1.45) : clamp(o.pitch + dy, -0.5, 1.2);
  }

  // from now on the visitor decides
  mine() {
    if (this.near < Infinity) this.far = this.now;
    Object.assign(this, { alone: 0, best: null, near: Infinity, byHand: true });
  }

  closer(k) {
    this.mine();
    if (this.outside) {
      this.model.far /= k;
      if (this.model.far < MODEL[0]) this.leave(false);
      this.model.far = clamp(this.model.far, MODEL[0], MODEL[1]);
    } else {
      this.far = Math.max(NEAREST, this.far / k);
      if (this.far > LEAVE) this.leave(true);
    }
  }

  leave(on) {
    if (on === this.outside) return;
    this.outside = on;
    if (on) Object.assign(this.model, { yaw: this.yaw, far: 15 });
    else {
      this.yaw = this.model.yaw;
      this.pitch = 0.12;
      this.far = 3.4;
      this.now = this.back = LEAVE;
    }
    this.left?.(on);
  }
}

// doors that stand open, as boxes: one cannot look through them
function openDoors(home) {
  return home.plan.things.flatMap((t) => {
    const leaf = t.kind === 'door' && t.parts.find((p) => p.id === 'leaf' && p.kind === 'hinge'),
      open = leaf && home.at(t.id, 'leaf');
    if (!leaf || open < 0.05) return [];
    const [px, , pz] = leaf.pivot,
      along = Math.abs(t.at[0] - px) > Math.abs(t.at[2] - pz) ? [Math.sign(t.at[0] - px), 0] : [0, Math.sign(t.at[2] - pz)],
      a = leaf.from + (leaf.to - leaf.from) * open,
      x = along[0] * Math.cos(a) + along[1] * Math.sin(a),
      z = along[1] * Math.cos(a) - along[0] * Math.sin(a),
      w = t.size[0] / 2;
    return [{ x: px + x * w, y: t.size[1] / 2, z: pz + z * w, w, h: t.size[1] / 2, d: 0.03, s: -z, c: x }];
  });
}
