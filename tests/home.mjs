// For the tests: a home without a browser. It has everything but its drawing
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { inflateRawSync } from 'node:zlib';
import { Home } from '../src/home.js';

export const root = fileURLToPath(new URL('..', import.meta.url));

export function open(name = 'flat') {
  const plan = JSON.parse(readFileSync(`${root}home/${name}.json`)),
    file = inflateRawSync(readFileSync(`${root}home/${plan.mesh}`)),
    raw = file.buffer.slice(file.byteOffset, file.byteOffset + file.length),
    long = new DataView(raw).getUint32(0, true),
    head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, long))),
    types = { Uint8Array, Int8Array, Uint16Array, Int16Array, Uint32Array },
    data = Object.fromEntries(head.arrays.map(([k, type, at, n]) => [k, new types[type](raw, 4 + long + at, n)]));
  return new Home(plan, head, data, { ready() {}, shade() {}, below() {}, destroy() {} });
}
