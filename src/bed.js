// The blanket of a bed when somebody is there. A wide one is turned back to the far side, so that the near half of the bed is free for whoever
// gets in; it touches them only while it covers them, up to the chest, and their arms stay on top. On a narrow bed one lies on it.
// Until look() has been called for the first time it is a blanket like any other (blanket.js), which folds back over the foot of the bed.
import { Blanket, NX, NZ } from './blanket.js';
import { personOf } from './person.js';

const WIDE = 1.3, // metres: on a narrower bed there is no room for it beside somebody
  FREE = 0.02, // how far over the middle of the bed it is folded, away from whoever gets in
  ROUND = [0.028, 0.05], // radius of the fold when it lies, and how much more on the way
  STEEP = 1.1, // a blanket does not fall into the valley between two legs; it falls off so steeply
  CELLS = 36, // places at which its height over somebody is known, across the bed and along it
  ROOM = 0.012, // metres between somebody and its points: it is drawn between them, and toes need a little more room than the points do
  LEAST = 0.022, // metres above the mattress: thin cloth that lies lower shimmers through the sheet
  HOLD = 0.03, // so firmly it stays where it was put
  ARM = 0.09, // how thick an arm is, as a part of the way from the hips to the neck
  HAND = 0.17, // metres
  ARMS = ['_l', '_r'].flatMap((s) => [
    ['upper_arm' + s, 'forearm' + s],
    ['forearm' + s, 'hand' + s],
  ]),
  ON_TOP = /^(head|upper_arm|forearm|hand)/, // these are not under it
  clamp01 = (v) => Math.max(0, Math.min(1, v));

export class BedBlanket extends Blanket {
  fold = null; // { side, a, b, z0, z1 }: where the fold is at the beginning and in the end, counted towards `side`, and its upper edge
  aside = 0; // it lies folded over to the other side: 1 or -1 is where the free half is
  arms = [];
  shape = null; // how it lies on whoever is there, see lay()

  // Who is in the room: joints by their roles, or null. `who` is undefined before that, also while the blanket is being made
  look(places) {
    this.who = null;
    if (!places?.hips) return;
    const hips = this.own(places.hips);
    if (Math.abs(hips[0]) < this.w / 2 + 0.6 && Math.abs(hips[2]) < this.d / 2 + 0.4) this.who = { places, hips };
  }

  // does it lie on somebody, or is it on its way there or from there?
  get covers() {
    return !!this.who && (this.mode === 'over' || (this.go < 1 && this.mode === 'open'));
  }

  // the middle of both hands of whoever is there, a little beyond the wrists, and how far a hand reaches
  get hands() {
    const { places } = this.who;
    return ['_l', '_r'].flatMap((s) => {
      const hand = places['hand' + s],
        arm = places['forearm' + s] || hand;
      return hand ? [...hand.slice(0, 3).map((v, k) => v + (v - arm[k]) * 0.35), HAND] : [0, -9, 0, HAND];
    });
  }

  want(mode, seconds = 1.3) {
    if (mode === this.mode) return;
    const { who, aside, head } = this,
      edge = this.wide / 2,
      upper = this.p[2],
      covers = mode === 'over' && who;
    if (mode === 'open' && who && !aside) {
      if (this.w < WIDE) return;
      const side = Math.sign(who.hips[0]) || 1;
      this.fold = { side, a: edge, b: -FREE, z0: upper, z1: upper };
      this.aside = side;
    } else if (aside && mode !== 'open') {
      const chest = who && this.own(who.places.chest || who.places.hips)[2] + 0.02;
      this.fold = { side: aside, a: -FREE, b: edge, z0: upper, z1: covers ? Math.max(head - 0.1, Math.min(head + 0.16, chest)) : head };
      this.aside = 0;
    } else {
      if (covers && this.w < WIDE) return;
      this.fold = null;
    }
    super.want(mode, seconds);
  }

  // body: only used before look() has said who is there; later only somebody who lies under the blanket is felt by it
  step(dt, body) {
    const { who } = this;
    if (who === undefined) return super.step(dt, body);
    this.arms = [];
    if (!this.covers) return super.step(dt, null);
    const { places } = who,
      thick = ARM * Math.hypot(...places.hips.map((v, k) => v - (places.neck || places.head || places.chest || places.hips)[k]));
    for (const [a, b] of ARMS) if (places[a] && places[b]) this.arms.push([this.own(places[a]), this.own(places[b]), thick]);
    super.step(dt, personOf(Object.fromEntries(Object.entries(places).filter(([role]) => !ON_TOP.test(role)))));
  }

  touched(body) {
    super.touched(body);
    if (this.who === undefined) return;
    const { rods } = this;
    for (let m = 0; m < rods.length; m += 11) for (const k of [6, 7, 8, 9, 10]) rods[m + k] += k === 7 || k === 9 ? -ROOM : ROOM;
  }

  // Turned over like the page of a book: the fold goes across the bed, and what lies beyond it comes after. Later it stays as it was put
  lead() {
    const covers = this.mode === 'over' && this.who && !this.held;
    if (!this.fold || (this.go >= 1 && !covers)) return super.lead();
    const { p, q, layer, go } = this,
      { side, a, b, z0, z1 } = this.fold,
      t = go * go * (3 - 2 * go),
      f = a + (b - a) * t,
      r = ROUND[0] + ROUND[1] * Math.sin(Math.PI * t),
      z = z0 + (z1 - z0) * t,
      firm = go < 1 ? 0.35 * Math.min(1, go * 5) : HOLD;
    if (!this.shape || this.awake % 8 === 0) this.shape = this.rods.length ? lay(this) : null;
    for (let j = 0; j < NZ; j++) {
      for (let i = 0; i < NX; i++) {
        const u = (i / (NX - 1) - 0.5) * this.wide * side,
          s = go < 1 ? u - f : 0, // beyond the fold
          k = j * NX + i,
          o = 3 * k;
        let x = u,
          y = 0;
        if (s > Math.PI * r) ((x = f - s + Math.PI * r), (y = 2 * r));
        else if (s > 0) ((x = f + r * Math.sin(s / r)), (y = r * (1 - Math.cos(s / r))));
        const to = this.lies(x, j * this.dz, z, side);
        to[1] += y;
        layer[k] = s > (Math.PI / 2) * r ? 1 : 0;
        for (let c = 0; c < 3; c++) {
          const d = (to[c] - p[o + c]) * firm;
          p[o + c] += d;
          q[o + c] += d * 0.9;
        }
      }
    }
  }

  // Where a point of it belongs: u across the bed, counted from the middle towards `side`, and v along the bed, from its upper edge at z, both
  // in metres of its own length. It lies on whoever is there, so it does not reach as far as on the empty bed
  lies(u, v, z, side) {
    const { shape, w, d, top } = this;
    let x = u;
    if (shape) {
      x = after((side > 0 ? shape.rows : shape.back)[shape.row(z + v)], shape.sx, u + w / 2) - w / 2;
      const way = shape.columns[shape.column(x * side)],
        begin = way[shape.row(z)] + (z + d / 2 - shape.row(z) * shape.sz);
      v = after(way, shape.sz, begin + v) - d / 2 - z;
    }
    const over = Math.max(0, Math.abs(x) - w / 2 + 0.02), // hangs down beside the bed
      foot = Math.max(0, z + v - d / 2 + 0.02); // and at its foot
    return [
      side * (over ? Math.sign(x) * (w / 2 - 0.02 + over * 0.25) : x),
      top + 0.025 + (shape && !over ? shape.high(x * side, z + v) : 0) - Math.min(Math.max(over, foot), 0.3) * 0.9,
      foot ? d / 2 - 0.02 + foot * 0.25 : z + v,
    ];
  }

  // arms lie on it
  meet() {
    super.meet();
    if (this.who === undefined) return;
    const { p, q, top, w, d } = this;
    for (let o = 0; o < p.length; o += 3)
      if (Math.abs(p[o]) < w / 2 - 0.06 && Math.abs(p[o + 2]) < d / 2 - 0.08) p[o + 1] = Math.max(p[o + 1], top + LEAST);
    for (const [a, b, r] of this.arms) {
      const ux = b[0] - a[0],
        uy = b[1] - a[1],
        uz = b[2] - a[2],
        long = ux * ux + uz * uz + 1e-9;
      for (let o = 0; o < p.length; o += 3) {
        const t = clamp01(((p[o] - a[0]) * ux + (p[o + 2] - a[2]) * uz) / long),
          dx = p[o] - a[0] - ux * t,
          dz = p[o + 2] - a[2] - uz * t,
          flat = dx * dx + dz * dz;
        if (flat > r * r) continue;
        const low = Math.max(top + LEAST, a[1] + uy * t - Math.sqrt(r * r - flat));
        if (p[o + 1] > low) ((q[o + 1] += (low - p[o + 1]) * 0.9), (p[o + 1] = low));
      }
    }
  }
}

// How a blanket lies on whoever is there: high(x, z) is its height over the mattress; rows, back and columns say how much of its own length it
// needs to get somewhere, across the bed from one side and from the other, and along it
function lay({ w, d, top, rods }) {
  const n = CELLS + 1,
    sx = w / CELLS,
    sz = d / CELLS,
    h = new Float32Array(n * n),
    floor = top + 0.025;
  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const x = i * sx - w / 2,
        z = j * sz - d / 2;
      for (let m = 0; m < rods.length; m += 11) {
        const [ax, ay, az, bx, by, bz, r] = rods.subarray(m, m + 7),
          ux = bx - ax,
          uz = bz - az,
          t = clamp01(((x - ax) * ux + (z - az) * uz) / (ux * ux + uz * uz + 1e-9)),
          flat = (x - ax - ux * t) ** 2 + (z - az - uz * t) ** 2;
        if (flat < r * r) h[j * n + i] = Math.max(h[j * n + i], ay + (by - ay) * t + Math.sqrt(r * r - flat) - floor);
      }
    }
  }
  // from the high places it goes down evenly, forwards and back through the table
  const fall = (k, from, long) => (h[k] = Math.max(h[k], h[from] - STEEP * long)),
    cross = Math.hypot(sx, sz);
  for (const way of [1, -1]) {
    for (let a = 0; a < n; a++) {
      for (let b = 0; b < n; b++) {
        const [j, i] = way > 0 ? [a, b] : [n - 1 - a, n - 1 - b],
          k = j * n + i,
          [left, up, right] = [i - way >= 0 && i - way < n, j - way >= 0 && j - way < n, i + way >= 0 && i + way < n];
        if (left) fall(k, k - way, sx);
        if (up) fall(k, k - way * n, sz);
        if (left && up) fall(k, k - way * n - way, cross);
        if (right && up) fall(k, k - way * n + way, cross);
      }
    }
  }
  const range = Array.from({ length: n }, (_, a) => a),
    threads = (size, height) =>
      range.map((a) =>
        lengths(
          range.map((b) => height(a, b)),
          size,
        ),
      ),
    near = (v, size, half) => Math.max(0, Math.min(CELLS, (v + half) / size));
  return {
    sx,
    sz,
    rows: threads(sx, (j, i) => h[j * n + i]),
    back: threads(sx, (j, i) => h[j * n + CELLS - i]),
    columns: threads(sz, (i, j) => h[j * n + i]),
    row: (z) => Math.round(near(z, sz, d / 2)),
    column: (x) => Math.round(near(x, sx, w / 2)),
    high(x, z) {
      const i = near(x, sx, w / 2),
        j = near(z, sz, d / 2),
        a = Math.min(CELLS - 1, Math.floor(i)),
        b = Math.min(CELLS - 1, Math.floor(j)),
        k = b * n + a,
        [u, v] = [i - a, j - b];
      return (h[k] * (1 - u) + h[k + 1] * u) * (1 - v) + (h[k + n] * (1 - u) + h[k + n + 1] * u) * v;
    },
  };
}

// a thread that lies on something: how much of it is used up at each of these heights, which are `size` apart
function lengths(heights, size) {
  const out = new Float32Array(heights.length);
  for (let k = 1; k < heights.length; k++) out[k] = out[k - 1] + Math.hypot(size, heights[k] - heights[k - 1]);
  return out;
}

// and the other way round: how far along the bed it has come after so many metres of its own length
function after(way, size, length) {
  const n = way.length - 1;
  if (length >= way[n]) return n * size + length - way[n];
  let k = 0;
  while (way[k + 1] < length) k++;
  return (k + Math.max(0, length - way[k]) / (way[k + 1] - way[k])) * size;
}
