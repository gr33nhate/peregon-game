"""The web version against the emulator:  .venv/bin/python tests/test_web.py   (needs Node; run tools/build.py first)
A bot plays a whole game in emu/emu.py. The same touches are repeated in web/host.js, and every frame must be the same: commands, texts and pictures."""
import hashlib, json, pathlib, subprocess, sys, tempfile
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'emu'), str(ROOT / 'tests')]
import emu as E  # noqa: E402
import bot as B  # noqa: E402

NODE = r"""
const fs = require('fs'), path = require('path'), crypto = require('crypto'), [root, file] = process.argv.slice(1).filter(a => a !== '[eval]').slice(-2);
const { LuaWasm } = require(path.join(root, 'web/vendor/wasmoon/index.js')), { Peregon } = require(path.join(root, 'web/host.js'));
(async () => {
  const t = JSON.parse(fs.readFileSync(file)), pkg = path.join(root, 'build/pkg'), code = {}, data = {}, disk = {}, layers = [];
  for (const f of fs.readdirSync(pkg)) if (f.endsWith('.lua')) code[f.slice(0, -4)] = fs.readFileSync(path.join(pkg, f));
  for (const f of fs.readdirSync(path.join(pkg, 'data'))) data[f] = new Uint8Array(fs.readFileSync(path.join(pkg, 'data', f)));
  const lua = await LuaWasm.initialize(path.join(root, 'web/vendor/wasmoon/glue.wasm'));
  let saved = null;
  const g = Peregon.open({ lua, code, data, host: fs.readFileSync(path.join(root, 'emu/host.lua'), 'utf8'), web: fs.readFileSync(path.join(root, 'web/web.lua'), 'utf8'), locale: 'ru', seed: t.seed, saved: null,
    disk: { get: k => disk[k] ?? null, put: (k, v) => { v === null ? delete disk[k] : disk[k] = v; } }, save: s => { saved = s; },
    measure: (px, s) => { const w = t.widths[px + '|' + s]; if (w === undefined) throw Error('a text the emulator did not have: ' + s); return w; },
    layer: (w, h) => { layers.push(Buffer.alloc((w + 7 >> 3) * h)); layers[layers.length - 1].row = w + 7 >> 3; return layers.length; },
    bits: (i, b, y) => { layers[i - 1].set(b, y * layers[i - 1].row); } });
  g.call('start'); let n = 0, slow = 0;
  for (const [i, s] of t.steps.entries()) {
    const at = performance.now();
    if (s[0] === 'pointer') g.call('pointer', ...s.slice(1)); else if (s[0] === 'wait') g.call('wait', s[1]);
    else { const h = crypto.createHash('md5').update(g.call('draw')); if (s[2]) for (const l of layers) h.update(l); if (h.digest('hex') !== s[1]) { console.log(`frame ${n} (step ${i} of ${t.steps.length}) differs`); process.exit(1); } n++; }
    slow = Math.max(slow, performance.now() - at);
  }
  const p = Buffer.from(g.call('problems')).toString(); if (p) { console.log(p.slice(0, 600)); process.exit(1); }
  if (saved !== t.saved) { console.log('the saves differ'); process.exit(1); }
  console.log(`${n} frames are the same, the slowest step ${slow.toFixed(0)} ms`);
})().catch(e => { console.log(e.message.slice(0, 1500)); process.exit(1); });
"""


def record(plan, seed):
    steps, widths = [], {}

    class Rec(E.Emu):
        def event(self, **ev):
            r = super().event(**ev); assert ev['type'] == 'pointer'; steps.append(['pointer', ev['phase'], ev['x'], ev['y'], ev['down_x'], ev['down_y'], ev.get('gesture')]); return r
        def wait(self, ms=2000): r = super().wait(ms); steps.append(['wait', ms]); return r
        def ops(self):
            ops = super().ops(); full = len(steps) % 9 == 0  # the pictures themselves in every ninth step
            h = hashlib.md5(b'\x1e'.join(b'\x1f'.join(v if isinstance(v, bytes) else str(v).encode() for v in o) for o in ops))
            if full: [h.update(np.packbits(self.images[i][0], axis=1).tobytes()) for i in sorted(self.images)]
            steps.append(['draw', h.hexdigest(), full]); return ops
    was = E.measure
    def measure(px, s, wide): w = was(px, s, wide); widths[f'{px}|{s}'] = w; return w
    E.measure, B.Emu = measure, Rec
    b = B.Bot(plan, seed, books=False); end = b.play()
    return end, dict(seed=seed, steps=steps, widths=widths, saved=b.e.saved.decode())


def check(plan, seed):
    end, t = record(plan, seed)
    with tempfile.NamedTemporaryFile('w', suffix='.json') as f:
        json.dump(t, f); f.flush(); r = subprocess.run(['node', '-e', NODE, str(ROOT), f.name], capture_output=True, text=True, timeout=300)
    return r.returncode == 0, f'{plan} {seed} ({end}): {(r.stdout or r.stderr).strip()[:1500]}'


if __name__ == '__main__':
    import multiprocessing as mp
    with mp.Pool(3) as pool: out = pool.starmap(check, [('line', 2), ('home', 7), ('cruel', 1)])
    for ok, s in out: print('ok  ' if ok else 'FAIL', s)
    sys.exit(0 if all(ok for ok, _ in out) else 1)
