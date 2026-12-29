"""The game on this computer: runs build/pkg in Lua 5.5 against a stand-in of the reader (emu/host.lua) and draws the frames.
It checks arguments and limits, but it is not the device: fonts, speed and the screen differ."""
import base64, json, pathlib, zlib
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lupa.lua55 import LuaRuntime

ROOT = pathlib.Path(__file__).resolve().parent.parent
FACES = ['/System/Library/Fonts/Supplemental/Arial.ttf', '/Library/Fonts/Arial.ttf']


@lru_cache(None)
def face(px): return ImageFont.truetype(next(f for f in FACES if pathlib.Path(f).exists()), px)


@lru_cache(4096)
def measure(px, s, wide): return int(np.ceil(face(px).getlength(s) * wide))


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
    def save(self, s):
        if len(s) > 16384: return False
        self.emu.saved = s; return True


class Emu:
    def __init__(self, state=None, size=(480, 800), wide=1., keys=None, pkg=ROOT / 'build/pkg'):
        self.pkg, self.wide, self.size, self.saved = pkg, wide, size, None
        self.images, self.next, self.files = {}, 1, {}
        self.listed = {d['name'] for d in json.loads((pkg / 'manifest.json').read_text())['data_files']}
        self.lua = LuaRuntime(encoding=None, unpack_returned_tuples=True)
        api = Py(self)
        table = self.lua.table_from({k.encode(): getattr(api, k) for k in dir(Py) if k[0] != '_'})
        self.H = self.lua.execute((ROOT / 'emu/host.lua').read_bytes(), table, *size)
        if keys: 
            for k in keys: self.H[b'keys'][k.encode()] = True
        self.load_cost = self.H[b'start'](self.table(json.loads(state)) if state else None)
        self.costs, self.draw_costs, self.commands = [], [], 0
        self.left = False
    def table(self, v):  # what comes back from the JSON of a save
        if isinstance(v, dict): return self.lua.table_from({(int(k) if k.lstrip('-').isdigit() else k.encode()): self.table(x) for k, x in v.items()})
        if isinstance(v, list): return self.lua.table_from([self.table(x) for x in v])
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
    def key(self, k): self.event(type='key', key=k, phase='down'); return self.event(type='key', key=k, phase='up')
    def wait(self, ms=2000): d, n = self.H[b'wait'](ms); return d, n
    def ops(self):
        ops, n, c = self.H[b'draw'](); self.draw_costs.append(n); self.commands = max(self.commands, c)
        return [[v for _, v in sorted(o.items())] for o in ops.values()]
    def problems(self): return [p.decode() for p in self.H[b'problems'].values()]
    def run(self): return self.H[b'ctx'][b'state'][b'run']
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
                for i in range(1 + bold): d.text((x + i, y + px * 13 // 20 + round(px * .36)), s.decode(), fill=ink(c), font=face(px), anchor='ls')
            elif k == b'image':
                _, i, x, y, sx, sy, sw, sh, w, h = o; a, m = self.images[i]
                a, m = (Image.fromarray((v[sy:sy + sh, sx:sx + sw] * 255).astype('u1')).resize((w, h), Image.NEAREST) for v in (~a, m))
                im.paste(a, (x, y), m)
        return im
