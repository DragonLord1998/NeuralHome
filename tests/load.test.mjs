// node --test tests/load.test.mjs     Files come although a server is busy for a moment, and never too many are asked for at once
import assert from 'node:assert';
import { createServer } from 'node:http';
import { test } from 'node:test';
import { loader } from '../src/load.js';

// answers: what happens to a file at its first, second ... request; the last one stays. A number is a status, 'break' a line that breaks
// half way, 'silent' no answer at all
async function serve(answers, slow = 0) {
  const seen = {},
    now = { open: 0, most: 0 };
  const server = createServer((q, a) => {
    const name = q.url.split('/').pop(),
      list = answers[name] || [200],
      what = list[Math.min((seen[name] = (seen[name] || 0) + 1), list.length) - 1];
    now.most = Math.max(now.most, ++now.open);
    a.on('close', () => now.open--);
    setTimeout(() => {
      if (what === 'silent') return;
      if (what === 'break') {
        a.writeHead(200, { 'content-length': 100 });
        a.write('half');
        return void setTimeout(() => a.destroy(), 20);
      }
      a.writeHead(what);
      a.end(what === 200 ? `this is ${name}` : 'busy');
    }, slow);
  });
  await new Promise((go) => server.listen(0, '127.0.0.1', go));
  return { base: new URL(`http://127.0.0.1:${server.address().port}/files/`), seen, now, close: () => (server.closeAllConnections(), server.close()) };
}
const text = (r) => r.text(),
  waits = [10, 20, 40];

test('a server that is busy for a moment is asked again', async () => {
  const s = await serve({ once: [503, 200], many: [429, 500, 502, 200], broken: ['break', 200], quiet: ['silent', 200] }),
    get = loader(s.base, { waits, patience: 200 });
  for (const f of ['once', 'many', 'broken', 'quiet', 'good']) assert.equal(await get(f, text), `this is ${f}`);
  assert.deepEqual(s.seen, { once: 2, many: 4, broken: 2, quiet: 2, good: 1 });
  s.close();
});

test('a file that is not there is asked for once, one that is always refused four times', async () => {
  const s = await serve({ gone: [404], never: [503] }),
    get = loader(s.base, { waits });
  await assert.rejects(get('gone', text), /gone could not be loaded \(404\)/);
  await assert.rejects(get('never', text), /never could not be loaded \(503\)/);
  assert.deepEqual(s.seen, { gone: 1, never: 4 });
  s.close();
  await assert.rejects(loader(s.base, { waits })('good', text), /no answer/);
});

test('eight at a time, and a refused file does not hold up the others', async () => {
  const s = await serve({ f3: [404], f5: [503] }, 15),
    get = loader(s.base, { waits }),
    names = Array.from({ length: 45 }, (_, k) => 'f' + k),
    got = await Promise.allSettled(names.map((f) => get(f, text)));
  assert.equal(s.now.most, 8);
  assert.deepEqual(
    got.map((r) => r.status === 'fulfilled'),
    names.map((f) => f !== 'f3' && f !== 'f5'),
  );
  assert.equal(await get('f0', text), 'this is f0'); // and there is still room for more
  s.close();
});
