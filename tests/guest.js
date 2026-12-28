// Somebody for the tests: two balls on top of each other, drawn by code that is not the home's. Shows how others draw into the same pass
// and throw a shadow (docs/interface.md).
export async function createGuest(device, { format, depth, samples }) {
  const code = `
    struct U { view: mat4x4f, at: vec4f, to: vec4f, colour: vec4f, around: vec4f }
    @group(0) @binding(0) var<uniform> u: U;
    struct O { @builtin(position) clip: vec4f, @location(0) n: vec3f }
    fn ball(i: u32) -> vec3f {
      let q = array<vec2u, 6>(vec2u(0, 0), vec2u(1, 0), vec2u(0, 1), vec2u(0, 1), vec2u(1, 0), vec2u(1, 1))[i % 6u] + vec2u(i / 6u % 16u, i / 96u);
      let a = f32(q.x) * 0.392699; let b = f32(q.y) * 0.392699;
      return vec3f(cos(a) * sin(b), cos(b), sin(a) * sin(b));
    }
    @vertex fn vs(@builtin(vertex_index) i: u32, @builtin(instance_index) k: u32) -> O {
      let n = ball(i); let r = select(0.32, 0.18, k == 1u);
      return O(u.view * vec4f(u.at.xyz + vec3f(0.0, select(0.32, 0.8, k == 1u), 0.0) + n * r, 1.0), n);
    }
    @fragment fn fs(i: O) -> @location(0) vec4f {
      let light = u.around.rgb + u.colour.rgb * max(dot(normalize(i.n), u.to.xyz), 0.0);
      return vec4f(pow(clamp(vec3f(0.16, 0.30, 0.62) * light, vec3f(0.0), vec3f(1.0)), vec3f(0.4545)), 1.0);
    }`;
  const module = device.createShaderModule({ code }),
    layout = device.createBindGroupLayout({ entries: [{ binding: 0, visibility: GPUShaderStage.VERTEX | GPUShaderStage.FRAGMENT, buffer: {} }] }),
    whole = device.createPipelineLayout({ bindGroupLayouts: [layout] }),
    make = (o, form, count) =>
      device.createRenderPipelineAsync({
        layout: whole,
        vertex: { module, entryPoint: 'vs' },
        ...o,
        multisample: { count },
        depthStencil: { format: form, depthWriteEnabled: true, depthCompare: 'less' },
      });
  const seen = await make({ fragment: { module, entryPoint: 'fs', targets: [{ format }] } }, depth, samples),
    shadow = await make({}, 'depth32float', 1);
  const set = () => {
    const buffer = device.createBuffer({ size: 128, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    return { buffer, group: device.createBindGroup({ layout, entries: [{ binding: 0, resource: { buffer } }] }) };
  };
  const eye = set(),
    suns = [set(), set(), set()], // the home asks for up to three pictures: from the light, and one or two from below
    zero = [0, 0, 0, 0];
  let at = [0, 0, 0],
    turn = 0;
  const put = (s, view, l) =>
    device.queue.writeBuffer(
      s.buffer,
      0,
      new Float32Array([...view, ...at, 0, ...(l ? [...l.to, 0, ...l.colour, 0, ...l.around, 0] : [...zero, ...zero, ...zero])]),
    );
  const draw = (pass, pipeline, s) => {
    pass.setPipeline(pipeline);
    pass.setBindGroup(0, s.group);
    pass.draw(768, 2);
  };
  return {
    place: (p) => (at = p),
    // the places of a few joints, by role: enough for cushions, blankets and shadows
    get roles() {
      return { hips: [at[0], at[1] + 0.3, at[2]], chest: [at[0], at[1] + 0.6, at[2]], head: [at[0], at[1] + 0.8, at[2]] };
    },
    draw(pass, view, light) {
      put(eye, view, light);
      draw(pass, seen, eye);
    },
    cast(pass, { matrix }) {
      const sun = suns[turn++ % 3];
      put(sun, matrix);
      draw(pass, shadow, sun);
    },
  };
}
