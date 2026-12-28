// Gets the files of a home: a few at a time, and once more when a server is busy or does not answer.
const BUSY = (status) => status === 429 || status >= 500;

// base: where the files lie. most: so many are asked for at once; waits: milliseconds before each further try; patience: so long an answer may
// take to begin. Gives a function (file, read) => what read makes of the answer; read is part of a try, so a line that breaks counts, too
export function loader(base, { most = 8, waits = [500, 1500, 4000], patience = 20000 } = {}) {
  const queue = [];
  let busy = 0;
  const once = async (file, read) => {
    const stop = new AbortController(),
      late = setTimeout(() => stop.abort(), patience);
    let status = 'no answer';
    try {
      const r = await fetch(new URL(file, base), { signal: stop.signal });
      clearTimeout(late);
      if (!r.ok) status = r.status;
      else return { value: await read(r) };
    } catch {
      // the same as no answer
    } finally {
      clearTimeout(late);
    }
    return { status };
  };
  return async (file, read = (r) => r.blob()) => {
    if (busy >= most) await new Promise((go) => queue.push(go));
    else busy++;
    try {
      for (let k = 0; ; k++) {
        const { status, value } = await once(file, read);
        if (status === undefined) return value;
        if (k >= waits.length || (status !== 'no answer' && !BUSY(status))) throw Error(`${file} could not be loaded (${status})`);
        await new Promise((go) => setTimeout(go, waits[k]));
      }
    } finally {
      if (queue.length)
        queue.shift()(); // the place goes on to the next one
      else busy--;
    }
  };
}
