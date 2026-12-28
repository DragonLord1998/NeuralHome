// The graphics side of a home: its pictures, its points and its light on the card, and the order they are drawn in.
import { LIMBS } from './hug.js';
import { BALLS, CELLS, DROPS, LAMPS, LOWEST, LOWS, PANES, PART, SMALLER, SOLES, TAPS, homeShader } from './shaders.js';

const SHADOW = 1024; // width of the shadow picture
const BIG = 1024,
  SMALL = 512; // width of the surfaces

// Puts the triangles of ordinary things in front of the special ones (glass, screens, lamps, mirrors ...) within every group, and tells how
// many indices the ordinary ones are
export function sorted({ groups, materials }, { tri, pos }) {
  return groups.map(([, , , base, from, count]) => {
    const kinds = [[], []];
    for (let i = from; i < from + count; i += 3)
      kinds[materials[pos[(base + tri[i]) * 4 + 3] & 255].kind ? 1 : 0].push(tri[i], tri[i + 1], tri[i + 2]);
    tri.set(kinds.flat(), from);
    return kinds[0].length;
  });
}

export async function createDrawing(device, { format, depth, samples }, { head, data, pictures }) {
  const queue = device.queue,
    B = GPUBufferUsage,
    X = GPUTextureUsage,
    V = GPUShaderStage.VERTEX,
    F = GPUShaderStage.FRAGMENT,
    made = []; // everything that has to be given back

  const compile = async (code, name) => {
    const m = device.createShaderModule({ code, label: name });
    for (const e of (await m.getCompilationInfo()).messages) {
      if (e.type === 'error') throw Error(`${name} shader, line ${e.lineNum}:${e.linePos} ${e.message}`);
    }
    return m;
  };
  const texture = (o) => {
    const t = device.createTexture(o);
    made.push(t);
    return t;
  };
  const buffer = (size, usage) => {
    const b = device.createBuffer({ size, usage: usage | B.COPY_DST });
    made.push(b);
    return b;
  };
  const filled = (a, usage) => {
    const b = buffer(Math.max(4, Math.ceil(a.byteLength / 4) * 4), usage),
      odd = a.byteLength % 4;
    if (!odd) queue.writeBuffer(b, 0, a);
    else {
      const c = new Uint8Array(a.byteLength + 4 - odd);
      c.set(new Uint8Array(a.buffer, a.byteOffset, a.byteLength));
      queue.writeBuffer(b, 0, c);
    }
    return b;
  };

  const code = homeShader({
    spread: head.spread,
    wide: head.wide,
    day: head.day,
    lamp: head.lamp,
    gamma: !format.endsWith('-srgb'),
    quilt: Math.max(
      0,
      head.materials.findIndex((m) => m.name === 'linen'),
    ),
  });
  const [module, smaller, lowest] = await Promise.all([
    compile(code, 'home'),
    compile(SMALLER, 'smaller pictures'),
    compile(LOWEST, 'lowest points'),
  ]);

  // ---- pipelines ----
  const array = { viewDimension: '2d-array' };
  const layout = device.createBindGroupLayout({
    entries: [
      { binding: 0, visibility: V | F, buffer: {} },
      { binding: 1, visibility: V | F, buffer: { type: 'read-only-storage' } },
      { binding: 2, visibility: V | F, buffer: { type: 'read-only-storage' } },
      { binding: 3, visibility: F, sampler: {} },
      { binding: 4, visibility: F, sampler: {} },
      ...[5, 6, 7, 8, 13, 14].map((binding) => ({ binding, visibility: F, texture: array })),
      ...[9, 10].map((binding) => ({ binding, visibility: F, texture: {} })),
      { binding: 11, visibility: F, texture: { sampleType: 'depth' } },
      { binding: 15, visibility: F, texture: { sampleType: 'depth', ...array } },
      { binding: 12, visibility: F, sampler: { type: 'comparison' } },
      { binding: 16, visibility: F, texture: { sampleType: 'unfilterable-float', ...array } },
    ],
  });
  const dye = device.createBindGroupLayout({ entries: [{ binding: 0, visibility: F, buffer: {} }] });
  const plain = device.createPipelineLayout({ bindGroupLayouts: [layout] }),
    dyed = device.createPipelineLayout({ bindGroupLayouts: [layout, dye] });
  const one = (shaderLocation, form, arrayStride) => ({ arrayStride, attributes: [{ shaderLocation, format: form, offset: 0 }] });
  const points = [
    one(0, 'uint16x4', 8),
    one(1, 'snorm8x4', 4),
    one(2, 'snorm16x2', 4),
    one(3, 'unorm8x4', 4),
    one(4, 'uint32', 4),
    one(5, 'unorm8x4', 4),
  ];
  const cloth = [
    {
      arrayStride: 32,
      attributes: [
        { shaderLocation: 0, format: 'float32x3', offset: 0 },
        { shaderLocation: 1, format: 'float32x3', offset: 12 },
        { shaderLocation: 2, format: 'float32x2', offset: 24 },
      ],
    },
  ];
  const over = { srcFactor: 'one', dstFactor: 'one-minus-src-alpha' };
  const pipe = (vs, fs, buffers, write, clear, lay = plain, constants = {}) =>
    device.createRenderPipelineAsync({
      layout: lay,
      vertex: { module, entryPoint: vs, buffers },
      fragment: {
        module,
        entryPoint: fs,
        targets: [{ format, writeMask: fs === 'nothing' ? 0 : GPUColorWrite.ALL, ...(clear ? { blend: { color: over, alpha: over } } : {}) }],
        constants,
      },
      primitive: { topology: 'triangle-list' },
      multisample: { count: samples },
      depthStencil: { format: depth, depthWriteEnabled: write, depthCompare: 'less-equal' },
    });
  const [before, ordinary, solid, clear, sky, stream, drop, pool, quilt] = await Promise.all([
    pipe('bare', 'nothing', [points[0], points[1], null, points[3]], true),
    pipe('thing', 'solid', points, true, false, plain, { special: 0 }),
    pipe('thing', 'solid', points, true),
    pipe('thing', 'clearly', points, false, true),
    pipe('wide', 'outside', [], false),
    pipe('stream', 'water', [], false, true),
    pipe('drop', 'bead', [], false, true),
    pipe('pool', 'still', [], false, true),
    pipe('cover', 'quilt', cloth, true, false, dyed),
  ]);

  // ---- pictures ----
  const smooth = { magFilter: 'linear', minFilter: 'linear', mipmapFilter: 'linear' };
  const again = device.createSampler({ ...smooth, addressModeU: 'repeat', addressModeV: 'repeat', maxAnisotropy: 8 }),
    once = device.createSampler(smooth),
    nearer = device.createSampler({ compare: 'less-equal', magFilter: 'linear', minFilter: 'linear' });
  const halves = {};
  // pictures of one size on top of each other, each with its smaller copies; [red, green, blue] stands for a picture that could not be had
  const plainly = ([r, g, b], [w, h]) => new Uint8Array(new Uint32Array(w * h).fill(r | (g << 8) | (b << 16) | (255 << 24)).buffer);
  const stack = async (list, size, form) => {
    const levels = 1 + Math.floor(Math.log2(Math.max(...size)));
    const t = texture({
      size: [...size, Math.max(1, list.length)],
      format: form,
      mipLevelCount: levels,
      usage: X.TEXTURE_BINDING | X.COPY_DST | X.RENDER_ATTACHMENT,
    });
    // older versions of Safari copy no picture into a texture of one channel: it goes through one of four, and is drawn from there
    const single = form === 'r8unorm',
      four = list.map((im) =>
        im && single ? texture({ size, format: 'rgba8unorm', usage: X.TEXTURE_BINDING | X.COPY_DST | X.RENDER_ATTACHMENT }) : null,
      );
    list.forEach((im, k) => {
      const to = single ? { texture: four[k] } : { texture: t, origin: [0, 0, k] };
      if (Array.isArray(im)) queue.writeTexture(to, plainly(im, size), { bytesPerRow: size[0] * 4 }, size);
      else if (im) queue.copyExternalImageToTexture({ source: im }, to, size);
    });
    const p = (halves[form] ||= await device.createRenderPipelineAsync({
      layout: 'auto',
      vertex: { module: smaller, entryPoint: 'whole' },
      fragment: { module: smaller, entryPoint: 'half', targets: [{ format: form }] },
    }));
    const e = device.createCommandEncoder(),
      flat = (l, k) => t.createView({ dimension: '2d', baseMipLevel: l, mipLevelCount: 1, baseArrayLayer: k, arrayLayerCount: 1 });
    list.forEach((im, k) => {
      for (let l = single ? 0 : 1; im && l < levels; l++) {
        const r = e.beginRenderPass({ colorAttachments: [{ view: flat(l, k), loadOp: 'clear', storeOp: 'store' }] });
        const entries = [
          { binding: 0, resource: l ? flat(l - 1, k) : four[k].createView() },
          { binding: 1, resource: once },
        ];
        r.setPipeline(p);
        r.setBindGroup(0, device.createBindGroup({ layout: p.getBindGroupLayout(0), entries }));
        r.draw(3);
        r.end();
      }
    });
    queue.submit([e.finish()]);
    for (const f of four) f?.destroy();
    return t.createView({ dimension: '2d-array' });
  };
  const [w, h] = head.sheet;
  const sheet = (form, bytes) => {
    const t = texture({ size: [w, h], format: form, usage: X.TEXTURE_BINDING | X.COPY_DST });
    queue.writeTexture({ texture: t }, bytes, { bytesPerRow: w * 4 }, [w, h]);
    return t.createView();
  };
  const colour = 'rgba8unorm-srgb',
    first = (list, size) => list.filter((im) => im?.width).map((im) => [im.width, im.height])[0] || size;
  const table = new Float32Array(head.materials.length * 12);
  head.materials.forEach((m, k) => {
    const layer = m.layer < 0 ? null : head.layers[m.big ? 'big' : 'small'][m.layer];
    table.set(
      [...m.tint.map((v) => v ** 2.2), m.rough, m.size, m.metal, m.bump, m.sheen, m.layer, m.big, m.kind, layer && layer.rise ? 1 : 0],
      k * 12,
    );
  });
  // pictures of whoever is there: one from the light, and two from below, of all of them and of what is above a table
  const drawn = (size, format, layers = 1) => texture({ size: [size, size, layers], format, usage: X.TEXTURE_BINDING | X.RENDER_ATTACHMENT }),
    layersOf = (t) => [0, 1].map((k) => t.createView({ dimension: '2d', baseArrayLayer: k, arrayLayerCount: 1 }));
  const shadowView = drawn(SHADOW, 'depth32float').createView(),
    soles = drawn(SOLES, 'depth32float', 2),
    lows = drawn(SOLES / LOWS, 'r32float', 2),
    [solesViews, lowsViews] = [soles, lows].map(layersOf),
    lowPipe = await device.createRenderPipelineAsync({
      layout: 'auto',
      vertex: { module: lowest, entryPoint: 'whole' },
      fragment: { module: lowest, entryPoint: 'lowest', targets: [{ format: 'r32float' }] },
    }),
    lowGroups = solesViews.map((resource) => device.createBindGroup({ layout: lowPipe.getBindGroupLayout(0), entries: [{ binding: 0, resource }] }));
  const U = new Float32Array(16 * 2 + 4 * (4 + 10 + TAPS * 2 + LAMPS * 2 + BALLS + PANES * 2 + 4 + CELLS ** 3 / 8 + 2 + LIMBS.length * 2)),
    whole = new Uint32Array(U.buffer), // the same, for whole numbers
    uniform = buffer(U.byteLength, B.UNIFORM),
    places = buffer(Math.max(1, head.groups.length) * PART * 4, B.STORAGE);
  const resources = [
    { buffer: uniform },
    { buffer: places },
    { buffer: filled(table, B.STORAGE) },
    again,
    once,
    await stack(pictures.big, [BIG, BIG], colour),
    await stack(pictures.small, [SMALL, SMALL], colour),
    await stack(pictures.bigRise, [BIG, BIG], 'r8unorm'),
    await stack(pictures.smallRise, [SMALL, SMALL], 'r8unorm'),
    sheet('rgb10a2unorm', data.sheet_day),
    sheet('rgba8unorm', data.sheet_lamp),
    shadowView,
    nearer,
    await stack(pictures.views, first(pictures.views, [2, 2]), colour),
    await stack(pictures.shows, first(pictures.shows, [2, 2]), colour),
    soles.createView({ dimension: '2d-array' }),
    lows.createView({ dimension: '2d-array' }),
  ];
  const group = device.createBindGroup({ layout, entries: resources.map((resource, binding) => ({ binding, resource })) });
  const vertex = ['pos', 'nrm', 'uv', 'col', 'day', 'lamp'].map((k) => filled(data[k], B.VERTEX)),
    ordinaries = sorted(head, data),
    index = filled(data.tri, B.INDEX);

  // ---- blankets: their points when they have moved, and the light they lie in ----
  const covers = new Map(),
    dyeing = new Float32Array(36);
  const blanket = (c) => {
    if (!covers.has(c)) {
      const light = buffer(dyeing.byteLength, B.UNIFORM);
      covers.set(c, {
        light,
        points: buffer(c.points.byteLength, B.VERTEX),
        index: filled(c.index, B.INDEX),
        group: device.createBindGroup({ layout: dye, entries: [{ binding: 0, resource: { buffer: light } }] }),
      });
      c.dirty = true;
    }
    const o = covers.get(c);
    if (c.dirty) queue.writeBuffer(o.points, 0, c.mesh());
    dyeing.set([...c.light.flatMap((v) => [...v, 0]), ...c.tint, c.covers ? 1 : 0, ...(c.covers ? c.hands : [0, 0, 0, 1, 0, 0, 0, 1])]);
    queue.writeBuffer(o.light, 0, dyeing);
  };

  const cast = (encoder, casters, view, how) => {
    const r = encoder.beginRenderPass({
      colorAttachments: [],
      depthStencilAttachment: { view, depthLoadOp: 'clear', depthStoreOp: 'store', depthClearValue: 1 },
    });
    for (const f of casters) f(r, { ...how, format: 'depth32float' });
    r.end();
  };

  let state = null;
  const ready = (r) => {
    r.setBindGroup(0, group);
    vertex.forEach((b, i) => r.setVertexBuffer(i, b));
    r.setIndexBuffer(index, 'uint16');
  };
  // some of the triangles of everything in a list; part(k): the first one of a thing, and how many
  const each = (r, pipeline, list, part) => {
    r.setPipeline(pipeline);
    for (const k of list) {
      const [from, n] = part(k);
      if (n) r.drawIndexed(n, 1, head.groups[k][4] + from, head.groups[k][3], k);
    }
  };

  return {
    shadowSize: SHADOW,

    // once a picture: what home.js has decided. c: the camera
    ready(c, s) {
      state = s;
      let at = 0;
      const put = (...v) => {
        U.set(v, at);
        at += v.length;
      };
      const all = (a, n) => {
        U.set(a, at);
        at += n;
      };
      put(...c.matrix);
      put(...s.shadow);
      put(...c.eye, s.exposure, ...c.right, s.time, ...c.up, s.day, ...c.ahead, s.model ? 1 : 0);
      put(...s.sun, s.dark, ...s.sky, 0, ...s.wall, s.open ? 1 : 0);
      put(...s.bath, ...s.half, ...s.high, ...s.shower, ...s.far, ...s.flow, ...s.owner);
      all(s.taps, TAPS * 4);
      all(s.wet, TAPS * 4);
      all(s.lamps, LAMPS * 4);
      all(s.bulbs, LAMPS * 4);
      all(s.balls, BALLS * 4);
      all(s.panes, PANES * 8);
      put(...s.near);
      whole.set(s.cells, at);
      at += s.cells.length;
      put(...s.touch, ...s.table, ...s.hug);
      all(s.limbs, LIMBS.length * 8);
      for (const b of s.covers) blanket(b);
      queue.writeBuffer(uniform, 0, U);
      queue.writeBuffer(places, 0, s.parts, 0, head.groups.length * PART);
    },

    // others are drawn into the shadow picture by functions of theirs,
    shade(encoder, casters, matrix) {
      cast(encoder, casters, shadowView, { matrix, size: SHADOW, hair: true });
    },

    // and into the ones from below: 0 all of them, 1 what is above a table
    below(encoder, casters, matrix, k) {
      cast(encoder, casters, solesViews[k], { matrix, size: SOLES, hair: false });
      const r = encoder.beginRenderPass({ colorAttachments: [{ view: lowsViews[k], loadOp: 'clear', storeOp: 'store' }] });
      r.setPipeline(lowPipe);
      r.setBindGroup(0, lowGroups[k]);
      r.draw(3);
      r.end();
    },

    solid(r) {
      const { order } = state,
        solids = (k) => head.groups[k][5];
      ready(r);
      each(r, before, order, (k) => [0, solids(k)]);
      each(r, ordinary, order, (k) => [0, ordinaries[k]]);
      each(r, solid, order, (k) => [ordinaries[k], solids(k) - ordinaries[k]]);
      for (const c of state.covers) {
        const o = covers.get(c);
        r.setPipeline(quilt);
        r.setBindGroup(1, o.group);
        r.setVertexBuffer(0, o.points);
        r.setIndexBuffer(o.index, 'uint16');
        r.drawIndexed(c.index.length);
      }
      r.setPipeline(sky);
      r.draw(3);
    },

    clear(r) {
      ready(r);
      each(r, clear, [...state.order].reverse(), (k) => head.groups[k].slice(5, 7)); // from far to near
      if (state.bath[2] > state.high[0] - 0.02) {
        r.setPipeline(pool);
        r.draw(32 * 14 * 6);
      }
      if (state.bath[3] > 0.02 || state.flow.some((v) => v > 0.02)) {
        r.setPipeline(stream);
        r.draw(1200, TAPS);
        r.setPipeline(drop);
        r.draw(6, DROPS);
      }
    },

    destroy() {
      for (const m of made) m.destroy();
      made.length = 0;
    },
  };
}
