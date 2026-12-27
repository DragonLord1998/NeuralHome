// The demo page: walks through the flat and lets its things be used. Everything it needs from the home is what createHome gives.
import { createHome } from '../src/home.js';
import { Camera } from './camera.js';

const $ = (id) => document.getElementById(id),
  canvas = $('view'),
  SAMPLES = 4,
  DEPTH = 'depth24plus',
  MOST = 2.4e6; // points of the picture, at most

let quiet = 0;
function say(text, wrong = false) {
  $('caption').textContent = text;
  $('caption').classList.toggle('wrong', wrong);
  $('caption').classList.remove('gone');
  clearTimeout(quiet);
  if (!wrong) quiet = setTimeout(() => $('caption').classList.add('gone'), 5000);
}

async function start() {
  if (!navigator.gpu) throw Error('This page needs WebGPU: a current Chrome, Edge or Safari, or Firefox where it is switched on.');
  const adapter = await navigator.gpu.requestAdapter();
  if (!adapter) throw Error('The browser found no graphics card that it can use for WebGPU.');
  const device = await adapter.requestDevice(),
    context = canvas.getContext('webgpu'),
    format = navigator.gpu.getPreferredCanvasFormat();
  device.lost.then((l) => l.reason !== 'destroyed' && say('The graphics card stopped. Please load the page again.', true));
  context.configure({ device, format, alphaMode: 'opaque' });
  const home = await createHome(device, {
    plan: new URLSearchParams(location.search).get('home') || 'flat',
    format,
    depth: DEPTH,
    samples: SAMPLES,
    progress: (n, all) => {
      $('loading').value = n / all;
    },
  });
  $('loading').remove();
  const camera = new Camera(home);

  // ---- the picture ----
  let colour, depth;
  function size() {
    const k = Math.min(devicePixelRatio || 1, 2),
      wide = canvas.clientWidth * k,
      high = canvas.clientHeight * k,
      less = Math.min(1, Math.sqrt(MOST / (wide * high)));
    const w = Math.max(1, Math.round(wide * less)),
      h = Math.max(1, Math.round(high * less));
    if (colour && canvas.width === w && canvas.height === h) return;
    canvas.width = w;
    canvas.height = h;
    colour?.destroy();
    depth?.destroy();
    const make = (f) => device.createTexture({ size: [w, h], format: f, sampleCount: SAMPLES, usage: GPUTextureUsage.RENDER_ATTACHMENT });
    colour = make(format);
    depth = make(DEPTH);
  }
  const aspect = () => canvas.clientWidth / Math.max(1, canvas.clientHeight);

  function draw(dt) {
    size();
    const encoder = device.createCommandEncoder(),
      frame = { time: performance.now() / 1000, dt, view: camera.view(aspect()), eye: camera.eye, width: canvas.width, height: canvas.height };
    home.prepare(encoder, frame);
    const pass = encoder.beginRenderPass({
      colorAttachments: [
        {
          view: colour.createView(),
          resolveTarget: context.getCurrentTexture().createView(),
          loadOp: 'clear',
          storeOp: 'discard',
          clearValue: [0, 0, 0, 1],
        },
      ],
      depthStencilAttachment: { view: depth.createView(), depthLoadOp: 'clear', depthStoreOp: 'discard', depthClearValue: 1 },
    });
    home.draw(pass, frame);
    pass.end();
    device.queue.submit([encoder.finish()]);
  }

  // ---- using things ----
  const partOf = (thing, part) => home.things[thing].parts.find((p) => p.id === part),
    nameOf = (thing, part) => partOf(thing, part).name || home.things[thing].name;
  // what will happen when this part is used
  const next = (thing, part) => partOf(thing, part).labels[home.state[`${thing}.${part}`] > 0.5 ? 1 : 0];

  function use(thing, part) {
    const text = `${nameOf(thing, part)}: ${next(thing, part).toLowerCase()}`;
    home.use(thing, part);
    say(text);
  }

  const ray = (e) => {
    const b = canvas.getBoundingClientRect();
    return camera.way(((e.clientX - b.left) / b.width) * 2 - 1, 1 - ((e.clientY - b.top) / b.height) * 2, aspect());
  };

  function tap(e) {
    const hit = home.pick(camera.eye, ray(e));
    if (!hit) return;
    if (hit.part) return use(hit.thing, hit.part);
    const floor = hit.at[1] < 0.05 && (hit.kind === 'room' || hit.kind === 'rug');
    if (floor && !camera.outside && camera.goTo(hit.at[0], hit.at[2])) return;
    if (hit.name) say(hit.name);
  }

  // ---- mouse and fingers ----
  const down = new Map();
  let pulled = null, // a blanket that is held
    apart = 0; // how far two fingers are from each other
  canvas.addEventListener('pointerdown', (e) => {
    canvas.setPointerCapture(e.pointerId);
    down.set(e.pointerId, { x: e.clientX, y: e.clientY, far: 0 });
    camera.held = true;
    if (down.size === 1 && !camera.outside) pulled = home.grab(camera.eye, ray(e));
    if (down.size === 2) {
      pulled?.drop();
      pulled = null;
      for (const p of down.values()) p.far = 99; // two fingers never tap
      const [a, b] = down.values();
      apart = Math.hypot(a.x - b.x, a.y - b.y);
    }
  });
  canvas.addEventListener('pointermove', (e) => {
    const p = down.get(e.pointerId);
    if (!p) {
      if (e.pointerType === 'mouse') hover = e;
      return;
    }
    const dx = e.clientX - p.x,
      dy = e.clientY - p.y;
    Object.assign(p, { x: e.clientX, y: e.clientY, far: p.far + Math.hypot(dx, dy) });
    if (down.size === 2) {
      const [a, b] = down.values(),
        now = Math.hypot(a.x - b.x, a.y - b.y);
      if (apart > 0) camera.closer(now / apart);
      apart = now;
    } else if (pulled) pulled.move(camera.eye, ray(e));
    else if (p.far > 4) {
      const k = (2 * camera.high(aspect())) / canvas.clientHeight; // the point under the finger stays under it
      camera.look(dx * (camera.outside ? 0.006 : k * camera.zoom), dy * (camera.outside ? 0.006 : k * camera.zoom));
    }
  });
  const up = (e) => {
    const p = down.get(e.pointerId);
    if (!p) return;
    down.delete(e.pointerId);
    camera.held = down.size > 0;
    pulled?.drop();
    pulled = null;
    if (e.type === 'pointerup' && p.far < 8) tap(e);
  };
  canvas.addEventListener('pointerup', up);
  canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', (e) => (e.preventDefault(), camera.closer(Math.exp(-e.deltaY * 0.001))), { passive: false });

  let hover = null;
  setInterval(() => {
    if (!hover || camera.moving) return;
    canvas.classList.toggle('uses', !!home.pick(camera.eye, ray(hover))?.part);
    hover = null;
  }, 120);

  // ---- keys ----
  const keys = new Set(),
    KEYS = ['w', 'a', 's', 'd', 'q', 'e', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'];
  addEventListener('keydown', (e) => {
    const k = e.key.toLowerCase();
    if (!KEYS.includes(k) || e.ctrlKey || e.metaKey || e.altKey || e.target.closest('#things')) return;
    keys.add(k);
    e.preventDefault();
  });
  addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));
  addEventListener('blur', () => keys.clear());
  const pressed = (...k) => (k.some((q) => keys.has(q)) ? 1 : 0);

  // ---- buttons ----
  $('evening').onclick = () => {
    const on = home.state.day > 0.5;
    home.evening(on);
    $('evening').setAttribute('aria-pressed', on);
  };
  $('model').onclick = () => {
    camera.outside = !camera.outside;
    home.outside = camera.outside ? camera.middle : null;
    $('model').setAttribute('aria-pressed', camera.outside);
    room = '';
  };
  $('list').onclick = () => {
    const open = $('things').hidden;
    $('things').hidden = !open;
    $('list').setAttribute('aria-expanded', open);
    if (open) list();
  };

  // everything that can be used in this room, also for those who use neither mouse nor finger
  function list() {
    if ($('things').hidden) return;
    const seen = new Set(),
      // both curtains of a room and both wings of a window go together: one of them is enough
      once = (t) => t.kind !== 'curtain' || (!seen.has(t.room) && seen.add(t.room)),
      here = home.plan.things.filter((t) => (camera.outside || t.room === room) && t.parts.length && t.kind !== 'chair' && once(t)),
      had = document.activeElement?.dataset?.key;
    const rows = here.flatMap((t) =>
      t.parts.slice(0, t.kind === 'window' ? 1 : 9).map((p) => {
        const row = document.createElement('div'),
          name = document.createElement('span'),
          button = document.createElement('button');
        name.textContent = p.name || t.name;
        button.textContent = next(t.id, p.id);
        button.dataset.key = `${t.id}.${p.id}`;
        button.setAttribute('aria-label', `${name.textContent}: ${button.textContent}`);
        button.onclick = () => use(t.id, p.id);
        row.append(name, button);
        return row;
      }),
    );
    if (!rows.length) rows.push(Object.assign(document.createElement('p'), { textContent: 'Nothing to switch or open here.' }));
    $('things').replaceChildren(...rows);
    if (had) $('things').querySelector(`[data-key="${had}"]`)?.focus();
  }
  home.on('part', list);

  // ---- time ----
  let last = performance.now(),
    room = '';
  function tick(now) {
    requestAnimationFrame(tick);
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    if (pressed('q', 'arrowleft')) camera.look(dt * 1.6, 0);
    if (pressed('e', 'arrowright')) camera.look(-dt * 1.6, 0);
    camera.step(dt, pressed('w', 'arrowup') - pressed('s', 'arrowdown'), pressed('d') - pressed('a'));
    const here = camera.outside ? 'From above' : home.roomOf(camera.eye);
    if (here !== room) {
      room = here;
      $('room').textContent = home.rooms[here]?.name || here;
      list();
    }
    if (!hold) draw(dt);
  }
  let hold = false;
  // for the console and for the tests: demo.home.use('fridge', 'door')
  window.demo = { home, camera, draw, device, hold: (v) => (hold = v) };
  requestAnimationFrame(tick);
  say('Drag to look round. Tap the floor to walk, tap a thing to use it.');
}

start().catch((e) => {
  $('loading')?.remove();
  say(e.message, true);
  console.error(e);
});
