// node --test tests/ways.test.mjs     The page and Python find the same ways.
import assert from 'node:assert';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { Ways } from '../src/ways.js';

const root = fileURLToPath(new URL('..', import.meta.url)),
  plan = JSON.parse(readFileSync(root + 'home/flat.json')),
  stands = plan.things.flatMap((t) => t.uses.map((u) => u.stand.slice(0, 2)));

test('ways as in Python', () => {
  const pairs = stands.map((p, k) => [p, stands[(k * 37 + 11) % stands.length]]);
  const code = `
import json, sys
sys.path.insert(0, "python")
from neuralhome import Flat
F = Flat("home/flat.json")
print(json.dumps([F.way(a, b).tolist() for a, b in json.load(sys.stdin)]))`;
  const theirs = JSON.parse(execFileSync(process.env.PYTHON || 'python3', ['-c', code], { cwd: root, input: JSON.stringify(pairs) }));
  const ways = new Ways(plan.walk);
  const long = (w) => w.slice(1).reduce((a, p, i) => a + Math.hypot(p[0] - w[i][0], p[1] - w[i][1]), 0);
  let same = 0;
  pairs.forEach(([a, b], k) => {
    const mine = ways.way(a, b);
    assert.ok(Math.abs(long(mine) - long(theirs[k])) < 0.15, `${a} -> ${b}: ${long(mine)} ${long(theirs[k])}`);
    if (mine.length === theirs[k].length && mine.every((p, i) => Math.hypot(p[0] - theirs[k][i][0], p[1] - theirs[k][i][1]) < 1e-6)) same++;
  });
  assert.ok(same > pairs.length * 0.9, `only ${same} of ${pairs.length} are the same`); // between ways of equal length either may be taken
});
