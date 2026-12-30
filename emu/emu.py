"""The game on this computer: runs build/pkg in Lua 5.5 against a stand-in of the reader (emu/host.lua) and draws the frames.
It checks arguments and limits, but it is not the device: fonts, speed and the screen differ."""
import base64, json, pathlib, zlib
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lupa.lua55 import LuaRuntime

ROOT = pathlib.Path(__file__).resolve().parent.parent
FACES = ['/System/Library/Fonts/Supplemental/Arial.ttf', '/Library/Fonts/Arial.ttf']


CJK = ['/System/Library/Fonts/Hiragino Sans GB.ttc', '/System/Library/Fonts/Supplemental/Arial Unicode.ttf']  # stands for the system font of the reader, only on this computer


@lru_cache(None)
def face(px, cjk=False): return ImageFont.truetype(next(f for f in (CJK if cjk else FACES) if pathlib.Path(f).exists()), px)
def has_cjk(s): return any(c >= '\u2e80' for c in s)


@lru_cache(4096)
def measure(px, s, wide): return int(np.ceil(face(px, has_cjk(s)).getlength(s) * wide))


class Py:
    def __init__(self, emu): self.emu = emu
    def measure(self, px, s): return measure(px, s.decode(), self.emu.wide)
    def layer(self, w, h): return self.emu.add(np.zeros((h, w), bool), np.zeros((h, w), bool))
    def set_bits(self, i, b, y):
        ink, op = self.emu.images[i]; w = ink.shape[1]
        rows = np.unpackbits(np.frombuffer(b, 'u1').reshape(-1, (w + 7) // 8), axis=1)[:, :w]
        ink[y:y + len(rows)] = rows; op[y:y + len(rows)] = True
    def inflate(self, b): return zlib.decompress(b)
    def unbase64(self, b): return base64.b64decode(b, validate=True)
    def file_size(self, n):
        p = self.emu.pkg / 'data' / n.decode()
        return p.stat().st_size if p.exists() and n.decode() in self.emu.listed else None
    def line(self, n, at):
        b = self.emu.file(n.decode())
        return b[at:].split(b'\n', 1)[0] if at < len(b) else None
    def code(self, n): return (self.emu.pkg / (n.decode().replace('.', '/') + '.lua')).read_bytes()
    def disk_get(self, n): return self.emu.disk.get(n.decode())
    def disk_put(self, n, s):
        if s is None: self.emu.disk.pop(n.decode(), None)
        else: self.emu.disk[n.decode()] = s
    def quote(self, s): return json.dumps(s.decode(), ensure_ascii=False).encode()
    def decode(self, s): return self.emu.table(json.loads(s), False)
    def save(self, s):
        if len(s) > 16384: return False
        self.emu.saved = s; return True


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])


MODELS = {'x4_pro': (480, 800), 'x4_neo': (552, 768), 'x45': (688, 1144), 'x6': (758, 1024)}  # the docs, "Adapting to each device"; X4 Classic is touch=False


class Emu:
    def __init__(self, state=None, size=(480, 800), wide=1., keys=None, pkg=ROOT / 'build/pkg', disk=None, books=None, seed=1, locale='ru', heap=2 << 20, touch=True, model=None):
        if model: size = MODELS[model]
        self.pkg, self.wide, self.size, self.saved = pkg, wide, size, None
        self.disk = {} if disk is None else disk; self.images, self.next, self.files = {}, 1, {}
        self.listed = {d['name'] for d in json.loads((pkg / 'manifest.json').read_text())['data_files']}
        self.lua = LuaRuntime(encoding=None, unpack_returned_tuples=True, max_memory=heap)  # the docs promise 2 MB; the numbers and pointers of this computer are twice as wide, so here the same game needs more
        api = Py(self)
        table = self.lua.table_from({k.encode(): getattr(api, k) for k in dir(Py) if k[0] != '_'})
        self.H = self.lua.execute((ROOT / 'emu/host.lua').read_bytes(), table, *size)
        self.touch = touch; self.H[b'ctx'][b'input'][b'pointer'] = touch
        for k in keys or (() if touch else ('left', 'right', 'ok')): self.H[b'keys'][k.encode()] = True
        if model == 'x6': self.H[b'keys'][b'up'] = self.H[b'keys'][b'down'] = None
        self.H[b'seed'] = seed; self.H[b'ctx'][b'i18n'][b'locale'] = locale.encode()
        self.load_cost = self.H[b'start'](self.table(json.loads(state)) if state else None, self.table(books) if books else books)
        self.costs, self.draw_costs, self.commands = [], [], 0
        self.left = False
    def table(self, v, num=True):  # what comes back from the JSON of a save: there keys that look like numbers become numbers
        if isinstance(v, dict): return self.lua.table_from({(int(k) if num and k.lstrip('-').isdigit() else k.encode()): self.table(x, num) for k, x in v.items()})
        if isinstance(v, list): return self.lua.table_from([self.table(x, num) for x in v])
        return v.encode() if isinstance(v, str) else v
    def file(self, n):
        if n not in self.files: self.files[n] = (self.pkg / 'data' / n).read_bytes()
        return self.files[n]
    def add(self, ink, op): i = self.next; self.next += 1; self.images[i] = (ink, op); return i
    def event(self, **ev):
        r, n = self.H[b'input'](self.lua.table_from({k.encode(): v.encode() if isinstance(v, str) else v for k, v in ev.items()}))
        self.costs.append(n)
        if ev.get('key') == 'back' and ev.get('phase') == 'up' and r is False: self.left = True
        return r
    def tap(self, x, y, gesture='tap'):
        self.event(type='pointer', phase='down', x=x, y=y, down_x=x, down_y=y)
        return self.event(type='pointer', phase='up', x=x, y=y, down_x=x, down_y=y, gesture=gesture)
    def swipe(self, x, y, x2, y2, gesture):
        self.event(type='pointer', phase='down', x=x, y=y, down_x=x, down_y=y)
        return self.event(type='pointer', phase='up', x=x2, y=y2, down_x=x, down_y=y, gesture=gesture)
    def key(self, k):
        assert self.H[b'keys'][k.encode()], 'this reader has no key ' + k
        self.event(type='key', key=k, phase='down'); return self.event(type='key', key=k, phase='up')
    def wait(self, ms=2000): d, n = self.H[b'wait'](ms); return d, n
    def ops(self):
        ops, n, c = self.H[b'draw'](); self.draw_costs.append(n); self.commands = max(self.commands, c)
        return [[v for _, v in sorted(o.items())] for o in ops.values()]
    def problems(self): return [p.decode(errors='replace') for p in self.H[b'problems'].values()]
    def g(self): return self.H[b'ctx'][b'state'][b'g']
    def do(self, code, *a): return self.lua.execute(b'local env, H, a, b = ...; local require, ctx = env.require, H.ctx; ' + code.encode(), self.H[b'env'], self.H, *a)
    def zones(self): self.ops(); return [(v[5].decode(), v[6], (v[1] + v[3] / 2, v[2] + v[4] / 2)) for v in self.H[b'env'][b'require'](b'ui')[b'hot'].values()]
    def by_keys(self, cmd, arg):  # a reader without touch: walks with the arrows, or moves the frame to the button and presses OK
        if cmd == 'back': return self.key('back')
        here = {q[0] for q in self.zones()}
        if 'up' in here and 'left' in here:
            if cmd in ('left', 'right', 'up', 'down'): return self.key(cmd)
            self.key('back')
        self.ops(); way = self.do('''local U = require('ui'); local was, from = U.focus, U.pick()
            local function good(i) local q = U.hot[i]; return q[5] == a and (b == nil or q[6] == b) end
            local seen, list = { [from] = '' }, { from }
            for _, i in ipairs(list) do
              if good(i) then U.focus = was; return seen[i] end
              for _, k in ipairs { 'up', 'down', 'left', 'right' } do
                local q = U.hot[i]; U.focus = { q[1] + q[3] / 2, q[2] + q[4] / 2 }; U.step(k); local n = U.pick()
                if not seen[n] then seen[n] = seen[i] .. k .. ' '; list[#list + 1] = n end
              end
            end
            U.focus = was''', cmd.encode(), arg.encode() if isinstance(arg, str) else arg)
        if way is None: raise AssertionError(f'the arrows do not lead to {cmd} {arg}')
        for k in way.decode().split(): self.key(k); self.ops()
        self.key('ok')
    def press(self, cmd, arg=None):  # presses a button that is on the screen; what cannot be seen cannot be pressed
        z = [q for q in self.zones() if q[0] == cmd and (arg is None or q[1] == (arg.encode() if isinstance(arg, str) else arg))]
        if not z: raise AssertionError(f'no button {cmd} {arg}: ' + ' '.join(sorted({q[0] for q in self.zones()})))
        if not self.touch: return self.by_keys(cmd, arg)
        u = self.H[b'env'][b'require'](b'ui'); x, y = z[0][2]; self.tap(int(x * u[b'scale'] + u[b'ox']), int(y * u[b'tall'] + u[b'oy']))
    def shot(self):
        im = Image.new('L', self.size, 255); d = ImageDraw.Draw(im); d.fontmode = '1'
        ink = lambda c: 0 if c >= 8 else 255
        for o in self.ops():
            k = o[0]
            if k == b'clear': d.rectangle((0, 0, *self.size), fill=ink(o[1]))
            elif k == b'rect':
                _, x, y, w, h, c, fill, lw, r = o
                if w <= 0 or h <= 0: continue
                kw = dict(fill=ink(c)) if fill else dict(outline=ink(c), width=lw)
                r = min(r, w // 2, h // 2)
                d.rounded_rectangle((x, y, x + w - 1, y + h - 1), r, **kw) if r else d.rectangle((x, y, x + w - 1, y + h - 1), **kw)
            elif k == b'circle': _, x, y, r, c = o; d.ellipse((x - r + 1, y - r + 1, x + r - 1, y + r - 1), fill=ink(c))
            elif k == b'polygon': d.polygon(o[2:], fill=ink(o[1]))
            elif k == b'text':
                _, x, y, px, c, bold, s = o
                for i in range(1 + bold): d.text((x + i, y + px * 13 // 20 + round(px * .36)), s.decode(), fill=ink(c), font=face(px, has_cjk(s.decode())), anchor='ls')
            elif k == b'pattern':  # what exactly the screen of the reader looks like is not known: a plain ordered one here
                _, x, y, w, h, kind, dens, c = o; yy, xx = np.mgrid[y:y + h, x:x + w]
                on = (BAYER[yy % 4, xx % 4] * 100 < dens * 16) if kind == b'dot' else ((xx + yy) % 8 * 100 < dens * 8)
                im.paste(ink(c), (x, y), Image.fromarray((on * 255).astype('u1')))
            elif k == b'image':
                _, i, x, y, sx, sy, sw, sh, w, h, inv = o; a, m = self.images[i]; a = a ^ m if inv else a
                a, m = (Image.fromarray((v[sy:sy + sh, sx:sx + sw] * 255).astype('u1')).resize((w, h), Image.NEAREST) for v in (~a, m))
                im.paste(a, (x, y), m)
        return im
