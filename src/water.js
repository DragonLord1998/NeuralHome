// The water of a home as others can use it: what runs from where to where, what stands how high, and what rubs somebody dry.
// python/neuralhome/water.py does the same for those without a page.
import { clamp } from './math.js';

const G = 9.81,
  TAP = { speed: 0.9, flow: 11.4 }, // metres a second where it comes out, litres a minute when it is quite open
  SHOWER = { speed: 2.6, flow: 9, wider: 0.5 }, // and how much of its radius it gets wider in every second it falls
  FILLS = 0.011, // metres a second: many times faster than the tap could, nobody has to wait for a bath
  RUNS = 0.03, // when somebody lies down in it, and when it runs out
  STAYS = 25, // seconds until it runs out after the last one has left
  BRIM = 0.07, // metres above a full bath: there it runs over
  RISES = 0.25, // metres a second at most, so nothing jumps when somebody gets in
  ROUND = 0.11, // corners of the bath
  SLICES = 5,
  TOWEL = { fills: 0.4, rubs: 20, dries: 1800 }; // part of a towel that one wet person fills, seconds for it, seconds until it is dry again

const lerp = (a, b, u) => a + (b - a) * u;

export class Water {
  constructor(home) {
    const { taps = [], shower, bath, towel } = home.plan.water;
    Object.assign(this, { home, taps, shower, bath, towel });
    this.warmth = {};
    for (const t of [...taps, shower]) if (t) this.warmth[`${t.thing}.${t.part}`] = t.warmth ?? 36;
    this.height = home.level; // of the bath, with somebody in it; home.level is without
    this.bathed = bath ? this.warmth[`${taps[bath.tap].thing}.${taps[bath.tap].part}`] : 0;
    this.dry = 1; // the towel
    this.wet = 0; // 0 to 1: whoever is there has been under water and not been dried since
    this.idle = 0;
    this.streams = [];
  }

  step(dt) {
    this.fill(dt);
    this.rise(dt);
    this.run();
    this.rub(dt);
  }

  // everything there is now: metres, litres a minute, degrees Celsius
  now() {
    return structuredClone({ streams: this.streams, still: this.still(), rubs: this.rubs() });
  }

  // ---- what runs ----
  run() {
    const { home, shower } = this,
      out = (this.streams = []);
    this.taps.forEach((t, k) => {
      const on = home.at(t.thing, t.part),
        deep = k === this.bath?.tap ? Math.max(t.low, this.height) : t.low;
      if (on > 0.02) out.push(this.fall(t, on, deep, TAP, (v) => Math.sqrt((TAP.flow * on) / 60000 / Math.PI / v)));
    });
    const on = shower ? home.at(shower.thing, shower.part) : 0;
    if (on > 0.02)
      out.push(this.fall(shower, on, this.bath ? this.height : 0, SHOWER, (v) => shower.wide * (1 + (SHOWER.wider * (v - SHOWER.speed)) / G)));
  }

  fall(t, on, deep, { speed, flow }, wide) {
    const [x, y, z] = t.at,
      low = lerp(y, deep, Math.min(on * 3, 1)), // it takes a moment to get down
      fast = (h) => Math.sqrt(speed ** 2 + 2 * G * (y - h)),
      meets = this.meet(x, z, y, low, wide(fast(low)));
    return {
      ...{ thing: t.thing, part: t.part, from: [x, y, z], to: [x, low, z], radius: [wide(speed), wide(fast(low))] },
      ...{ flow: flow * on, speed, warmth: this.warmth[`${t.thing}.${t.part}`], meets },
    };
  }

  // the highest place of somebody under it
  meet(x, z, top, low, wide) {
    let best = null;
    for (const { role, from, to, radius } of this.home.someone?.solid || []) {
      for (let k = 0; k < SLICES; k++) {
        const [a, b, c] = from.map((v, i) => lerp(v, to[i], k / (SLICES - 1))),
          far = Math.max(0, Math.hypot(a - x, c - z) - wide);
        if (far >= radius) continue;
        const y = b + Math.sqrt(radius ** 2 - far ** 2);
        if (y < top && y > low && y > (best?.at[1] ?? -1)) best = { role, at: [x, y, z] };
      }
    }
    return best;
  }

  // ---- what stands ----
  // the bath fills in half a minute, and empties when nobody has been in it for a while
  fill(dt) {
    const { home, bath } = this;
    if (!bath) return;
    const tap = this.taps[bath.tap],
      runs = home.at(tap.thing, tap.part) > 0.5,
      lies = home.settled && home.things[bath.thing].uses.includes(home.lies),
      inside = lies || home.doing.some((d) => d.thing === bath.thing) || this.holds(home.places?.hips);
    this.idle = runs || inside ? 0 : this.idle + dt;
    const to = runs || lies ? bath.full : this.idle > STAYS ? bath.empty : home.level,
      most = dt * (runs && !lies ? FILLS : RUNS),
      more = clamp(to - home.level, -most, most);
    home.level += more;
    if (more > 0) this.bathed += ((this.warmth[`${tap.thing}.${tap.part}`] - this.bathed) * more) / Math.max(home.level - bath.empty, more);
    if (runs && home.level >= bath.full - 0.005) home.set(tap.thing, tap.part, 0);
  }

  // is this place above the bath?
  holds(place) {
    const [w, d] = this.half(this.height);
    return !!place && Math.abs(place[0] - this.bath.at[0]) < w && Math.abs(place[2] - this.bath.at[1]) < d;
  }

  half(height) {
    const { half, high } = this.bath,
      u = clamp((height - high[0]) / (high[1] - high[0]), 0, 1);
    return [0, 1].map((i) => lerp(half[0][i], half[1][i], u));
  }

  // whoever gets in takes the room of the water
  rise(dt) {
    const { home, bath } = this;
    if (!bath) return;
    const [w, d] = this.half(this.height);
    let taken = 0;
    for (const { from, to, radius } of home.someone?.solid || []) {
      const part = (Math.PI * radius ** 2 * Math.hypot(...from.map((v, i) => to[i] - v))) / SLICES;
      for (let k = 0; k < SLICES; k++) {
        const [x, y, z] = from.map((v, i) => lerp(v, to[i], (k + 0.5) / SLICES)),
          u = clamp((this.height - y) / (2 * radius) + 0.5, 0, 1); // how much of a round slice is under water
        if (this.holds([x, y, z])) taken += part * u * u * (3 - 2 * u);
      }
    }
    const to = home.level > bath.empty + 0.01 ? Math.min(home.level + taken / (4 * w * d), Math.max(bath.full + BRIM, home.level)) : home.level;
    this.height += clamp(to - this.height, -RISES * dt, RISES * dt);
    if (Math.abs(this.height - home.level) > 0.3) this.height = to; // the page has brought back another state
    this.under = taken > 0.001 && this.height > bath.empty + 0.02;
  }

  still() {
    const { bath } = this;
    if (!bath || this.height < bath.empty + 0.01) return [];
    const [w, d] = this.half(this.height),
      outline = [];
    for (const [k, sx, sz] of [
      [0, 1, 1],
      [1, -1, 1],
      [2, -1, -1],
      [3, 1, -1],
    ]) {
      for (let i = 0; i < 4; i++) {
        const a = (k + i / 3) * (Math.PI / 2);
        outline.push([bath.at[0] + sx * (w - ROUND) + Math.cos(a) * ROUND, bath.at[1] + sz * (d - ROUND) + Math.sin(a) * ROUND]);
      }
    }
    return [{ thing: bath.thing, height: this.height, floor: bath.empty, outline, warmth: this.bathed }];
  }

  // ---- what rubs ----
  rub(dt) {
    const met = this.under || this.streams.some((s) => s.meets && s.part === this.shower?.part),
      rubs = this.rubs().length;
    if (!this.home.someone) this.wet = 0;
    else if (met) this.wet = Math.min(1, this.wet + dt / 3);
    if (rubs && this.wet > 0) {
      const much = Math.min(this.wet, dt / TOWEL.rubs);
      this.wet -= much;
      this.dry = Math.max(0, this.dry - much * TOWEL.fills);
    } else if (!rubs) this.dry = Math.min(1, this.dry + dt / TOWEL.dries);
  }

  // a towel counts while somebody uses it, not while they carry it
  rubs() {
    const { towel, home } = this,
      held = towel && home.held.get(towel.thing);
    if (!held?.open) return [];
    const m = held.matrix,
      at = [0, 4, 8].map((i) => m[i] * towel.at[0] + m[i + 1] * towel.at[1] + m[i + 2] * towel.at[2] + m[i + 3]);
    return [{ thing: towel.thing, at, reach: towel.reach, dry: this.dry }];
  }
}
