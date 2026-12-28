// node tests/page.js [folder for pictures]     Opens the demo and uses the flat: by clicks, touches, keys and by the functions of the module.
const { readFileSync } = require('node:fs'),
  { gunzipSync } = require('node:zlib'),
  { open } = require('./browser.js');
const folder = process.argv[2];
let bad = 0,
  all = 0;
const check = (name, ok, more = '') => {
  all++;
  if (!ok) bad++;
  if (!ok || more) console.log(ok ? 'ok   ' : 'WRONG', name, more);
};

(async () => {
  const began = Date.now(),
    { page, wrong, close } = await open(960, 600);
  try {
    const problem = await page.evaluate(() => document.querySelector('.wrong')?.textContent);
    if (problem) throw Error(problem);
    console.log(`the page is ready after ${((Date.now() - began) / 1000).toFixed(1)} s`);
    // helpers in the page: time passes as fast as it can be computed, and a small copy of the picture can be compared
    await page.evaluate(() => {
      const { home, camera, draw, hold } = demo,
        small = Object.assign(document.createElement('canvas'), { width: 160, height: 100 }).getContext('2d', { willReadFrequently: true });
      hold(true);
      window.T = {
        look: (x, z, turn, tilt) => Object.assign(camera, { x, z, turn, tilt, route: [], outside: false }),
        // stands somewhere and looks at a place
        at: ([x, z], [a, b, c]) => T.look(x, z, Math.atan2(a - x, c - z), Math.atan2(b - 1.6, Math.hypot(a - x, c - z))),
        pass: (seconds) => {
          for (let t = 0; t < seconds - 0.15; t += 0.1) home.step(0.1);
          draw(0.1);
        },
        picture: () => {
          draw(0);
          small.drawImage(document.getElementById('view'), 0, 0, 160, 100);
          return small.getImageData(0, 0, 160, 100).data;
        },
        // how much two pictures differ, in steps of 255
        differ: (a, b) => a.reduce((s, v, i) => s + Math.abs(v - b[i]), 0) / (a.length * 0.75),
        spread: (a) => {
          const m = a.reduce((s, v, i) => s + (i % 4 < 3 ? v : 0), 0) / (a.length * 0.75);
          return Math.sqrt(a.reduce((s, v, i) => s + (i % 4 < 3 ? (v - m) ** 2 : 0), 0) / (a.length * 0.75));
        },
      };
    });
    const shoot = async (name) => folder && (await page.screenshot({ path: `${folder}/${name}.png` }));

    // ---- every room, by day and in the evening ----
    const views = {
      hall: [2.3, 2.0, -2.3, -0.15],
      kitchen: [0.9, -2.9, 2.6, -0.25],
      bath: [-1.1, -2.9, -2.6, -0.3],
      bedroom: [-3.2, 1.9, -2.2, -0.25],
    };
    Object.assign(views, { study: [-3.2, -2.0, -2.5, -0.2], entrance: [-0.15, -2.8, 3.14, -0.2], balcony: [-1.0, 3.4, 1.2, -0.3] });
    for (const [room, view] of Object.entries(views)) {
      const r = await page.evaluate(
        ([room, view]) => {
          const { home } = demo;
          home.evening(false);
          T.look(...view);
          T.pass(4);
          const day = T.picture(),
            here = home.roomOf(demo.camera.eye);
          home.evening(true);
          T.pass(4);
          const evening = T.picture();
          return { here, day: T.spread(day), evening: T.spread(evening), differ: T.differ(day, evening) };
        },
        [room, view],
      );
      const few = [r.day, r.evening, r.differ].map((v) => v.toFixed(0));
      check(
        `${room}: the picture is not empty`,
        r.here === room && r.day > 20 && r.evening > 20 && r.differ > 5,
        few.join(' ') + ' (spread by day, in the evening, difference)',
      );
      await shoot(room + '_evening');
      await page.evaluate(() => (demo.home.evening(false), T.pass(4)));
      await shoot(room);
    }

    // ---- what is not drawn because a wall hides it is not missed ----
    const hidden = await page.evaluate((views) => {
      const { home } = demo,
        doors = home.plan.openings.filter((o) => o.kind === 'door').map((o) => o.id),
        count = () => home.frame.show.reduce((s, v) => s + v, 0),
        out = { drawn: 0, all: 0, worst: 0, where: '' };
      for (const open of [0, 1]) {
        for (const d of doors) home.set(d, 'leaf', open, { now: true });
        for (const [room, [x, z]] of Object.entries(views)) {
          for (let k = 0; k < 6; k++) {
            T.look(x, z, k * 1.05, -0.1);
            const a = T.picture();
            out.drawn += count();
            home.seen.part = () => [-1, 1, -1, 1];
            const b = T.picture();
            out.all += count();
            delete home.seen.part;
            let n = 0;
            for (let i = 0; i < a.length; i++) n += Math.abs(a[i] - b[i]) > 24;
            if (n > out.worst) [out.worst, out.where] = [n, `${room} ${k} ${open}`];
          }
        }
      }
      for (const d of doors) home.set(d, 'leaf', 0, { now: true });
      return out;
    }, views);
    check(
      'what a wall hides is not drawn, and not missed',
      hidden.worst < 12 && hidden.drawn < 0.7 * hidden.all,
      `${hidden.drawn} instead of ${hidden.all} parts; at most ${hidden.worst} points differ ${hidden.where}`,
    );

    // ---- using things by the function: state, news, and something changes in the picture ----
    const uses = [
      ['fridge', 'door', [1.2, -2.9]],
      ['fridge', 'freezer', [1.2, -2.9]],
      ['worktop_n', 'under_sink', [1.4, -3.6]],
      ['worktop_n', 'drawer_a', [1.4, -3.6]],
      ['worktop_e', 'oven', [1.1, -3.6]],
      ['cupboards', 'a', [1.1, -4.0]],
      ['wardrobe', 'left', [-4.0, 0.6]],
      ['bedside_n', 'drawer', [-4.4, -0.7]],
      ['laptop', 'lid', [-4.6, -3.3]],
      ['toilet', 'lid', [-1.3, -3.6]],
      ['basin', 'drawer', [-1.3, -3.2]],
      ['washer', 'door', [-1.9, -3.3]],
      ['curtain_hall_l', 'draw', [0.6, 0.4]],
      ['window_bedroom', 'left', [-4.0, 1.0]],
      ['door_balcony', 'leaf', [0.4, 0.8]],
      ['floor_lamp', 'light', [-0.9, 1.0]],
      ['tv', 'power', [0.2, 1.0]],
      ['bed', 'blanket', [-3.3, 1.6]],
      ['chair_sw', 'draw', [0.2, 0.0]],
      ['door_study', 'leaf', [-1.9, -1.9]],
    ];
    for (const [thing, part, from] of uses) {
      const r = await page.evaluate(
        ([thing, part, from]) => {
          const { home } = demo,
            p = home.things[thing].parts.find((q) => q.id === part),
            key = `${thing}.${part}`,
            to =
              home.things[thing].kind === 'bed'
                ? [-5.2, 0.6, 0.9]
                : p.pivot[1] > 0.05
                  ? p.pivot
                  : home.things[thing].at.map((v, i) => (i === 1 ? 1 : v));
          T.at(from, to);
          T.pass(2);
          const was = home.state[key],
            before = T.picture(),
            news = [],
            off = ['part', 'still'].map((e) => home.on(e, (n) => n.thing === thing && n.part === part && news.push(e)));
          home.use(thing, part);
          T.pass(5);
          const out = { was, now: home.state[key], at: home.at(thing, part), news: news.join(), differ: T.differ(before, T.picture()) };
          home.use(thing, part);
          T.pass(5);
          off.forEach((f) => f());
          return { ...out, back: home.state[key] };
        },
        [thing, part, from],
      );
      const ok = r.now === 1 - r.was && Math.abs(r.at - r.now) < 0.01 && r.back === r.was && r.news === 'part,still' && r.differ > 0.25;
      check(`${thing} ${part}`, ok, ok ? '' : JSON.stringify(r));
    }
    console.log(`     ${uses.length} things opened, switched or drawn and put back`);

    // ---- things that belong together ----
    const more = await page.evaluate(() => {
      const { home } = demo,
        out = {},
        s = () => home.state;
      home.use('switch_hall', 'light');
      out.lamps = s()['dining_lamp.light'] === 1 && s()['fan.light'] === 1;
      home.use('switch_hall', 'light');
      out.lampsOff = s()['dining_lamp.light'] === 0;
      home.use('window_bedroom', 'right');
      out.wings = s()['window_bedroom.left'] === 1 && s()['window_bedroom.right'] === 1;
      home.use('window_bedroom', 'left');
      home.use('toilet', 'flush');
      T.pass(1);
      out.flush = s()['toilet.flush'] === 1;
      T.pass(4);
      out.flushEnds = s()['toilet.flush'] === 0;
      T.at([-1.5, -4.2], [-1.8, 0.5, -5.1]);
      T.pass(1);
      const dry = T.picture(),
        empty = home.level;
      home.use('bathtub', 'tap');
      T.pass(8);
      const wet = T.picture();
      out.stream = T.differ(dry, wet) > 0.2;
      T.pass(25);
      out.full = home.level > empty + 0.2 && s()['bathtub.tap'] === 0;
      T.pass(60);
      out.runsOut = Math.abs(home.level - empty) < 0.01;
      home.use('bathtub', 'shower');
      T.pass(2);
      out.shower = T.differ(dry, T.picture()) > 0.2;
      home.use('bathtub', 'shower');
      const u = home.perform('worktop_e', 'cook');
      T.pass(2);
      out.cooks = u.phase === 'loop' && s()['worktop_e.hob'] === 1 && u.stand.length === 3;
      u.stop();
      T.pass(2);
      out.stops = u.phase === null && s()['worktop_e.hob'] === 0;
      const b = home.perform('cupboards', 'open');
      T.pass(2.7);
      const open = Math.max(home.at('cupboards', 'a'), home.at('cupboards', 'b'));
      T.pass(6);
      out.cupboard = open > 0.5 && home.at('cupboards', 'a') + home.at('cupboards', 'b') < 0.01 && b.phase === null;
      out.unknown = home.use('fridge', 'sing') === null && home.use('nothing') === null;
      const kept = JSON.stringify(s());
      home.use('fridge', 'door');
      home.evening(true);
      home.restore(JSON.parse(kept));
      out.restore = JSON.stringify(s()) === kept;
      T.pass(1);
      const day = home.lightAt([0, 1.2, 1]);
      home.evening(true, false);
      T.pass(6);
      const night = home.lightAt([0, 1.2, 1]),
        sum = (l) => [...l.colour, ...l.around].reduce((a, v) => a + v, 0);
      out.light = sum(day) > 0.3 && sum(night) < sum(day) / 3 && Math.abs(Math.hypot(...day.to) - 1) < 1e-6;
      home.evening(false);
      T.pass(5);
      // a blanket is pulled, and small things are held up
      T.at([-3.3, 1.6], [-4.7, 0.6, 1.0]);
      T.pass(1);
      const { eye, ahead } = demo.camera,
        cloth = home.blankets.find((b) => b.id === 'bed'),
        lay = cloth.p.slice(),
        g = home.grab(eye, ahead);
      for (let i = 0; i < 20; i++) (g.move(eye, [ahead[0], ahead[1] + 0.02 * i, ahead[2]]), home.step(1 / 30), demo.draw(1 / 30));
      out.pulled = Math.max(...cloth.p.map((v, i) => Math.abs(v - lay[i]))) > 0.15;
      g.drop();
      const free = T.picture(),
        front = eye.map((v, i) => v + ahead[i] * 0.5);
      out.carried = home.carriable.length > 5;
      for (const name of [...home.carriable, 'duck']) {
        home.carry(name, [1, 0, 0, front[0], 0, 1, 0, front[1], 0, 0, 1, front[2]]);
        if (!(T.differ(free, T.picture()) > 0.02)) out.carried = name;
        home.carry(name, null);
      }
      return out;
    });
    for (const [k, v] of Object.entries(more)) check(k, v === true, v === true ? '' : String(v));
    console.log('     ' + Object.keys(more).join(', '));

    // ---- water on a hand, and things as they look while they are used ----
    const used = await page.evaluate(() => {
      const { home, camera } = demo,
        [x, y, z] = home.plan.water.taps.find((t) => t.thing === 'basin').at,
        out = {};
      T.at([x + 0.75, z + 0.35], [x, y - 0.1, z]);
      home.use('basin', 'tap');
      home.person({ hips: [x + 0.6, 0.95, z], neck: [x + 0.6, 1.45, z], forearm_r: [x + 0.32, y - 0.02, z], hand_r: [x + 0.08, y - 0.08, z] });
      T.pass(2);
      const [s] = home.water().streams;
      out.meets = s.meets?.role === 'hand_r' && s.meets.at[1] > s.to[1] + 0.04;
      T.picture();
      window.after = () => (home.use('basin', 'tap'), home.person(null), T.pass(2));
      const { eye, ahead } = camera,
        front = eye.map((v, i) => v + ahead[i] * 0.5),
        at = [1, 0, 0, front[0], 0, 1, 0, front[1], 0, 0, 1, front[2]];
      out.open = [];
      for (const name of ['book_hall', 'book_bed', 'towel']) {
        home.carry(name, at);
        const shut = T.picture();
        home.carry(name, at, true);
        out.open.push(T.differ(shut, T.picture()));
        home.carry(name, null);
      }
      // a cushion gives way to an arm that lies before it, and an arm far away leaves it as it is
      const Z = [-ahead[0], 0, -ahead[2]].map((v) => v / Math.hypot(ahead[0], ahead[2])),
        X = [Z[2], 0, -Z[0]],
        far = (x, z) => front.map((v, i) => v + X[i] * x + Z[i] * z),
        there = home.places,
        arm = (z) => home.person({ hips: [0, -9, 0], neck: [0, -8.5, 0], forearm_l: far(-0.12, z), hand_l: far(0.12, z) });
      home.carry(
        'cushion_a',
        [0, 1, 2].flatMap((i) => [X[i], i === 1 ? 1 : 0, Z[i], front[i] - (i === 1 ? 0.2 : 0)]),
      );
      for (let i = 0; i < 20; i++) demo.draw(0.1);
      out.gives = [0.07, 0.3].map((z) => {
        arm(z);
        const pressed = T.picture();
        home.hug = () => ((home.hugs = null), home.frame.hug);
        const plain = T.picture();
        delete home.hug;
        return T.differ(pressed, plain);
      });
      home.carry('cushion_a', null);
      home.person(there);
      T.picture();
      return out;
    });
    await shoot('hand');
    await page.evaluate(() => after());

    // ---- what only appears in a hand is as bright as what stands beside it, by day and in the evening ----
    // Every thing has other colours. So it is drawn twice, in the light of the room and in the same amount from all sides: the ratio is the light
    // it gets. A third picture in a strong light shows where it is. Metal and screens mostly mirror, so this is only a rough measure for them; the
    // cup, held where it stands anyway, is the finer one
    const light = await page.evaluate(() => {
      const { home } = demo,
        beside = home.things.cup_hall.at,
        at = (x, y, z) => [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, z],
        away = at(0, -50, 0),
        fine = Object.assign(document.createElement('canvas'), { width: 480, height: 300 }).getContext('2d', { willReadFrequently: true }),
        picture = () => (demo.draw(0), fine.drawImage(document.getElementById('view'), 0, 0, 480, 300), fine.getImageData(0, 0, 480, 300).data),
        soon = Object.getPrototypeOf(home).lightHeld;
      // a picture in which held things have their light at once; `all`: this one from all sides instead of that of the room
      const drawn = (all) => {
        home.lightHeld = () => {
          if (all) home.sixLights = () => Array(6).fill(all);
          soon.call(home, 9);
          delete home.sixLights;
        };
        const a = picture();
        delete home.lightHeld;
        return a;
      };
      const where = (a, b) => {
        const out = [];
        for (let i = 0; i < a.length; i += 4)
          if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 20) out.push(i);
        return out;
      };
      const mean = (a, spots) =>
        spots.reduce((s, i) => s + 0.3 * (a[i] / 255) ** 2.2 + 0.59 * (a[i + 1] / 255) ** 2.2 + 0.11 * (a[i + 2] / 255) ** 2.2, 0) / spots.length;
      const out = {};
      T.at([beside[0] - 0.1, beside[2] + 0.75], beside);
      for (const evening of [false, true]) {
        home.evening(evening);
        T.pass(6);
        const six = home.sixLights(beside),
          usual = [0, 1, 2].map((a) => six.reduce((s, c) => s + c[a] / 6, 0));
        home.carry('cup_hall', away);
        const empty = picture();
        // the light that arrives at a thing; own: a picture of it in its place
        const arrives = (name, place, open, own) => {
          home.carry(name, place, open);
          const spots = where(drawn([2, 2, 2]), empty),
            r = mean(own || drawn(), spots) / mean(drawn(usual), spots);
          home.carry(name, null);
          return spots.length > 5 ? r : 0;
        };
        home.carry('cup_hall', null);
        home.lit.clear();
        const cup = arrives('cup_hall', at(...beside), false, picture()),
          same = arrives('cup_hall', at(...beside)) / cup;
        (out.cup_hall ||= []).push(+same.toFixed(2));
        home.carry('cup_hall', away);
        for (const { thing, part } of home.groups.filter((g) => g.room === 'props')) {
          const r = arrives(thing, at(beside[0] - 0.15, beside[1] + 0.12, beside[2] + 0.1), part === 'open') / cup;
          (out[`${thing} ${part}`.trim()] ||= []).push(+r.toFixed(2));
        }
        home.carry('cup_hall', null);
      }
      home.evening(false);
      T.pass(6);
      return out;
    });
    const { cup_hall: same, ...others } = light,
      ratios = Object.values(others).flat(),
      lit = ratios.length === 34 && ratios.every((r) => r > 0.3 && r < 3);
    check(
      'what is held is as bright as what stands beside it',
      lit,
      lit ? `${Math.min(...ratios)} to ${Math.max(...ratios)} times` : JSON.stringify(light),
    );
    check(
      'a cup is as bright in the hand as on the table',
      same.every((r) => r > 0.65 && r < 1.5),
      same.join(' '),
    );
    check('water ends at a hand', used.meets);
    check(
      'books and the towel have an open form',
      used.open.length === 3 && used.open.every((v) => v > 0.02),
      used.open.map((v) => v.toFixed(2)).join(' '),
    );
    check('a cushion gives way to an arm', used.gives[0] > 0.05 && used.gives[1] < 0.001, used.gives.map((v) => v.toFixed(3)).join(' '));

    // ---- by mouse, finger and keys ----
    const point = (from, to) =>
      page.evaluate(
        ([from, to]) => {
          T.at(from, to);
          T.pass(1);
        },
        [from, to],
      );
    const state = (k) => page.evaluate((k) => demo.home.state[k], k);
    await point([1.2, -2.9], [2.3, 1.2, -3.0]);
    await page.mouse.click(480, 300);
    check(
      'a click opens the fridge',
      (await state('fridge.door')) === 1 || (await state('fridge.freezer')) === 1,
      await page.textContent('#caption'),
    );
    await point([0.2, 1.0], [2.72, 1.1, 1.0]);
    await page.touchscreen.tap(480, 300);
    check('a finger switches the TV on', (await state('tv.power')) === 1, await page.textContent('#caption'));
    await shoot('tv');
    await page.evaluate(() => (demo.home.use('tv', 'power'), T.look(0.05, 0.05, 1.57, -0.3), demo.hold(false)));
    const turn = () => page.evaluate(() => demo.camera.turn);
    const before = await turn();
    await page.mouse.move(480, 200);
    await page.mouse.down();
    await page.mouse.move(600, 220, { steps: 4 });
    await page.mouse.up();
    check('dragging looks round', Math.abs((await turn()) - before) > 0.1);
    // to the floor of the bedroom, through a door that is shut
    await page.evaluate(
      () => (demo.home.set('door_bedroom', 'leaf', 0, { now: true }), T.look(-1.6, -0.8, -1.57, -0.2), demo.camera.goTo(-3.4, 0.2)),
    );
    await page.waitForFunction(() => !demo.camera.moving, null, { timeout: 20000 });
    const there = await page.evaluate(() => [
      demo.camera.x,
      demo.camera.z,
      demo.home.state['door_bedroom.leaf'],
      document.getElementById('room').textContent,
    ]);
    check('walks through a door that opens by itself', Math.hypot(there[0] + 3.4, there[1] - 0.2) < 0.3 && there[2] === 1, there.join(' '));
    await page.evaluate(() => T.look(-0.5, 0.4, 1.0, -0.75));
    await page.waitForTimeout(150);
    await page.mouse.click(480, 420);
    check('a click on the floor walks there', await page.evaluate(() => demo.camera.moving));
    await page.evaluate(() => T.look(0.05, 0.05, 1.57, -0.2));
    await page.keyboard.down('s');
    await page.waitForTimeout(500);
    await page.keyboard.up('s');
    check('keys walk', await page.evaluate(() => demo.camera.x < -0.1 && demo.home.ways.isFree([demo.camera.x, demo.camera.z])));
    await page.click('#list');
    await page.click('[data-key="floor_lamp.light"]');
    check('the list of things switches the floor lamp', (await state('floor_lamp.light')) === 1);
    await page.click('[data-key="floor_lamp.light"]');
    await page.click('#list');
    await page.click('#evening');
    check('the button makes it evening', (await state('day')) === 0 && (await state('lamp_bedroom.light')) === 1);
    await page.click('#evening');
    await page.click('#model');
    await page.evaluate(() => (demo.hold(true), T.pass(3)));
    check('from above', await page.evaluate(() => T.spread(T.picture()) > 20));
    await shoot('from_above');
    await page.click('#model');

    // ---- somebody else in the same render pass, with a shadow, on the sofa and in bed ----
    const recorded = JSON.parse(gunzipSync(readFileSync(`${__dirname}/falls.json.gz`)));
    recorded.falls = [recorded.falls[0], recorded.falls[3]];
    const guest = await page.evaluate(async (recorded) => {
      const { createGuest } = await import('/tests/guest.js'),
        { lying } = await import('/tests/somebody.js'),
        { home, camera, device } = demo,
        o = { format: 'rgba8unorm', depth: 'depth24plus', samples: 1 },
        // a home of its own that draws into a texture of ours: other format, no smoothing
        other = await (await import('/src/home.js')).createHome(device, o),
        G = await createGuest(device, o),
        [w, h] = [480, 300],
        make = (format, usage) => device.createTexture({ size: [w, h], format, usage }),
        colour = make(o.format, GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC),
        depth = make(o.depth, GPUTextureUsage.RENDER_ATTACHMENT),
        row = 256 * Math.ceil((w * 4) / 256),
        read = device.createBuffer({ size: row * h, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
      device.pushErrorScope('validation');
      let seenBy = () => ({ matrix: camera.view(w / h), eye: camera.eye });
      const shot = async (who, dt = 0, cast = who) => {
        const encoder = device.createCommandEncoder(),
          { matrix: view, eye: from } = seenBy(),
          frame = { time: 0, dt, view, eye: from, width: w, height: h, casters: cast ? [(p, s) => G.cast(p, s)] : [] };
        other.person(who === true ? G.roles : who || null);
        other.prepare(encoder, frame);
        const pass = encoder.beginRenderPass({
          colorAttachments: [{ view: colour.createView(), loadOp: 'clear', storeOp: 'store' }],
          depthStencilAttachment: { view: depth.createView(), depthLoadOp: 'clear', depthStoreOp: 'discard', depthClearValue: 1 },
        });
        other.drawSolid(pass);
        if (who) G.draw(pass, view, other.lightAt(G.roles.chest));
        other.drawClear(pass);
        pass.end();
        encoder.copyTextureToBuffer({ texture: colour }, { buffer: read, bytesPerRow: row }, [w, h]);
        device.queue.submit([encoder.finish()]);
        await read.mapAsync(GPUMapMode.READ);
        const a = new Uint8Array(read.getMappedRange()).slice();
        read.unmap();
        return a;
      };
      // how many points of the picture are darker, and how many are lighter
      const darker = (a, b) => {
        const n = [0, 0];
        for (let y = 0; y < h; y++) {
          for (let x = 0; x < w; x++) {
            const k = y * row + x * 4,
              d = a[k] + a[k + 1] + a[k + 2] - b[k] - b[k + 1] - b[k + 2];
            if (Math.abs(d) > 20) n[d < 0 ? 0 : 1]++;
          }
        }
        return n;
      };
      const out = {};
      T.at([-0.6, 0.0], [1.0, 0.3, 0.4]);
      for (let i = 0; i < 6; i++) await shot(false, 0.1);
      const alone = await shot(false);
      G.place([1.0, 0, 0.9]);
      await shot(true, 0.1);
      const bare = await shot(true, 0, false),
        both = await shot(true);
      out.seen = darker(bare, alone).reduce((a, b) => a + b);
      out.shadow = darker(both, bare);
      // the dark line where they touch the floor: there while they stand on it, and not when they are lifted
      out.touch = [];
      for (const lifted of [-0.05, 0.2]) {
        G.place([1.0, lifted, 0.9]);
        const line = await shot(true);
        other.touch = () => (other.frame.touch[3] = 0);
        out.touch.push(darker(line, await shot(true)));
        delete other.touch;
      }
      // and so are hands on a table, although the legs are under it: the lower ball of the guest is under the table, the upper one touches it
      const { sitting } = await import('/tests/somebody.js'),
        [x, , z, , , deep] = other.things.dining_table.boxes[0],
        diner = sitting([x, 0.45, z + deep / 2 + 0.15, Math.PI], 0.77);
      T.at([x - 1.2, z + 1.5], [x, 0.75, z]);
      G.place([x, 0.1, z + 0.1]);
      const boxes = other.boxes,
        dining = await shot(diner);
      other.boxes = [];
      out.table = darker(dining, await shot(diner));
      other.boxes = boxes;
      T.at([-0.6, 0.0], [1.0, 0.3, 0.4]);
      G.place([1.0, 0, 0.9]);
      // whoever lies down is covered, without a word about the blanket
      const c = other.blankets.find((b) => b.id === 'bed'),
        sleeper = lying(other.things.bed.uses.find((u) => u.do === 'lie').seat);
      G.place(sleeper.hips);
      other.phase('bed', 'lie', 'in');
      for (let i = 0; i < 45; i++) await shot(sleeper, 1 / 30);
      other.phase('bed', 'lie', 'loop');
      for (let i = 0; i < 150; i++) await shot(sleeper, 1 / 30);
      const top = (b) => b.p.reduce((m, v, i) => (i % 3 === 1 ? Math.max(m, v) : m), -9);
      out.blanket = top(c) > c.top + 0.12;
      out.height = +(top(c) - c.top).toFixed(3);
      other.phase('bed', 'lie', 'out');

      // ---- the eye of a visitor: it goes along to the bed, sees somebody fall, and is turned by hand meanwhile ----
      const { Eye } = await import('/src/eye.js'),
        eye = new Eye(other, w / h);
      seenBy = () => eye.view(w / h);
      // how much of the guest one sees, and where in the picture this place is
      const seen = async (who) => {
          const [a, b] = [await shot(who, 0, false), await shot(false)];
          return darker(a, b).reduce((p, q) => p + q);
        },
        inPicture = (p) => {
          const m = eye.view(w / h).matrix,
            [x, y, , q] = [0, 1, 2, 3].map((i) => m[i] * p[0] + m[4 + i] * p[1] + m[8 + i] * p[2] + m[12 + i]);
          return q > 0 && Math.abs(x / q) < 1 && Math.abs(y / q) < 1;
        };
      out.eye = {};
      eye.watch('bed', 'lie', 'in');
      for (let i = 0; i < 90; i++) (other.person(sleeper), eye.step(1 / 30), await shot(sleeper, 1 / 30));
      out.eye.bed = [await seen(sleeper), inPicture(sleeper.head), inPicture(sleeper.hips), other.roomOf(eye.view(w / h).eye)];
      const { every, roles, falls } = recorded;
      out.eye.falls = [];
      for (const [n, rows] of falls.entries()) {
        const places = (row) => Object.fromEntries(roles.map((r, k) => [r, row[1].slice(3 * k, 3 * k + 3).map((v) => v / 100)]));
        other.person(places(rows[0]));
        eye.watch(null, null, 'go');
        for (let i = 0; i < 90; i++) eye.step(1 / 30);
        const before = eye.view(w / h).ahead;
        let missed = 0,
          pictures = 0,
          turned = 0,
          least = 9;
        for (const row of rows) {
          const who = places(row),
            low = ['falling', 'lying', 'getting up'].includes(row[0]);
          G.place([who.hips[0], who.hips[1] - 0.32, who.hips[2]]);
          if (n && low && pictures < 5) eye.turn(0.1, 0);
          if (pictures === 5) turned = Math.hypot(...eye.view(w / h).ahead.map((v, i) => v - before[i])); // it did not fight the finger
          other.person(who);
          for (let i = 0; i < Math.round(every * 30); i++) eye.step(1 / 30, low);
          await shot(who, every);
          if (!low) continue;
          pictures++;
          missed += !inPicture(who.chest);
          least = Math.min(least, eye.view(w / h).eye[1]);
          if (pictures === 12) out.eye.falls.push({ seen: await seen(who) });
        }
        Object.assign(out.eye.falls.at(-1), { pictures, missed, least: +least.toFixed(2), turned: +turned.toFixed(2) });
      }
      out.error = (await device.popErrorScope())?.message || '';
      other.destroy();
      colour.destroy();
      depth.destroy();
      read.destroy();
      return out;
    }, recorded);
    check('somebody else is drawn in the same pass', guest.seen > 1000 && !guest.error, `${guest.seen} points ${guest.error}`);
    check('and throws a shadow', guest.shadow[0] > 300 && guest.shadow[1] < 20, `${guest.shadow[0]} points darker`);
    check(
      'the floor is dark where they touch it, and only there',
      guest.touch[0][0] > 15 && guest.touch[0][0] < 1500 && guest.touch[0][1] === 0 && guest.touch[1].every((n) => n === 0),
      JSON.stringify(guest.touch),
    );
    check(
      'and a table under a hand, with the legs below it',
      guest.table[0] > 15 && guest.table[0] < 1500 && guest.table[1] === 0,
      String(guest.table),
    );
    check('a blanket lies on whoever is in bed', guest.blanket, `${guest.height} m above the mattress`);
    check(
      'the eye goes along to the bed',
      guest.eye.bed[0] > 100 && guest.eye.bed[1] && guest.eye.bed[2] && guest.eye.bed[3] === 'bedroom',
      String(guest.eye.bed),
    );
    for (const [n, f] of guest.eye.falls.entries()) {
      check(
        `and sees a fall${n ? ', turned by hand' : ''}`,
        f.seen > 100 && f.missed < 0.06 * f.pictures && f.least > 0.6 && (!n || f.turned > 0.3),
        JSON.stringify(f),
      );
    }

    // ---- how long a picture takes ----
    const speed = await page.evaluate(async () => {
      T.look(2.3, 2.0, -2.3, -0.15);
      T.pass(1);
      const t = performance.now();
      for (let i = 0; i < 60; i++) {
        demo.draw(1 / 60);
        if (i % 4 === 3) await demo.device.queue.onSubmittedWorkDone();
      }
      const info = demo.device.adapterInfo;
      return [(performance.now() - t) / 60, [info?.vendor, info?.architecture, info?.description].filter(Boolean).join(' ')];
    });
    console.log(`     a picture of the living room (960 x 600, four times smoothed) takes ${speed[0].toFixed(1)} ms on ${speed[1]}`);
    // ---- the second home, with one room and two lamps ----
    await page.goto(page.url() + '?home=cabin');
    await page.waitForFunction(() => window.demo || document.querySelector('.wrong'), null, { timeout: 60000 });
    const cabin = await page.evaluate(async () => {
      const { home, camera, draw, hold, device } = demo;
      hold(true);
      for (let i = 0; i < 20; i++) draw(0.1);
      const day = home.lightAt([0, 1.2, 0]);
      for (const [thing, part] of [...home.plan.things.flatMap((t) => t.parts.map((p) => [t.id, p.id]))]) home.set(thing, part, 1);
      for (let i = 0; i < 60; i++) draw(0.1);
      await device.queue.onSubmittedWorkDone();
      const open = home.plan.things.flatMap((t) => t.parts.map((p) => home.at(t.id, p.id))),
        way = home.ways.way([camera.x, camera.z], home.things.desk_chair.uses[0].stand);
      return {
        room: home.roomOf(camera.eye),
        open: open.length > 5 && open.every((v) => Math.abs(v - 1) < 0.01),
        way: way?.length > 1,
        light: day.around[1] > 0.05,
      };
    });
    check('the cabin', cabin.room === 'cabin' && cabin.open && cabin.way && cabin.light, JSON.stringify(cabin));
    await shoot('cabin');

    // ---- a server that refuses some of the pictures: the home opens all the same, in the same tones ----
    const tones = () =>
        page.evaluate(() => {
          demo.hold(true);
          demo.draw(0.1);
          Object.assign(demo.camera, { tilt: -1.1, route: [] }); // mostly floor
          demo.draw(0);
          const c = Object.assign(document.createElement('canvas'), { width: 80, height: 50 }).getContext('2d');
          c.drawImage(document.getElementById('view'), 0, 0, 80, 50);
          return [...c.getImageData(0, 0, 80, 50).data];
        }),
      load = async () => {
        await page.reload();
        await page.waitForFunction(() => window.demo || document.querySelector('.wrong'), null, { timeout: 60000 });
        return tones();
      };
    const whole = await load(),
      noted = wrong.length,
      refused = { 'floor.webp': [503], 'oak_rise.webp': [404], 'wall.webp': [503, 200] },
      asked = {};
    await page.route('**/surface/*', (route) => {
      const name = new URL(route.request().url()).pathname.split('/').pop(),
        status = refused[name]?.[Math.min((asked[name] = (asked[name] || 0) + 1), refused[name].length) - 1] || 200;
      return status === 200 ? route.continue() : route.fulfill({ status, body: 'busy' });
    });
    const without = await load(),
      said = wrong.splice(noted).filter((t) => t.includes('A plain surface')),
      mean = (a, k) => a.reduce((s, v, i) => s + (i % 4 === k ? v : 0), 0) / 4000,
      apart = Math.max(...[0, 1, 2].map((k) => Math.abs(mean(whole, k) - mean(without, k)))),
      plain = whole.filter((v, i) => Math.abs(v - without[i]) > 6).length;
    await shoot('cabin_plain');
    await page.unroute('**/surface/*');
    check(
      'a home opens without some of its pictures, in the same tones, and says so',
      said.length === 2 && asked['floor.webp'] === 4 && asked['oak_rise.webp'] === 1 && asked['wall.webp'] === 2 && plain > 200 && apart < 5,
      `${said.join(' ')} asked ${asked['floor.webp']} ${asked['oak_rise.webp']} ${asked['wall.webp']} times; ${plain} points differ, the mean colours by ${apart.toFixed(1)} of 255`,
    );
    check('no errors and no warnings', !wrong.length, [...new Set(wrong)].slice(0, 6).join('\n'));
  } catch (e) {
    check('the test runs to its end', false, `${e.message}\n${wrong.slice(0, 6).join('\n')}`);
  }
  await close();
  console.log(bad ? `${bad} of ${all} checks went wrong` : `all ${all} checks are right`, `(${((Date.now() - began) / 1000).toFixed(0)} s)`);
  process.exit(bad ? 1 : 0);
})();
