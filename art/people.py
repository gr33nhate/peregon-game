"""People put together from parts: an engraved face of any age and mood, clothes, hats, and the same person at full height.
The idea is the face generator of Life17 (parts, solid black, hatching, white cuts); here the hatching follows the form and grows thicker
in the shade, hair is laid strand by strand, the proportions are numbers, not a choice of six, and the head can be turned.
    python art/people.py    build/people*.png to look at"""
import math, pathlib, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import press
ROOT = pathlib.Path(__file__).resolve().parent.parent
SS = 4


def smooth(p, open=False, k=8):
    """A soft line through the points (Catmull-Rom)."""
    n = len(p); at = (lambda i: p[max(0, min(n - 1, i))]) if open else (lambda i: p[i % n]); out = []
    for i in range(n - 1 if open else n):
        a, b, c, d = at(i - 1), at(i), at(i + 1), at(i + 2)
        for q in range(k):
            t = q / k; out.append(tuple(.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    if open: out.append(tuple(p[-1]))
    return out
def P(*v): return list(zip(v[::2], v[1::2]))
def oval(x, y, rx, ry=None, n=28, a0=0., a1=2 * math.pi): ry = ry or rx; return [(x + math.cos(a0 + (a1 - a0) * i / n) * rx, y + math.sin(a0 + (a1 - a0) * i / n) * ry) for i in range(n + 1)]


class Sheet:
    """One layer of the picture: opaque paint, a soft shade that turns into hatching, and lines."""
    def __init__(self, w, h, scale, ox=0., oy=0.):
        self.w, self.h, self.s, self.ox, self.oy = w, h, scale, ox, oy; W, H = w * SS, h * SS
        self.g = np.ones((H, W), 'float32'); self.a = np.zeros((H, W), bool); self.sh = np.zeros((H, W), 'float32'); self.pat = np.zeros((H, W), 'uint8'); self.clip = None
    def xy(self, p): return [((x + self.ox) * self.s * SS, (y + self.oy) * self.s * SS) for x, y in p]
    def area(self, p):
        im = Image.new('L', (self.w * SS, self.h * SS)); ImageDraw.Draw(im).polygon(self.xy(p), fill=255); m = np.asarray(im) > 127
        return m if self.clip is None else m & self.clip
    def fill(self, p, tone=1., pat=0): m = self.area(p); self.g[m] = tone; self.a[m] = True; self.sh[m] = 0; self.pat[m] = pat; return m
    def shade(self, p, dark, soft=3., inside=None):
        im = Image.new('L', (self.w * SS, self.h * SS)); ImageDraw.Draw(im).polygon(self.xy(p), fill=255)
        q = np.asarray(im.filter(ImageFilter.GaussianBlur(soft * self.s * SS * .5)), 'float32') / 255 * dark
        if inside is not None: q = np.where(inside, q, 0)
        if self.clip is not None: q = np.where(self.clip, q, 0)
        self.sh = 1 - (1 - self.sh) * (1 - q)
    def line(self, p, w0=1.2, w1=None, tone=0., mid=None, inside=None):
        """A stroke from w0 through mid to w1, in dots of the finished picture."""
        w1 = w0 if w1 is None else w1; mid = (w0 + w1) / 2 if mid is None else mid; q = self.xy(p); n = max(1, len(q) - 1)
        im = Image.new('L', (self.w * SS, self.h * SS)); d = ImageDraw.Draw(im)
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(q, q[1:])):
            t = (i + .5) / n; w = (w0 + (mid - w0) * t * 2 if t < .5 else mid + (w1 - mid) * (t * 2 - 1)) * SS; r = w / 2
            l = math.hypot(x1 - x0, y1 - y0) or 1; m = max(1, int(l / max(.6, r * .5)))
            for k in range(m + 1): x, y = x0 + (x1 - x0) * k / m, y0 + (y1 - y0) * k / m; d.ellipse((x - r, y - r, x + r, y + r), fill=255)
        m = np.asarray(im) > 127
        if inside is not None: m = m & inside
        if self.clip is not None: m = m & self.clip
        self.g[m] = tone; self.a[m] = True; self.sh[m] = 0; self.pat[m] = 9; return m
    def round(self, m, r, dark=.6):  # a solid thing is darker towards its edges
        q = np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r * self.s * SS)), 'float32') / 255
        self.sh = np.where(m, 1 - (1 - self.sh) * (1 - np.clip((1 - q) * 1.7, 0, 1) * dark), self.sh)
    def done(self):  # -> light, solid, shade, pattern: at the size of the picture
        f = lambda a: a.reshape(self.h, SS, self.w, SS).mean((1, 3)); a = f(self.a.astype('float32')); g = f(np.where(self.a, self.g, 0)) / np.maximum(a, 1e-6)
        return np.where(a >= .5, g, 1), a >= .5, f(self.sh), self.pat[SS // 2::SS, SS // 2::SS]


def weave(w, h, cx, cy):
    """What light a dot must have to stay white. 0: grain; 1: engraver's lines that bend round the face; 2: cloth, the other way; 9: a hard edge."""
    y, x = np.mgrid[0:h, 0:w].astype('float32'); tri = lambda t: np.abs((t % 1) * 2 - 1) * .9 + .06
    u = (x - cx) / w; b = press.lines('grain', h, w) * .94 + .03
    skin = tri((y * .80 - x * .42 + 16 * u * u * np.sign(cx - x)) / 3.7); cloth = tri((y * .62 + x * .72) / 4.3)
    return {0: b, 1: skin, 2: cloth, 3: tri((x + y * .12) / 4.), 9: np.full((h, w), .5, 'float32')}


def ink(layer, T, skin=1):
    """light, solid, shade -> (ink, mask): where nothing solid lies the shade alone becomes lines."""
    g, a, s, p = layer; v = g * (1 - s); out = np.zeros(g.shape, bool)
    for k, t in T.items(): m = a & (p == k); out[m] = v[m] < t[m]
    sh = ~a & ((1 - s) < T[skin]) & (s > .06); return out | sh, a | sh


# ------------------------------------------------------------------------------------------------------------------ parts
FACES = {  # half of the outline, crown to chin, in hundredths: long, round, square, narrow, heavy, soft
    'oval': P(0, 13, 17, 16, 27, 29, 29, 46, 27, 61, 20, 76, 9, 86, 0, 88), 'round': P(0, 15, 19, 18, 30, 32, 32, 49, 30, 64, 22, 77, 10, 85, 0, 86), 'square': P(0, 14, 19, 17, 28, 30, 29, 47, 28, 64, 24, 78, 12, 87, 0, 88),
    'long': P(0, 11, 16, 14, 25, 28, 27, 46, 25, 63, 19, 79, 9, 90, 0, 92), 'heavy': P(0, 14, 18, 17, 27, 30, 29, 46, 31, 64, 28, 79, 15, 88, 0, 90), 'heart': P(0, 14, 19, 17, 29, 30, 30, 46, 26, 61, 17, 76, 7, 86, 0, 88),
    'child': P(0, 12, 20, 15, 31, 30, 32, 49, 30.5, 63, 22, 75, 9, 82, 0, 83)}
LOOK = dict(sex='m', age=35, face='oval', w=1., jaw=1., turn=.35, hair='short', tone='dark', eyes=1., lid=.35, tilt=0., gap=12.4, brow=1., arch=0., nose=1., nw=1., hump=0., mouth=1., lips=1., beard=None, coat='jacket', cloth=.35, hat=None, glasses=None,
            marks=(), scarf=None, mood='calm', gear=None, skin=1., hold=None, skirt=False, fat=1., legs=.2, tall=1.)
MOODS = {'calm': (0, 0, 0), 'glad': (1, .3, .25), 'grim': (-.8, -1, .15), 'fear': (-.4, 1.3, -.35)}  # corners of the mouth, inner ends of the brows, lids


class Face:
    def __init__(self, size=(192, 208), scale=1.86, ox=1.6, oy=0., **look):
        self.L = {**LOOK, **look}; (self.w, self.h), self.scale, self.ox, self.oy = size, scale, ox, oy; self.layers = []; self.rnd = random.Random(repr(sorted((k, str(v)) for k, v in self.L.items())))
        a = self.L['age']; self.kid = a < 14; self.old = max(0, min(1, (a - 42) / 26)); self.fem = self.L['sex'] == 'f'; self.t = self.L['turn']
        if self.kid: self.L['face'] = 'child'
        half = [(x * self.L['w'] * (self.L['jaw'] if y > 62 else 1), y) for x, y in FACES[self.L['face']]]; self.half = half
        # a turned head: the far cheek is drawn in, the chin follows the nose
        t = self.t; far = lambda x, y: 50 + x * (1 - .10 * abs(t) * (1 if x * t > 0 else -.25)) + t * 3.2 * max(0, (y - 40) / 48)
        self.head = smooth([far(x, y) and (far(x, y), y) for x, y in half] + [(far(-x, y), y) for x, y in half[-2:0:-1]])
        self.ew = max(x for x, y in half); self.ey = 53.5 if self.kid else 49.5; self.ny = 64 if self.kid else 65.5; self.my = 72 if self.kid else 75.5; self.chin = half[-1][1]
        self.mood = MOODS[self.L['mood']]
    def X(self, x, z=1.):  # a feature x to the right of the middle of the face, standing z out of it
        return 50 + x * (1 - .13 * abs(self.t) * (1 if x * self.t > 0 else -.2)) + self.t * 5.2 * z
    def sheet(self, name): s = Sheet(self.w, self.h, self.scale, self.ox, self.oy); self.layers.append((name, s)); return s

    # ---- hair: a mass with strands laid between guide lines
    def mass(self, s, shape, guides, n=26, inside=None, tone=None, wide=1.):
        tone = tone or self.L['tone']; base, lo, hi, wd = {'black': (0., .9, 1., .8), 'dark': (0., .8, 1., 1.), 'brown': (.26, 0., .9, .9), 'fair': (1., 0., .3, 1.), 'grey': (.94, 0., .45, .85), 'white': (1., 0., .5, .7)}[tone]
        m = s.fill(shape, base, 0); r = self.rnd; keep = s.clip; s.clip = m if keep is None else m & keep
        for i in range(n):
            q = (i + r.uniform(.1, .9)) / n * (len(guides) - 1); k = min(int(q), len(guides) - 2); f = q - k; a, b = smooth(guides[k], True, 6), smooth(guides[k + 1], True, 6)
            c = [(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f) for (x0, y0), (x1, y1) in zip(a, b)]; u = r.uniform(0, .35); v = r.uniform(.6, 1.); c = c[int(u * len(c)):max(int(v * len(c)), int(u * len(c)) + 3)]
            white = tone in ('black', 'dark') or tone == 'brown' and r.random() < .35
            s.line(c, .3, .2, 1. if white else lo if lo == 0 else .0, wd * wide * r.uniform(.5, 1.5))
        s.clip = keep; s.line(shape + shape[:1], 1.15, 1.15, 0.)

    def back_hair(self):
        h = self.L['hair']; s = self.sheet('back')
        if h in ('long', 'waves', 'bob'):
            lo = {'long': 101, 'waves': 94, 'bob': 77}[h]; w = {'long': 37, 'waves': 41, 'bob': 38}[h]
            p = smooth(P(50 - w, lo, 50 - w - 1, 60, 50 - w + 4, 28, 33, 8, 50, 4, 67, 8, 46 + w, 28, 51 + w, 60, 50 + w, lo, 50 + w * .5, lo + 3, 50, lo - 4, 50 - w * .5, lo + 3))
            self.mass(s, p, [P(40, 8, 50 - w + 5, 40, 50 - w + 2, 70, 50 - w + 3, lo), P(45, 8, 30, 40, 27, 70, 30, lo), P(55, 8, 70, 40, 73, 70, 70, lo), P(60, 8, 45 + w, 40, 48 + w, 70, 47 + w, lo)], 34)

    def neck(self):
        s = self.sheet('body'); fat = {'heavy': 1.12, 'round': 1.05}.get(self.L['face'], 1.) * (.82 if self.fem or self.kid else 1); n = 14.2 * fat; c = 50 + self.t * 1.5
        m = s.fill(smooth(P(c - n, 70, c - n + .4, 86, c - n - 5, 97, c - n - 12, 106, c + n + 12, 106, c + n + 5, 97, c + n - .4, 86, c + n, 70)), 1., 1)
        s.shade(P(c - n - 1, 74, c + n + 1, 74, c + n + 2, 99, c + 3, 93, c - n - 1, self.chin + 1), .8, 3, m)
        s.line(smooth(P(c - n, 78, c - n + .3, 87, c - n - 4, 96), True), 1.2, .8); s.line(smooth(P(c + n, 78, c + n - .3, 87, c + n + 4, 96), True), 1.2, .8)
        if not self.kid: s.line(P(c - 3, 98, c - 1.5, 91), .9, .3); s.line(P(c + 5, 98, c + 3.2, 90), .9, .3)
        self.clothes(s, c)
        if self.L['scarf']: self.wrap(s, c)

    def clothes(self, s, c):
        k, v = self.L['coat'], self.L['cloth']; w = {'heavy': 1.06}.get(self.L['face'], 1.) * (.84 if self.kid else .93 if self.fem else 1.); W = lambda x: 50 + (x - 50) * w
        body = smooth([(W(x), y) for x, y in P(-8, 124, -5, 106, 10, 98.5, 30, 94, 38, 90, 50, 97, 62, 90, 70, 94, 90, 98.5, 105, 106, 108, 124)]); L = lambda *q: [(W(x), y) for x, y in P(*q)]
        pat = 2 if .2 < v < .9 else 0; m = s.fill(body, v, pat); s.shade(L(66, 88, 112, 96, 112, 124, 70, 124), .42, 6, m); s.shade(L(-8, 118, 40, 108, 46, 124, -8, 126), .3, 6, m)
        for q in (L(8, 112, 14, 104, 24, 99), L(92, 112, 86, 104, 77, 99)): s.line(smooth(q, True), .4, .3, 0. if v > .3 else 1., 1.1)
        dark = 0. if v > .3 else 1.
        if k in ('jacket', 'worker', 'uniform', 'leather'):
            s.fill(L(41, 91, 50, 113, 59, 91, 50, 97), 1. if k != 'leather' else .0, 0); s.shade(L(50, 92, 60, 90, 54, 113), .5, 2)
            if k == 'worker': s.fill(smooth(L(39, 93, 50, 100, 61, 93, 60, 104, 50, 110, 40, 104)), .0); [s.line(L(41 + i * 3, 97 + abs(3 - i) * -.6, 41.5 + i * 3, 107 - abs(3 - i)), .7, .5, 1.) for i in range(1, 6)]
            for q in (1, -1):
                f = lambda *z: [(W(50 + q * (x - 50)), y) for x, y in P(*z)]; col = f(38, 88.5, 29, 95, 35, 106, 47.5, 114, 41, 98)
                s.fill(col, min(1, v + .18) if v > .1 else .12, pat); s.line(col + col[:1], 1.2, 1.2, 0. if v > .12 else 1.)
                if v <= .12: s.line(col + col[:1], .7, .7, 1.)
            s.line(L(49.5, 113, 49.5, 124), 1.3, 1.3, dark)
            if k == 'uniform':
                for q in (17, 83): z = L(q - 9, 101.5, q + 8, 98.5, q + 8, 103, q - 9, 106); s.fill(z, 0.); s.line(z + z[:1], 1., 1., 1.); s.line(L(q - 4, 103.6, q + 3, 101.4), 1., 1., 1.)
            if k == 'worker': [s.line(L(x, 97, x + (50 - x) * .08, 124), 2.2, 2.2, 0.) for x in (26, 74)]
        elif k == 'coat':     # a doctor's
            s.fill(L(40, 91, 50, 112, 60, 91, 50, 97), .55, 2)
            for q in (1, -1): f = lambda *z: [(W(50 + q * (x - 50)), y) for x, y in P(*z)]; col = f(38, 89, 31, 97, 36, 103, 33, 107, 48, 121, 42, 99); s.fill(col, 1.); s.line(col + col[:1], 1.2)
            s.line(smooth(L(33, 95, 30, 108, 35, 116), True), 2.2, 2.2, .0); s.line(smooth(L(67, 95, 71, 108, 66, 112), True), 2.2, 2.2, .0); s.fill([(W(66) + math.cos(a) * 2.8, 114 + math.sin(a) * 2.8) for a in np.linspace(0, 6.3, 14)], 0.)
        elif k == 'sweater':
            for d, z in ((0, 1.3), (4, 1.)): s.line(smooth(L(37 - d, 90.5 + d * .4, 42 - d * .5, 98 + d, 50, 101 + d * 1.3, 58 + d * .5, 98 + d, 63 + d, 90.5 + d * .4), True), z, z, dark)
            for i in range(12): a = .35 + i * .22; s.line([(W(50 + math.cos(a) * 14), 89 + math.sin(a) * 12), (W(50 + math.cos(a) * 17), 89 + math.sin(a) * 15.5)], .8, .8, dark)
            for i in range(-3, 14): x = i * 8; s.line(L(x, 113, x + 4, 109, x + 8, 113), .9, .9, dark)
        elif k == 'apron':
            s.line(smooth(L(38, 91, 43, 99, 50, 102, 57, 99, 62, 91), True), 1.3, 1.3, dark); z = L(30, 103, 70, 103, 72, 124, 28, 124); s.fill(z, 1.); s.line(z + z[:1], 1.3); s.line(L(31, 104, 37, 91), 2.4, 2.); s.line(L(69, 104, 63, 91), 2.4, 2.); s.shade(L(58, 103, 72, 103, 72, 124, 62, 124), .35, 4)
        elif k == 'hood':
            z = smooth(L(28, 86, 20, 98, 36, 108, 50, 113, 64, 108, 80, 98, 72, 86, 62, 95, 50, 100, 38, 95)); s.fill(z, min(1, v + .16), pat); s.line(z + z[:1], 1.3, 1.3, dark); s.shade(L(52, 98, 76, 86, 84, 98, 60, 112), .4, 4)
            for q in (44, 56): s.line(smooth(L(q, 108, q - 1, 115, q, 122), True), 1.4, 1.8, dark)
        elif k == 'dress':
            for q in (1, -1): col = [(W(50 + q * x), y) for x, y in P(0, 98, 11, 90, 16, 96, 9, 105, 1, 101)]; s.fill(smooth(col), 1.); s.line(smooth(col) + smooth(col)[:1], 1.1)
            for x, y in ((14, 106), (26, 112), (74, 112), (88, 107), (36, 105), (64, 106), (50, 113)): s.line(oval(W(x), y, 1.5, 1.5, 8), .9, .9, dark)
        s.line(body[:-8], 1.4, 1.4, 0.)

    def wrap(self, s, c):
        v = self.L['scarf']; w = .86 if self.kid or self.fem else 1.; f = lambda *q: [(c + (x - 50) * w, y) for x, y in P(*q)]
        a = smooth(f(28, 86, 27, 95, 38, 101, 50, 103, 63, 101, 73, 95, 72, 86, 62, 91, 50, 93.5, 38, 91)); m = s.fill(a, v, 3 if .1 < v < .95 else 0); s.shade(f(54, 90, 76, 84, 76, 98, 58, 103), .5, 4, m); s.line(a + a[:1], 1.35, 1.35, 0. if v > .1 else 1.)
        for q in ((31, 92, 42, 96.5, 55, 97.5, 66, 95), (36, 97.5, 46, 100, 55, 100.5)): s.line(smooth(f(*q), True), .4, .3, 0. if v > .3 else 1., 1.3)
        e = f(57, 98, 68, 97, 72, 116, 60, 118); s.fill(e, v, 3 if .1 < v < .95 else 0); s.line(e + e[:1], 1.3, 1.3, 0. if v > .1 else 1.)
        for i in range(5): s.line(f(60.6 + i * 2.8, 117.4 - i * .4, 60.8 + i * 2.8, 121 - i * .4), .9, .7)

    def skull(self):
        s = self.sheet('head'); t = self.t
        for q in (-1, 1):  # ears; the near one is larger
            if q * t > .55: continue
            z = 1 - .3 * q * t; x = 50 + q * (self.ew - .6) * (1 - (.10 * t if q > 0 else -.0)); y = self.ey; e = smooth([(x, y - 5), (x + q * 4.2 * z, y - 7), (x + q * 6.4 * z, y - 1), (x + q * 4.4 * z, y + 7), (x + q * .5, y + 11)])
            s.fill(e, 1., 1); s.shade(e, .5 if q > 0 else .15, 2); s.line(e + e[:1], 1.2); s.line(smooth([(x + q * 4.4 * z, y - 3.6), (x + q * 2 * z, y), (x + q * 3.4 * z, y + 4)], True), .5, .4, 0., 1.)
        m = s.fill(self.head, 1., 1); self.skin = m; X = self.X; w = self.ew; ey, ny, my = self.ey, self.ny, self.my
        dk = .55 if self.kid else .95
        # light from the upper left: temple, cheekbone, jaw, under the lip
        s.shade(smooth([(50 + w * .60, 16), (50 + w * .92, 32), (50 + w * .70, 48), (50 + w * .72, 60), (50 + w * .44, 73), (50 + w * .22, 92), (110, 92), (110, 16)]), .52 * dk, 4.5, m)
        s.shade([(50 + w * .86, 26), (50 + w * .80, 60), (50 + w * .56, 78), (50 + w * .3, 92), (112, 92), (112, 26)], .42 * dk, 4, m)
        s.shade([(50 - w * 1.05, 40), (50 - w * .93, 60), (50 - w * .62, 78), (50 - w * .4, 88), (0, 90), (0, 40)], .24, 4, m)
        if not self.kid:
            g = .16 + .30 * self.old + (.12 if self.L['face'] in ('long', 'heart') and not self.fem else 0)
            s.shade(smooth([(X(19, .4), ny - 4), (X(24, .2), ny - 2), (X(17, .4), my + 6), (X(13, .6), my + 2)]), g, 4, m); s.shade(smooth([(X(-20, .4), ny - 3), (X(-25, .2), ny - 1), (X(-17, .4), my + 6), (X(-14, .6), my + 2)]), g * .8, 4, m)
        s.shade(smooth([(X(-5), my + 5), (X(5), my + 5), (X(4), my + 8), (X(-4), my + 8)]), .42, 1.6, m)
        lo = [p for p in self.head if p[1] > 30]; k = next(i for i in range(len(lo)) if lo[i][0] < lo[i - 1][0] and i > 3) if 0 else 0
        s.line(self.head + self.head[:1], 1.5)
        # what the years add
        o = self.old
        if o > .1:
            for q in (-1, 1):
                s.line(smooth([(X(q * 7.4), ny), (X(q * 11.8, .8), my - 4), (X(q * 12.2, .8), my + 1)], True), .5, .3, 0., .7 + o * .7)
                if o > .45: s.line(smooth([(X(q * 13.8, .7), my + 2), (X(q * 14.6, .7), my + 6), (X(q * 13, .7), my + 10)], True), .4, .3, 0., .9)
                if o > .3:
                    x = X(q * (self.L['gap'] + 8.6), .4)
                    for d in (-1, 0, 1): s.line([(x, ey + d * 1.7), (x + q * 4, ey + d * 4 - .4)], .7, .3)
            for i in range(1 + int(o * 2.4)): y = 32.5 - i * 4; s.line(smooth([(X(-13 + i * 2), y + .8), (X(-5), y - .6), (X(5), y + .3), (X(13 - i * 2), y - .3)], True), .3, .3, 0., .95)
        for k in self.L['marks']: self.mark(s, k)

    def mark(self, s, k):
        X, ey, ny, my, r = self.X, self.ey, self.ny, self.my, random.Random(4)
        if k == 'freckles': [s.line([(X(q * r.uniform(4, 17), .7), ny - 4 + r.uniform(-3, 4))] * 2, .8) for q in (-1, 1) for _ in range(8)]
        elif k == 'mole': s.line([(X(11, .7), my - 3)] * 2, 2.2)
        elif k == 'scar':
            q = smooth([(X(-15, .6), ey - 14), (X(-12, .7), ey - 2), (X(-13.5, .7), ey + 9), (X(-10, .7), ey + 19)], True); s.line(q, 2.6, 2., 1., 3.2); s.line(q, .5, .5, 0., 1.4)
            for i in (6, 14, 18, 22):
                if i < len(q): x, y = q[i]; s.line([(x - 2.4, y - .6), (x + 2.4, y + .6)], .8, .6)
        elif k == 'cut': s.line([(X(13, .6), my - 8), (X(18, .4), my + 1)], .6, .4, 0., 1.3)
        elif k == 'tape': z = [(X(-19, .5), ny - 3), (X(-10, .7), ny - 6), (X(-9, .7), ny - 2.4), (X(-18, .5), ny + .8)]; s.fill(z, 1.); s.line(z + z[:1], 1.)
        elif k == 'soot': s.shade(smooth([(X(9, .7), ny - 3), (X(19, .4), ny - 6), (X(20, .4), ny + 2), (X(11, .7), ny + 4)]), .75, 2.4, self.skin); s.shade(smooth([(X(-13), 27), (X(-3), 25), (X(-6), 32)]), .6, 2.4, self.skin)
        elif k == 'burn': s.shade(smooth([(X(14, .5), ey + 5), (X(25, .2), ey), (X(23, .2), my + 4), (X(12, .7), my + 5)]), .6, 1.2, self.skin)

    def eyes(self):
        s = self.sheet('eyes'); L = self.L; X, ey = self.X, self.ey; corner, inner, lid = self.mood; size = L['eyes'] * (1.3 if self.kid else 1.06 if self.fem else 1.); lidk = max(0, min(.8, L['lid'] + lid + .22 * self.old))
        for q in (-1, 1):
            g = L['gap'] * (1.04 if self.kid else 1); near = 1 - .10 * self.t * q; f = lambda x, y: (X(q * g + q * x * near * size, .85), ey + y * size - (x * L['tilt'] * .12))
            hu, hd = 4.5, 2.7
            sock = smooth([f(-7.5, -2), f(-3, -7), f(5, -6.6), f(8.4, -1), f(4, 3.4), f(-4, 3)]); s.shade(sock, (.42 if q > 0 else .28) * (.45 if self.kid else 1), 2.6)
            s.shade(smooth([f(-9.4, -8), f(-6, -7), f(-6.4, 2.4), f(-9.4, 4)]), (.55 if q > 0 else .3) * (.4 if self.kid else 1), 1.8)
            up = smooth([f(-6.2, 1.1), f(-3.2, -2.4), f(1, -hu + .3), f(4.8, -2.4), f(7, .4)], True); dn = smooth([f(7, .4), f(3.6, hd - .4), f(-.6, hd), f(-4, 1.9), f(-6.2, 1.1)], True); eye = up + dn[1:]
            m = s.fill(eye, 1.); s.shade([f(-8, -6), f(8, -6), f(8, -2), f(-8, -1.6)], .55, .8, m)
            ix, iy = f(q * self.t * 1.2 * 1 + .2, -.8); r = 3.05 * size; keep = s.clip; s.clip = m
            s.fill(oval(ix, iy, r), .30 if L['tone'] in ('fair', 'grey', 'white', 'brown') else .0, 0); s.line(oval(ix, iy, r), .9); s.fill(oval(ix, iy, r * .5), 0.); s.fill(oval(ix - r * .36, iy - r * .42, max(.62, r * .30)), 1.)
            if lidk > .05:  # the lid comes down over the iris
                d = lidk * (hu + hd) * .62; lidp = [f(-7, -7), f(8, -7)] + [(x, y + d * size) for x, y in reversed(up)]; s.fill(lidp, 1., 1); s.shade(lidp, .25, .6)
            s.clip = keep; d = lidk * (hu + hd) * .62 * size
            cut = [(x, max(y, min(y + d, ey + 1.8 * size))) for x, y in up]
            s.line(cut, .8, 1.6, 0., 2.3 if not self.fem else 2.7); s.line(dn, .9, .3, 0., .7 if not self.kid else .5)
            s.line(smooth([f(-5.6, -2.2), f(-1, -hu - 1.7 + lidk), f(4, -hu - .4 + lidk), f(7.6, -1.6)], True), .3, .3, 0., .95)
            if self.fem or self.kid:
                for a, b in ((6.6, -.2), (5.2, -1.9), (3.6, -3.1))[:3 if self.fem else 2]: x, y = f(a, b + lidk); s.line([(x, y), (x + q * 2.5, y - 2.1)], 1.1, .4)
            if self.old > .25 or lidk > .5: s.line(smooth([f(-5, 4.4), f(0, 6.2), f(5.2, 4.2)], True), .3, .3, 0., 1.)
            # brow: hairs on a dark ground
            b = L['brow'] * (.62 if self.fem else .55 if self.kid else 1.); by = -9.6 - max(0, -inner) * -.2; i = inner * 1.7 + (0 if inner >= 0 else -.2); rise = L['arch'] * 1.6 + (1.2 if self.fem else .4)
            br = [f(-7.4, by - i + b * 1.1), f(-7, by - i - b * 1.3), f(1.5, by - rise - b * 1.5), f(8.8, by + 1.6 + (-.9 if inner < 0 else .3)), f(1.5, by - rise + b * 1.1)]
            if L['tone'] in ('grey', 'white', 'fair'): p = smooth(br); s.fill(p, 1.); [s.line([(f(-7 + j * 1.5, by - i * (1 - j / 9) + b * .9 - rise * j / 9)), f(-5.4 + j * 1.6, by - i * (1 - j / 9) - b * 1.4 - rise * j / 9 + max(0, j - 5) * .5)], 1., .4) for j in range(10)]
            else: s.fill(smooth(br), 0.)
        if self.mood[1] < -.5: [s.line([(X(q * 1.9), ey - 11), (X(q * 2.5), ey - 6.4)], 1.1, .5) for q in (-1, 1)]

    def nose(self):
        s = self.sheet('nose'); L = self.L; X, ey = self.X, self.ey; y = self.ny + (L['nose'] - 1) * 7; w = 5.3 * L['nw'] * (.84 if self.fem else .8 if self.kid else 1.); h = L['hump']; d = 1 if self.t >= 0 else -1; k = .45 if self.kid else .8 if self.fem else 1.
        s.shade(smooth([(X(d * 2.4, 1), ey - 3), (X(d * (3.2 + h * 1.3), 1.1), (ey + y) / 2 - 2), (X(d * (w + .6), 1), y - 3), (X(d * (w + 2.2), .9), y + .8), (X(d * 6.6, .8), y - 6), (X(d * 5.6, .8), ey + 1)]), .62 * k, 1.8)
        s.shade(smooth([(X(-w), y + .8), (X(0, 1.2), y + 2.4), (X(w), y + .8), (X(w * .6), y + 3.8), (X(-w * .6), y + 3.8)]), .55 * k, 1.6)
        if not self.kid: s.line(smooth([(X(d * 2.2, 1), ey - 1), (X(d * (2.5 + h * 1.6), 1.2), (ey + y) / 2 - 2.6), (X(d * 2.6, 1.3), y - 5), (X(d * 3.9, 1.35), y - 1.4)], True), .3, .7, 0., .6 + h * .5)
        s.line(smooth([(X(-w * .9), y - 2.6), (X(-w * 1.12), y - .2), (X(-w * .8), y + 1.3), (X(-w * .42), y + .6)], True), .5, .8, 0., 1.1); s.line(smooth([(X(w * .9), y - 2.6), (X(w * 1.12), y - .2), (X(w * .8), y + 1.3), (X(w * .42), y + .6)], True), .5, .8, 0., 1.3)
        s.line(smooth([(X(-w * .42), y + .6), (X(-1.4, 1.2), y + 1.4), (X(0, 1.25), y + 2.2), (X(1.4, 1.2), y + 1.4), (X(w * .42), y + .6)], True), .6, .6, 0., 1.2)
        for q in (-1, 1): s.fill(oval(X(q * w * .54), y + .7, 1.35 * L['nw'], .8), 0.)
        s.line(smooth([(X(-2.2, 1.3), y - 3), (X(-1.8, 1.3), y - 4.2), (X(-.6, 1.3), y - 4.6)], True), .3, .3, 0., .5) if 0 else None

    def mouth(self):
        s = self.sheet('mouth'); L = self.L; X = self.X; my = self.my; c = self.mood[0]; w = 9.6 * L['mouth'] * (.74 if self.kid else .92 if self.fem else 1.) * (1.12 if c > .5 else 1); f = L['lips'] * (1.35 if self.fem else .8 if self.kid else .85); e = -2.4 * c if c > 0 else -2.0 * c
        mid = [(X(-w, .8), my + e), (X(-w * .45), my + .5 + max(0, c) * .9), (X(0, 1.1), my + 1. + max(0, c) * 1.2), (X(w * .45), my + .5 + max(0, c) * .9), (X(w, .8), my + e)]; M = smooth(mid, True)
        up = smooth([(X(-w * .92, .8), my + e), (X(-w * .3), my - 1.9 * f), (X(0, 1.1), my - 1.1 * f), (X(w * .3), my - 1.9 * f), (X(w * .92, .8), my + e)], True)
        a = up + M[::-1]; s.fill(a, .6 if self.kid else .34 if self.fem else .55, 1); lo = smooth([(X(-w * .7), my + 1.2 + e * .4), (X(-w * .3), my + 3.4 * f + max(0, c)), (X(0, 1.1), my + 3.9 * f + max(0, c)), (X(w * .3), my + 3.4 * f + max(0, c)), (X(w * .7), my + 1.2 + e * .4)], True)
        if c > .5 and L.get('teeth', 1):
            z = M + [(x, y) for x, y in smooth([(X(w * .8, .8), my + e + .8), (X(0, 1.1), my + 4.6), (X(-w * .8, .8), my + e + .8)], True)]; s.fill(z, 1.); s.line(z[len(M):], .6, .6, 0., 1.)
        s.shade(lo + M[::-1], .3 if self.fem else .16, .8); s.line(M, .9, .9, 0., 1.9); s.line(lo[3:-3], .3, .3, 0., .8)
        for q in (-1, 1): s.line(smooth([(X(q * w, .8), my + e - 1.), (X(q * (w + 1.1), .8), my + e + .2), (X(q * (w + .5), .8), my + e + 1.6)], True), .4, .3, 0., 1.)
        if c > .5 and not self.kid: [s.line(smooth([(X(q * (w + 3.4), .7), my - 6), (X(q * (w + 4.6), .7), my - 2), (X(q * (w + 3), .7), my + 2)], True), .3, .3, 0., 1.) for q in (-1, 1)]

    def beard(self):
        b = self.L['beard']; X, my, ny = self.X, self.my, self.ny
        if not b: return
        s = self.sheet('beard'); w = self.ew; e = -1.6 * max(0, self.mood[0]); r = self.rnd; ch = self.chin
        if b in ('stubble', 'shade'):
            q = smooth([(X(-w * .97, .1), 58), (X(-w * .5, .6), my - 6), (X(0), my - 5.4), (X(w * .5, .6), my - 6), (X(w * .93, .1), 58), (X(w * .84, .2), 74), (X(w * .4, .6), ch - 2), (X(0, .7), ch - .6), (X(-w * .4, .6), ch - 2), (X(-w * .86, .2), 74)]); s.clip = self.skin
            s.shade(q, .2 if b == 'shade' else .22, 2.4); hole = [p for p in smooth([(X(-10), my - 2.6), (X(10), my - 2.6), (X(9), my + 4), (X(-9), my + 4)])]; m = s.area(q) & ~s.area(hole)
            for _ in range(260 if b == 'stubble' else 90):
                x, y = r.uniform(18, 84), r.uniform(56, 92)
                s.line([(x, y), (x + r.uniform(-.3, .3), y + 1.2)], .75, .5, 0., inside=m)
            s.clip = None
        if b in ('full', 'long', 'short'):
            d = {'full': 4, 'long': 15, 'short': 0}[b]; k = {'full': 1.03, 'long': 1., 'short': 1.01}[b]
            q = smooth([(X(-w * k, 0), 52), (X(-w * k, 0), 66), (X(-w * .84, .2), 79 + d * .4), (X(-w * .42, .5), ch + 2 + d), (X(0, .6), ch + 3.6 + d * 1.2), (X(w * .42, .5), ch + 2 + d), (X(w * .84, .1), 79 + d * .4), (X(w * k, 0), 66), (X(w * k, 0), 52), (X(w * .84, .2), 62), (X(w * .55, .6), my - 5.4), (X(0), my - 4.6), (X(-w * .55, .6), my - 5.4), (X(-w * .84, .2), 62)])
            g = [[(X(-w * .95, .1), 54), (X(-w * .9, .2), 68), (X(-w * .7, .3), 80 + d * .3), (X(-w * .4, .5), ch + 1 + d)], [(X(-w * .5, .6), my - 4), (X(-w * .55, .5), my + 4), (X(-w * .4, .5), ch - 3 + d * .5), (X(-w * .16, .6), ch + 3 + d * 1.1)], [(X(-2), my + 5), (X(-2), my + 8), (X(-1, .7), ch + d * .5), (X(0, .6), ch + 3 + d * 1.2)],
                 [(X(w * .5, .6), my - 4), (X(w * .55, .5), my + 4), (X(w * .4, .5), ch - 3 + d * .5), (X(w * .16, .6), ch + 3 + d * 1.1)], [(X(w * .95, .1), 54), (X(w * .9, .2), 68), (X(w * .7, .3), 80 + d * .3), (X(w * .4, .5), ch + 1 + d)]]
            self.mass(s, q, g, 46 if b != 'short' else 34)
            hole = smooth([(X(-8.6), my - .6 + e), (X(0, 1.1), my - 2.2), (X(8.6), my - .6 + e), (X(5.4), my + 4.8), (X(0, 1.1), my + 6), (X(-5.4), my + 4.8)]); s.fill(hole, 1., 1); s.shade(hole, .2, 1)
            M = smooth([(X(-8), my + e), (X(0, 1.1), my + 1.2), (X(8), my + e)], True); s.line(M, .8, .8, 0., 1.9); s.line(smooth([(X(-4.4), my + 3.2), (X(0, 1.1), my + 4.4), (X(4.4), my + 3.2)], True), .4, .4, 0., .9)
        if b in ('goatee',): self.mass(s, smooth([(X(-6), my + 6.4), (X(0), my + 5), (X(6), my + 6.4), (X(5), ch + 2), (X(0, .8), ch + 7), (X(-5), ch + 2)]), [[(X(-5), my + 6), (X(-5), ch - 3), (X(-3), ch), (X(-1), ch + 6)], [(X(5), my + 6), (X(5), ch - 3), (X(3), ch), (X(1), ch + 6)]], 12)
        if b in ('full', 'long', 'moustache', 'goatee', 'brush'):
            z = 1.35 if b == 'moustache' else 1.; dn = 3.4 if b == 'moustache' else 1.4
            for q in (-1, 1): self.mass(s, smooth([(X(q * .2, 1.1), my - 6.2), (X(q * 5, 1), my - 6), (X(q * 11 * z, .8), my - 2 + e), (X(q * 13 * z, .7), my + dn + e), (X(q * 8, .9), my - .2 + e * .5), (X(q * .2, 1.1), my - 1.2)]), [[(X(q * .6, 1.1), my - 5.4), (X(q * 4), my - 5), (X(q * 9, .8), my - 2.4 + e), (X(q * 12 * z, .8), my + dn + e)], [(X(q * .6, 1.1), my - 2), (X(q * 4), my - 2), (X(q * 7.4, .9), my - .8 + e), (X(q * 12 * z, .8), my + dn + e)]], 9)

    def hair(self):
        h, hat = self.L['hair'], self.L['hat']; s = self.sheet('hair'); w = self.ew; c = 50
        if not h or h == 'bald' and not hat:
            if h == 'bald': s.shade(smooth(P(44, 14, 62, 15, 74, 26, 66, 24, 52, 18)), .25, 3) ; s.line(smooth(P(33, 22, 38, 18.4, 44, 17), True), .3, .3, 0., .8)
            return
        l, r_ = c - w, c + w; low = 27 if hat else 0
        G = lambda *q: [P(*z) for z in q]
        if hat: s.clip = np.zeros_like(s.a); s.clip[int((24 + self.oy) * self.scale * SS):] = True
        if h == 'fringe':      # an old man's: only the sides
            for q in (-1, 1): f = lambda *z: [(c + q * x, y) for x, y in P(*z)]; self.mass(s, smooth(f(w - 5, 31, w + 1.5, 27, w + 6.5, 37, w + 7, 49, w + 3, 58, w - 1, 57, w - .5, 44)), [f(w - 4, 31, w - 1, 40, w, 48, w, 57), f(w + 1, 28, w + 5, 36, w + 6, 48, w + 3, 57)], 13)
            s.line(smooth(P(33, 22, 38, 18.4, 44, 17), True), .3, .3, 0., .8)
        elif h in ('short', 'crop', 'side', 'messy', 'curly'):
            if h == 'crop': p = P(l - .5, 44, l - 1.5, 30, l + 8, 14, 50, 8.5, r_ - 8, 14, r_ + 1.5, 30, r_ + .5, 44, r_ - 3, 40, r_ - 5, 29, 66, 23.5, 50, 22, 34, 23.5, l + 5, 29, l + 3, 40); g = G((40, 10, 32, 15, 25, 24, l + 1, 42), (48, 9, 45, 13, 42, 18, 40, 23), (58, 9, 59, 13, 60, 18, 61, 24), (62, 10, 70, 15, 76, 24, r_ - 1, 42)); n = 46
            elif h == 'side': p = P(l - .5, 48, l - 3, 30, l + 5, 13, 42, 6, 62, 4.5, r_ - 3, 13, r_ + 3, 31, r_ + .5, 48, r_ - 3, 42, r_ - 5, 32, 68, 27, 54, 22, 40, 17.5, 34, 24, l + 5, 32, l + 3, 42); g = G((36, 15, 28, 20, 23, 30, l + 1, 46), (37, 13, 36, 14, 35, 16, 34, 21), (38, 10, 52, 9, 64, 17, 74, 29), (44, 6.5, 62, 6, 76, 15, r_, 32), (60, 5, 76, 12, r_ + 1, 28, r_ - .5, 46)); n = 44
            elif h == 'messy':
                p = P(l - 1, 50, l - 6, 36, l - 3, 22, l + 1, 25, 30, 7, 35, 11, 46, 0, 50, 6, 63, 0, 64, 6, 78, 9, 77, 15, r_ + 5, 25, r_ + 2, 30, r_ + 1, 50, r_ - 3, 42, r_ - 7, 32, 69, 36, 62, 25, 55, 34, 48, 24, 40, 35, 35, 26, l + 5, 38, l + 3, 44); g = G((46, 8, 32, 12, 23, 26, l - 1, 46), (47, 7, 42, 14, 38, 24, 38, 33), (50, 6, 53, 14, 55, 24, 55, 33), (54, 6, 64, 14, 68, 24, 69, 34), (58, 6, 74, 12, r_ + 1, 28, r_, 47)); n = 40
            elif h == 'curly': p = [(50 + math.cos(a) * (w + 4.5 + 1.6 * math.cos(a * 17)), 35 + math.sin(a) * (29 + 1.6 * math.cos(a * 17))) for a in np.linspace(3.0, 6.42, 90)] + P(r_ - 3, 42, r_ - 6, 32, 68, 27, 60, 29, 50, 24, 41, 28, 33, 26, l + 6, 33, l + 3, 42); g = G((30, 12, 24, 20, 22, 28, 20, 40), (70, 12, 76, 20, 78, 28, 80, 40)); n = 0
            else: p = P(l - .5, 49, l - 2.5, 30, l + 6, 13, 40, 6, 58, 5, r_ - 5, 13, r_ + 2.5, 30, r_ + .5, 49, r_ - 3, 42, r_ - 4, 32, 70, 26, 58, 27, 48, 21, 38, 26, l + 6, 32, l + 3, 42); g = G((40, 8, 28, 14, 23, 28, l + .5, 46), (44, 7, 36, 12, 32, 20, 30, 28), (50, 6, 50, 12, 47, 18, 42, 24), (56, 6, 62, 12, 66, 19, 66, 26), (60, 6, 74, 13, r_, 28, r_ - .5, 46)); n = 46
            shape = p if h == 'curly' else smooth(p); self.mass(s, shape, g, n)
            if h == 'curly':
                keep = s.clip; m = s.area(shape); s.clip = m; rr = random.Random(5); v = 0. if self.L['tone'] in ('fair', 'grey', 'white') else 1.
                for i in range(15):
                    for j in range(10): x, y, q, a = 13 + i * 5.3 + (j % 2) * 2.6 + rr.uniform(-.8, .8), 4 + j * 4.6 + rr.uniform(-.8, .8), rr.uniform(1.6, 2.4), rr.uniform(2.4, 4.2); s.line(oval(x, y, q, q, 10, a, a + 3.4), .3, .3, v, 1.1 if x < 58 else .7)
                s.clip = keep
        elif h in ('long', 'waves', 'bob', 'bun', 'tail', 'braid'):
            z = {'bob': 8, 'long': 4, 'waves': 6}.get(h, 1.)
            if h == 'bob': p = P(l - 4, 62, l - 6, 36, l + 3, 14, 38, 5, 62, 5, r_ - 3, 14, r_ + 6, 36, r_ + 4, 62, r_ - 2, 50, r_ - 3, 38, 68, 33.5, 50, 32, 32, 33.5, l + 3, 38, l + 2, 50); g = G((45, 7, 28, 14, 18, 34, l - 3, 60), (47, 7, 38, 14, 34, 24, 32, 33), (50, 7, 50, 14, 50, 24, 50, 32), (53, 7, 62, 14, 66, 24, 68, 33), (55, 7, 72, 14, 82, 34, r_ + 3, 60))
            else: p = P(l - z * .6, 58 if z > 1 else 47, l - 2 - z * .5, 34, l + 5, 15, 40, 6.5, 60, 6.5, r_ - 5, 15, r_ + 2 + z * .5, 34, r_ + z * .6, 58 if z > 1 else 47, r_ - 3, 45, r_ - 5, 35, 66, 25, 44, 16.5, 34, 25, l + 5, 35, l + 3, 45); g = G((43, 15, 32, 18, 24, 32, l, 50), (43, 12, 32, 12, 23, 24, l - 1, 42), (44, 8, 42, 9, 42, 12, 43, 15), (45, 9, 62, 9, 76, 20, r_ + 1, 40), (45, 15, 60, 18, 72, 28, r_, 50))
            self.mass(s, smooth(p), g, 44)
            if h == 'bun' and not hat: self.mass(s, oval(52, 3.6, 11, 8.4), G((43, 3, 48, -3, 56, -3, 61, 3), (44, 7, 50, 3, 55, 3, 60, 7), (46, 10, 50, 9, 54, 9, 58, 10)), 14)
            if h in ('tail', 'braid'):
                x0 = r_ + 3
                if h == 'tail': self.mass(s, smooth(P(x0 - 6, 28, x0 + 7, 26, x0 + 13, 44, x0 + 11, 66, x0 + 4, 80, x0 + 3, 62, x0, 44)), G((x0 - 3, 30, x0 + 3, 44, x0 + 5, 62, x0 + 5, 78), (x0 + 6, 28, x0 + 11, 44, x0 + 10, 62, x0 + 5, 78)), 16); s.fill(oval(x0 - .5, 31, 4, 4.6), 1.); s.line(oval(x0 - .5, 31, 4, 4.6), 1.3)
                else:
                    for k in range(6): x, y = x0 + 1.5 - k * .5, 50 + k * 8.4; self.mass(s, oval(x, y, 6.6 - k * .4, 5.4), G((x - 5, y - 3, x - 2, y, x, y + 2, x + 1, y + 5), (x + 5, y - 3, x + 3, y, x + 2, y + 2, x + 1, y + 5)), 7)
                    s.fill(P(x0 - 5, 98, x0 + 3, 98, x0 + 4, 101.5, x0 - 6, 101.5), 1.); s.line(P(x0 - 5, 98, x0 + 3, 98, x0 + 4, 101.5, x0 - 6, 101.5, x0 - 5, 98), 1.2)
        s.clip = None
        if not hat: s.shade(smooth([(l + 4, 30), (40, 24), (60, 25), (r_ - 4, 31), (r_ - 5, 38), (62, 31), (42, 30), (l + 6, 37)]), .30, 2) if h not in ('fringe',) else None

    def hat(self):
        k = self.L['hat']
        if not k: return
        s = self.sheet('hat'); w = self.ew; l, r_ = 50 - w, 50 + w; t = self.t * 3
        def band(y0, y1, v, pat=0): z = smooth(P(l - 3, y0 + 3, 34, y0 - .5, 50 + t, y0 - 1, 66, y0 - .5, r_ + 3, y0 + 3, r_ + 3.4, y1 + 3, 66, y1 - .5, 50 + t, y1 - 1, 34, y1 - .5, l - 3.4, y1 + 3)); m = s.fill(z, v, pat); s.line(z + z[:1], 1.4); return m
        s.shade(smooth(P(l + 1, 32, 50, 30, r_ - 1, 32, r_ - 2, 40, 50, 36, l + 2, 40)), .5, 2.2)
        if k == 'beanie':
            z = smooth(P(l - 3, 30, l - 2, 14, l + 10, 1, 50, -4, r_ - 10, 1, r_ + 2, 14, r_ + 3, 30, 50, 26)); m = s.fill(z, .55, 0); s.shade(P(58, -6, 100, -6, 100, 34, 66, 34), .6, 6, m)
            for i in range(-5, 6): s.line(smooth([(50 + i * 6.4, 27), (50 + i * 6, 12), (50 + i * 2.6, -2)], True), .9, .5, 0., inside=m)
            s.line(z + z[:1], 1.5); m = band(22, 33, .72); [s.line(P(50 + i * 4.4, 21.4 + abs(i) * .35, 50 + i * 4.5, 33 + abs(i) * .35), .9, .9, 0., inside=m) for i in range(-8, 9)]; s.shade(P(62, 18, 100, 18, 100, 40, 68, 40), .45, 4, m); s.line(z[:0] or P(l - 3, 30, l - 3, 31), 1.)
        elif k in ('cap', 'officer'):
            hi = -5 if k == 'officer' else 2; wd = 9 if k == 'officer' else 5
            z = smooth(P(l - 1, 28, l - wd, 13, l + 8, hi + 2, 50, hi, r_ - 8, hi + 2, r_ + wd, 13, r_ + 1, 28, 50, 24)); m = s.fill(z, .16 if k == 'officer' else .42, 0 if k == 'officer' else 2); s.shade(P(56, -8, 100, -8, 100, 34, 66, 34), .5, 6, m); s.line(z + z[:1], 1.5)
            s.line(smooth(P(l + 2, 12, 34, 5, 50, 4), True), .4, .3, 1., 1.4)
            band(20, 27, .0 if k == 'officer' else .3); s.line(smooth(P(l, 25, 50 + t, 21.5, r_, 25), True), 1., 1., 1.)
            v = smooth(P(l + 2, 29, 34, 26, 50 + t, 25.4, 66, 26, r_ - 2, 29, r_ - 1 + t * .6, 34, 66 + t, 38.5, 50 + t, 40, 34 + t, 38.5, l + 1 + t * .6, 34)); s.fill(v, 0.); s.line(smooth(P(l + 7, 33, 40 + t, 36.6, 56 + t, 37), True), .4, .3, 1., 1.5); s.line(v + v[:1], 1.3)
            if k == 'officer': x = 50 + t; s.fill(P(x - 4, 14, x, 9.5, x + 4, 14, x + 3, 20, x, 22.4, x - 3, 20), 1.); s.line(P(x - 4, 14, x, 9.5, x + 4, 14, x + 3, 20, x, 22.4, x - 3, 20, x - 4, 14), 1.); s.line(P(x, 12.6, x, 19.4), 1.2); s.line(P(x - 2, 15.6, x + 2, 15.6), 1.2)
        elif k == 'helmet':
            z = smooth(P(l - 6, 33, l - 5, 14, l + 8, -1, 50, -6, r_ - 8, -1, r_ + 5, 14, r_ + 6, 33, r_ - 2, 29, 50, 25, l + 2, 29)); m = s.fill(z, .30, 0); s.shade(P(54, -8, 104, -8, 104, 38, 66, 38), .65, 7, m); s.line(z + z[:1], 1.7)
            s.line(smooth(P(l + 1, 16, l + 12, 4, 44, 0), True), .4, .4, 1., 2.4); s.line(smooth(P(l - 5, 28, l + 4, 24.6, 50, 20.6, r_ - 4, 24.6, r_ + 5, 28), True), 1., 1., 0.)
            for q in (-1, 1): s.line(smooth([(50 + q * (w + 1.5), 33), (50 + q * (w + .5), 60), (50 + q * (w * .62) + t, self.chin - 1), (50 + t * 1.2, self.chin + 2.4)], True), 2.2, 2.2, 0.)
        elif k == 'ushanka':
            z = smooth(P(l, 26, l - 1, 8, l + 10, -3, 50, -6, r_ - 10, -3, r_ + 1, 8, r_, 26)); m = s.fill(z, .42, 2); s.shade(P(56, -8, 100, -8, 100, 30, 66, 30), .5, 6, m); s.line(z + z[:1], 1.4); r = self.rnd
            def fur(z, n):
                q = [];
                for (x0, y0), (x1, y1) in zip(z, z[1:] + z[:1]): q += [(x0, y0), ((x0 + x1) / 2 + r.uniform(-1.2, 1.2), (y0 + y1) / 2 + r.uniform(-1.2, 1.2))]
                m = s.fill(q, .82, 0); s.shade(P(62, -4, 110, -4, 110, 80, 70, 80), .42, 5, m); s.line(q + q[:1], 1.2)
                xs, ys = [p[0] for p in q], [p[1] for p in q]
                for _ in range(n): x, y = r.uniform(min(xs), max(xs)), r.uniform(min(ys), max(ys)); s.line([(x, y), (x + r.uniform(-1.6, 1.6), y + r.uniform(1.8, 3.4))], .9, .4, 0., inside=m)
            for q in (-1, 1): fur(smooth([(50 + q * (w - 1), 24), (50 + q * (w + 8), 26), (50 + q * (w + 9), 48), (50 + q * (w + 5), 65), (50 + q * (w - .5), 60), (50 + q * (w + .5), 42)]), 46)
            fur(smooth(P(l - 3, 28, l + 2, 11, 50 + t, 7, r_ - 2, 11, r_ + 3, 28, 50 + t, 28.5)), 90)
        elif k in ('shawl', 'hoodup'):
            v = {'shawl': .2, 'hoodup': self.L['cloth']}[k]; out = P(50, -3, 24, 3, 10, 24, 8, 52, 13, 80, 22, 98, 38, 104) if k == 'shawl' else P(50, -7, 22, 0, 7, 24, 6, 54, 10, 82, 20, 100, 36, 106)
            inn = [(50 + (x - 50) * (.97 if k == 'shawl' else 1.02) + t * .4, y) for x, y in (P(50, 21, 32, 24, 23, 38, 21, 54, 25, 72, 36, 86, 50, 92) if k == 'shawl' else P(50, 17, 30, 21, 20, 38, 19, 56, 23, 74, 34, 87, 50, 94))]
            sym = lambda q: q + [(100 - x, y) for x, y in q[-1:0:-1]]; O, I = smooth(sym(out)), smooth(sym(inn)); keep = s.area(I); s.clip = ~keep; m = s.fill(O, v, 2 if v > .1 else 0); s.shade(P(60, -8, 104, -8, 104, 110, 60, 110), .55, 8, m); s.line(O + O[:1], 1.5, 1.5, 0.)
            lt = 1. if v < .4 else 0.
            for q in (-1, 1):
                for d in (4, 9): s.line(smooth([(50 + q * 14, 5 + d), (50 + q * (33 - d * .1), 26), (50 + q * (37 - d * .3), 56), (50 + q * (31 - d * .3), 84)], True), .4, .3, lt, 1.3)
            if k == 'shawl': [s.fill(oval(50 + math.cos(a) * 36, 44 + math.sin(a) * 42, 1.7), 1.) for a in np.linspace(2.6, 6.8, 15)]
            s.clip = None; s.line(I + I[:1], 1.6)
            if k == 'shawl':
                s.fill(smooth(P(43, 91, 50, 88, 57, 91, 57, 97, 50, 100, 43, 97)), v, 2); s.line(oval(50, 94, 7, 5.6), 1.4)
                for q in (-1, 1): z = smooth([(50 + q * 3, 96), (50 + q * 17, 104), (50 + q * 13, 116), (50 + q * 5, 108)]); s.fill(z, v, 2); s.line(z + z[:1], 1.4); s.line([(50 + q * 5, 99), (50 + q * 11, 108)], .6, .4, 1.)
            else: s.shade(smooth(P(20, 34, 32, 20, 50, 16, 68, 20, 80, 34, 70, 34, 50, 28, 30, 34)), .8, 3, keep); s.shade(P(66, 20, 84, 30, 84, 80, 70, 84, 74, 50), .55, 4, keep)
        elif k == 'band':       # a headscarf of a nurse
            z = smooth(P(l - 2, 33, l, 12, 34, 1, 50, -1, 66, 1, r_, 12, r_ + 2, 33, 66, 23, 50, 21, 34, 23)); m = s.fill(z, 1.); s.shade(P(60, -4, 100, -4, 100, 36, 70, 36), .45, 6, m); s.line(z + z[:1], 1.4); s.line(smooth(P(l + 2, 28, 34, 18, 50, 16.6, 66, 18, r_ - 2, 28), True), .9); s.fill(P(48.4 + t, 5, 51.6 + t, 5, 51.6 + t, 14, 48.4 + t, 14), 0.); s.fill(P(45.4 + t, 8, 54.6 + t, 8, 54.6 + t, 11, 45.4 + t, 11), 0.)

    def things(self):
        g, X, ey = self.L['glasses'], self.X, self.ey; gear = self.L['gear']
        if not g and not gear: return
        s = self.sheet('things')
        if g:
            r = 8.7; k = {'round': (r, r - .4), 'square': (9.4, 6.6), 'half': (8.4, 5)}[g]; dy = 3.6 if g == 'half' else .4
            for q in (-1, 1):
                x = X(q * self.L['gap'], 1.); rx = k[0] * (1 - .10 * self.t * q); z = oval(x, ey + dy, rx, k[1]) if g != 'square' else smooth([(x - rx, ey - k[1]), (x + rx, ey - k[1]), (x + rx * .92, ey + k[1]), (x - rx * .92, ey + k[1])], k=3)
                if g != 'half': s.line(z + z[:1], 1.7)
                else: s.line(z[:15] + [z[0]], 1.5)
                s.line([(x - rx * .55, ey + dy + k[1] * .55), (x - rx * .1, ey + dy - k[1] * .1)], .4, .4, 1., 1.) if 0 else None
                s.line([(x + q * rx, ey - 1 + dy * .4), (50 + q * (self.ew - .5), ey - 3.4)], 1.5, 1.2)
            a, b = X(-self.L['gap'], 1.) + k[0], X(self.L['gap'], 1.) - k[0]; s.line(smooth([(a - .6, ey - .8 + dy * .5), ((a + b) / 2, ey - 2.8 + dy * .5), (b + .6, ey - .8 + dy * .5)], True), 1.5)
        if gear == 'lamp':      # on the forehead
            t = self.t * 5; s.line(smooth(P(50 - self.ew - 1, 24, 50 + t, 17.5, 50 + self.ew + 1, 24), True), 3.4, 3.4, 0.); s.fill(oval(50 + t, 17, 7.4, 6.8), 0.); s.fill(oval(50 + t, 17, 5.4, 5.), 1.); s.line(oval(50 + t, 17, 2.4), 1.)
        if gear == 'goggles':
            s.line(smooth(P(50 - self.ew - 2, 24, 50, 19, 50 + self.ew + 2, 24), True), 4.6, 4.6, 0.)
            for q in (-1, 1): x = 50 + q * 10.4 + self.t * 4; s.fill(oval(x, 18.6, 9, 7.4), 0.); m = s.fill(oval(x, 18.6, 6.8, 5.3), 1.); s.shade([(x, 12), (x + 9, 12), (x + 9, 26), (x - 2, 26)], .7, 3, m); s.line([(x - 3.6, 20), (x - .6, 15.6)], 1., .8) if 0 else None
        if gear == 'neckmask':  # a gas mask hanging on the chest
            z = smooth(P(36, 99, 50, 95, 64, 99, 66, 112, 58, 122, 42, 122, 34, 112)); s.fill(z, .12); s.line(z + z[:1], 1.2, 1.2, 1.); s.line(z + z[:1], .8)
            for q in (-1, 1): s.fill(oval(50 + q * 7.4, 104, 4.8, 4.4), 1.); s.line(oval(50 + q * 7.4, 104, 4.8, 4.4), 1.4); s.line([(50 + q * 13, 100), (50 + q * 21, 88)], 2.4, 2.)
        if gear in ('gasmask', 'respirator'): self.gasmask(s, gear)

    def gasmask(self, s, k):
        X, ey, ny, w = self.X, self.ey, self.ny, self.ew
        if k == 'gasmask':
            z = smooth([(50 - w - 1, 40), (50 - w * .8, 22), (50, 17), (50 + w * .8, 22), (50 + w + 1, 40), (50 + w * .97, 62), (X(w * .62, .5), 80), (X(0), 90), (X(-w * .62, .5), 80), (50 - w * .97, 62)]); m = s.fill(z, .42, 0); s.shade(P(60, 14, 100, 14, 100, 94, 54, 94), .7, 8, m); s.shade(P(18, 60, 50, 74, 50, 96, 18, 96), .5, 6, m); s.line(z + z[:1], 1.6)
            s.line(smooth([(50 - w * .7, 28), (36, 23), (48, 21)], True), .4, .3, 1., 2.); s.line(smooth([(50 - w * .82, 60), (50 - w * .62, 72), (X(-10), 82)], True), .4, .3, 1., 1.6)
            for q in (-1, 1):
                x = X(q * 13.4, .9); s.fill(oval(x, ey - .5, 11, 10.4), 0.); s.line(oval(x, ey - .5, 10.4, 9.8), 1.1, 1.1, 1.); m = s.fill(oval(x, ey - .5, 8, 7.6), .82, 0); s.shade([(x - 9, ey - 10), (x + 9, ey - 10), (x + 9, ey - 3), (x - 9, ey + 1)], .8, 3, m); s.line([(x - 4.4, ey + 2.2), (x + 1.6, ey - 4.6)], 1.6, 1.2, 1.)
        else:
            z = smooth([(X(-15, .7), ny - 1), (X(-6), ny - 7), (X(0, 1.2), ny - 9), (X(6), ny - 7), (X(15, .7), ny - 1), (X(17, .5), my_ := self.my + 5), (X(8), self.chin + 2), (X(-8), self.chin + 2), (X(-17, .5), my_)]); m = s.fill(z, .16, 0); s.line(z + z[:1], 1.5)
            for q in (-1, 1): s.line([(X(q * 15, .7), ny + 3), (50 + q * (w + 1), ey + 5)], 2.4, 2.4); s.line([(X(q * 15, .7), self.my + 4), (50 + q * (w - 1), self.my - 4)], 2.2, 2.2)
            s.line(smooth([(X(-10), ny - 1), (X(-4), ny - 5.4), (X(1), ny - 6)], True), .4, .3, 1., 1.5)
        x, y = X(1, 1.6), self.my + 2; s.fill(oval(x, y, 12.4, 11.6), 0.); s.line(oval(x, y, 11.4, 10.6), 1.1, 1.1, 1.); m = s.fill(oval(x, y, 9, 8.4), .5, 0); s.shade([(x, y - 10), (x + 12, y - 10), (x + 12, y + 12), (x - 6, y + 12)], .5, 3, m)
        for i in range(-3, 4): s.line([(x + i * 2.4, y - 8), (x + i * 2.4, y + 8)], 1., 1., 0., inside=m)

    def draw(self):
        L = self.L; self.back_hair(); self.neck(); self.skull()
        if L['gear'] != 'gasmask': self.eyes(); self.nose()
        if L['gear'] not in ('gasmask', 'respirator'): self.mouth(); self.beard()
        self.hair(); self.hat(); self.things(); return self
    def layers_ink(self):  # name -> (ink, mask): the parts are printed one over another, so any set of them can be put together on the reader
        T = weave(self.w, self.h, (50 + self.ox) * self.scale, 0); return [(n, *ink(s.done(), T, 2 if n == 'body' else 1)) for n, s in self.layers]
    def ink(self, ground=None):
        out = np.zeros((self.h, self.w), bool) if ground is None else ground.copy()
        for _, i, m in self.layers_ink(): out = np.where(m, i, out)
        return out
    def light(self):
        """The same as grey and a mask, for small heads and for the comics."""
        g = np.ones((self.h, self.w), 'float32'); a = np.zeros((self.h, self.w), bool)
        for _, s in self.layers: l, m, sh, _ = s.done(); g = np.where(m, l * (1 - sh), g * (1 - sh)); a |= m
        return g, a


CAST = {
    'gleb': dict(hold='book', legs=.3, age=72, face='long', hair='fringe', tone='white', beard='full', glasses='round', coat='sweater', cloth=.62, scarf=.3, nose=1.15, hump=.6, eyes=.95, mood='calm', brow=1.3),
    'tasya': dict(legs=.5, sex='f', age=10, hair='braid', tone='brown', coat='dress', cloth=.6, scarf=.88, marks=('freckles',), eyes=1.05, turn=.3, mood='glad', teeth=0, lid=.12),
    'mark': dict(hold='tool', age=34, face='square', hair='short', hat='beanie', tone='dark', beard='stubble', coat='worker', cloth=.28, marks=('soot',), nose=1.05, nw=1.15, brow=1.3, gear=None, turn=-.35),
    'rita': dict(hold='arms', legs=.5, sex='f', age=29, face='heart', hair='bun', tone='dark', coat='coat', cloth=1., eyes=1.05, lid=.28, turn=.4, arch=.3),
    'sych': dict(hold='gun', legs=.18, age=46, face='heavy', hair='crop', hat='helmet', tone='dark', beard='moustache', coat='uniform', cloth=.24, marks=('cut',), nose=1.1, nw=1.2, hump=.5, lid=.5, brow=1.4, mood='grim', turn=-.3),
    'anna': dict(hold='lamp', legs=.2, sex='f', age=38, face='oval', hair='bob', tone='fair', coat='jacket', cloth=.34, gear='lamp', lid=.4, turn=-.4, scarf=None, nose=1.04),
    'lev': dict(fat=1.22, legs=.3, age=41, face='round', w=1.05, hair='curly', tone='dark', beard='moustache', coat='apron', cloth=.7, mood='glad', nose=.95, nw=1.3, turn=.3, teeth=0),
    'zhuk': dict(hold='pockets', legs=.25, age=17, face='heart', hair='messy', tone='brown', coat='hood', cloth=.4, gear='goggles', eyes=1.1, nose=.95, marks=('tape',), lid=.3, mood='glad', teeth=0, turn=.45, brow=.9),
    'foma': dict(hold='arms', fat=1.2, legs=.25, age=55, face='round', w=1.06, hair='short', hat='ushanka', tone='grey', beard='full', coat='jacket', cloth=.5, mood='glad', teeth=0, nose=1.05, nw=1.35, lid=.45, turn=-.3),
    'kornev': dict(hold=None, legs=.18, age=58, face='long', hair='crop', hat='officer', tone='grey', coat='uniform', cloth=.2, brow=1.2, nose=1.15, hump=1., lid=.48, mood='grim', marks=(), turn=.35),
    'ilina': dict(hold='pockets', legs=.5, sex='f', age=63, face='oval', hair='bun', tone='grey', coat='coat', cloth=1., glasses='half', lid=.42, turn=-.3, nose=1.05, lips=.7),
    'matvey': dict(hold='stick', legs=.3, age=69, face='square', hair='short', hat='cap', tone='white', beard='long', coat='jacket', cloth=.45, brow=1.6, nose=1.15, nw=1.25, lid=.5, turn=.35),
    'vera': dict(hold='book', skirt=True, legs=.3, sex='f', age=67, face='round', hair='long', hat='shawl', tone='white', coat='sweater', cloth=.5, mood='glad', teeth=0, lips=.7, lid=.4, turn=.2, nose=1.05),
    'shram': dict(hold='pistol', legs=.12, age=43, face='square', hair='crop', tone='black', beard='shade', coat='leather', cloth=.08, marks=('scar',), mood='grim', brow=1.3, nose=1.1, hump=.9, lid=.5, turn=-.4, scarf=None),
    'raider': dict(hold='pistol', legs=.2, age=33, face='long', hair='crop', hat='hoodup', tone='dark', coat='hood', cloth=.26, gear='respirator', mood='grim', brow=1.2, turn=.4, lid=.5),
    'guard': dict(hold='gun', legs=.16, age=35, face='oval', hair='crop', hat='helmet', coat='uniform', cloth=.2, gear='gasmask', turn=.2),
    'folk': dict(legs=.25, hold='pockets', age=39, face='oval', hair='messy', tone='brown', coat='sweater', cloth=.45, beard='shade', turn=.4, lid=.45, scarf=.7), 'folk2': dict(skirt=True, legs=.3, hold='arms', sex='f', age=47, face='round', hair='waves', tone='brown', coat='jacket', cloth=.55, scarf=.25, turn=-.35, lid=.45),
    'hero': dict(legs=.22, age=32, face='oval', hair='side', tone='dark', beard='stubble', coat='jacket', cloth=.3, gear='neckmask', scarf=None, turn=.4, nose=1.05, brow=1.15)}


# ------------------------------------------------------------------------------------------------------- the whole person
def figure(**look):
    """Light and a mask, 560 x 560; the soles stand at 535. The head is the same face, only smaller."""
    o = {**LOOK, **look}; kid, fem = o['age'] < 14, o['sex'] == 'f'; young = o['age'] < 19; f = o['fat'] * (.80 if fem else .72 if kid else .86 if young else 1.); T = o['tall'] * (.72 if kid else .92 if young else .95 if fem else 1.); v, lg = o['cloth'], o['legs']; k = o['coat']; old = o['age'] > 62
    Y = lambda y: 535 - (535 - y) * T; bx = 280; s = Sheet(560, 560, 1.); line = 2.6; X = lambda x: bx + x * f
    pt = lambda *q: [(X(x), Y(y)) for x, y in P(*q)]
    def solid(p, tone, r=14, dark=.75, pat=0, out=line): m = s.fill(p, tone, pat); s.round(m, r, dark); s.line(p + p[:1], out, out, 0.); return m
    def tube(p, w0, w1, tone, r=9, dark=.75, mid=None):
        q = smooth(p, True, 6); s.line(q, w0 + line * 1.6, w1 + line * 1.6, 0., None if mid is None else mid + line * 1.6); m = s.line(q, w0, w1, tone, mid); s.pat[m] = 0; s.round(m, r, dark); return m
    def hand(x, y, r=8.5): z = oval(x, y, r * (.8 if fem or kid else 1), r * 1.12 * (.8 if fem or kid else 1), 14); solid(z, .95, 4, .5, out=2.2)
    fold = lambda *q, w=2.2, tone=0.: s.line(smooth(pt(*q), True), .6, .5, tone, w)
    skirt = o['skirt'] or k == 'dress' or k == 'coat'; hem = 392 if k == 'coat' else 398 if skirt else 318; dark = 0. if v > .25 else .75
    # legs: the weight is on one of them
    tube(pt(26, 300, 32, 400, 36, 508), 41 * f, 27 * f, lg, 9, .7, 35 * f); tube(pt(-27, 300, -36, 402, -45, 506), 41 * f, 27 * f, lg, 9, .7, 35 * f)
    for x, q in ((36, 1), (-46, -1)):
        solid(smooth([(X(x - 15), Y(494)), (X(x + 14), Y(494)), (X(x + 15 + (8 if q > 0 else 0)), Y(524)), (X(x + 12 + (10 if q > 0 else 0)), Y(535)), (X(x - 14 - (10 if q < 0 else 0)), Y(535)), (X(x - 16 - (8 if q < 0 else 0)), Y(524))]), .16, 6, .6)
        if not fem: s.line(pt(x - 11, 503, x + 10, 503), 1.6, 1.6, .7)
    for q in (30, -36): s.line(smooth(pt(q - 10, 404, q, 410, q + 9, 405), True), .6, .6, 0. if lg > .3 else .6, 1.8)
    arms = {None: ((-86, 214, -84, 300), (84, 214, 86, 300)), 'arms': None, 'pockets': ((-92, 222, -52, 290), (92, 222, 52, 290)), 'book': ((-88, 224, -26, 236), (88, 224, 26, 236)), 'gun': ((-86, 226, -34, 226), (88, 224, 46, 272)), 'aim': ((-78, 208, -22, 186), (84, 214, 22, 176)),
            'pistol': ((-88, 216, -80, 296), (90, 200, 42, 172)), 'lamp': ((-88, 214, -84, 300), (92, 212, 100, 262)), 'stick': ((-88, 214, -84, 300), (94, 214, 92, 268)), 'hip': ((-88, 214, -84, 300), (112, 214, 62, 268)), 'tool': ((-88, 214, -84, 300), (92, 218, 96, 286))}
    hold = o['hold']; aw = 33 * f if not kid else 26 * f; A = arms[hold]; back = [] if A is None else A
    def arm(i, up=0):
        (ex, ey, hx, hy) = A[i]; q = -1 if i == 0 else 1; tube(pt(q * 58, 140, ex, ey, hx, hy - 3), aw * 1.12, aw * .74, v, 9, .75, aw); s.line(smooth(pt(ex * .93, ey - 8, ex, ey + 2, ex * .96, ey + 10), True), .6, .6, dark, 1.8); return X(hx), Y(hy)
    front = hold in ('book', 'gun', 'aim', 'pistol', 'pockets', 'hip')
    if A and not front:
        for i in (0, 1): hx, hy = arm(i); hand(hx, hy + 8)
    if A and hold in ('pistol',): hx, hy = arm(0); hand(hx, hy + 8)
    if A and hold == 'hip': hx, hy = arm(0); hand(hx, hy + 8)
    # the body
    w = {'coat': 1.02, 'hood': 1.05, 'leather': 1.02}.get(k, 1.); flare = 1.30 if skirt else 1.; sl = 0 if not old else 5
    out = smooth(pt(-20, 112, -50, 121 + sl, -68 * w, 138 + sl, -62 * w, 200, -55 * w, 252, -58 * w * (1.06 if skirt else 1), 300, -60 * w * flare, hem - 4, 0, hem + 4, 60 * w * flare, hem - 4, 58 * w * (1.06 if skirt else 1), 300, 55 * w, 252, 62 * w, 200, 68 * w, 138 + sl, 50, 121 + sl, 20, 112, 0, 118)); m = solid(out, v, 24, .8); keep = s.clip; s.clip = m
    s.shade(pt(10, 330, 90, 120, 120, 420, 20, 420), .22, 24)
    if k == 'apron': z = pt(-36, 168, 36, 168, 46, 372, -46, 372); s.clip = keep; solid(z, .97, 16, .45); s.line(pt(-34, 170, -24, 118), 5, 4); s.line(pt(34, 170, 24, 118), 5, 4); z = pt(-22, 262, 22, 262, 20, 300, -20, 300); s.line(z + z[:1], 1.8)
    else:
        if k != 'sweater' and k != 'dress': s.line(pt(2, 128, 3, 200, 2, hem), 2.4, 2.4, dark)
        if k in ('jacket', 'worker', 'uniform', 'leather', 'coat'):
            for y in (172, 208, 246, 284): s.fill(oval(X(9), Y(y), 2.8), dark if v > .25 else .9)
            for q in (-1, 1): z = pt(q * 20, 262, q * 46, 258, q * 47, 270, q * 20, 274); s.fill(z, max(0, v - .12)); s.line(z + z[:1], 1.8, 1.8, dark)
        if k == 'uniform':
            s.fill(pt(-70, 244, 70, 244, 70, 258, -70, 258), .08); z = pt(-9, 242, 10, 242, 10, 260, -9, 260); s.fill(z, .95); s.line(z + z[:1], 2)
            for q in (-1, 1): z = pt(q * 16, 160, q * 44, 158, q * 44, 188, q * 16, 190); s.fill(z, v + .10); s.line(z + z[:1], 1.8, 1.8, dark)
        if k == 'worker': [s.line(pt(q * 34, 118, q * 30, 180, q * 34, hem), 7, 7, .05) for q in (-1, 1)]; z = pt(-32, 190, 32, 190, 34, hem, -34, hem); s.fill(z, max(.06, v - .14)); s.line(z + z[:1], 2)
        if k == 'sweater': [s.line(pt(-70, y, 70, y), 1.6, 1.6, dark) for y in (hem - 14, hem - 8)]; [s.line(smooth(pt(-60, y, -30, y + 7, 0, y + 9, 30, y + 7, 60, y), True), 1.8, 1.8, dark) for y in (160, 170)]
        if k == 'dress': s.line(smooth(pt(-60, 246, 0, 252, 60, 246), True), 3, 3, 0.); [s.line(smooth(pt(x * .5, 254, x * .8, 320, x * 1.3, hem), True), 1.2, 1.4, dark, 2.) for x in (-40, -14, 14, 40)]
        if k == 'hood': z = smooth(pt(-30, 262, 30, 262, 40, 300, -40, 300)); s.line(z + z[:1], 2., 2., dark)
        fold(-52, 236, -34, 250, -18, 252, tone=dark); fold(52, 222, 38, 240, 24, 246, tone=dark); fold(-40, 150, -34, 176, -36, 196, tone=dark, w=1.8)
        if skirt and k != 'dress': fold(-34, 320, -40, 360, -44, 390, tone=dark); fold(36, 316, 40, 356, 46, 388, tone=dark)
    s.clip = keep; s.line(out + out[:1], line, line, 0.)
    # the collar and the scarf
    c = o['scarf']
    if k in ('jacket', 'worker', 'uniform', 'leather', 'coat') and c is None:
        s.fill(pt(-12, 108, 12, 108, 2, 150), .9); s.shade(pt(-14, 106, 14, 106, 4, 130), .6, 5)
        for q in (-1, 1): z = pt(q * 13, 106, q * 34, 122, q * 24, 146, q * 2, 156, q * 10, 124); solid(z, min(1, v + .16), 6, .4, out=2.2)
    if k == 'hood' and o['hat'] != 'hoodup': solid(smooth(pt(-40, 112, -20, 104, 20, 104, 40, 112, 26, 138, 0, 146, -26, 138)), min(1, v + .14), 8, .6)
    if k == 'sweater': solid(smooth(pt(-17, 104, 17, 104, 20, 120, 0, 127, -20, 120)), min(1, v + .1), 5, .4)
    if c is not None: solid(pt(8, 118, 24, 116, 27, 184, 10, 188), c, 6, .4); solid(smooth(pt(-27, 106, 0, 112, 27, 106, 31, 122, 0, 137, -31, 122)), c, 7, .5)
    # the head
    hs = 1.06 * T * (1.32 if kid else 1.1 if young else 1.) * (1.0 if not fem else 1.02); size = int(150 * hs) // 2 * 2; face = {**look, 'turn': o['turn'] * .8}
    F = Face((size, size), hs, 14, 14, **face); F.back_hair(); F.neck(); F.layers = [q for q in F.layers if q[0] != 'body']; F.skull()
    if o['gear'] != 'gasmask': F.eyes(); F.nose()
    if o['gear'] not in ('gasmask', 'respirator'): F.mouth(); F.beard()
    F.hair(); F.hat(); F.things(); hl, ha = F.light()
    neck = pt(-12, 92, 12, 92, 15, 116, -15, 116); s.fill(neck, .85); s.shade(neck, .6, 4)
    g, a, sh, _ = s.done(); L = np.where(a, g * (1 - sh), 1.); x0 = int(bx - (50 + 14) * hs); y0 = int(Y(108) - (F.chin + 14) * hs); a = a.copy()
    if back_front := (hold in ('book', 'gun', 'aim', 'pistol', 'arms', 'pockets', 'hip')): pass
    yy, xx = slice(max(0, y0), y0 + size), slice(x0, x0 + size); cut = max(0, -y0); hl, ha = hl[cut:], ha[cut:]; L[yy, xx] = np.where(ha, hl, L[yy, xx]); a[yy, xx] |= ha
    # what the hands do in front of the body
    if back_front:
        s = Sheet(560, 560, 1.)
        if hold == 'arms': tube(pt(62, 142, 88, 214, 20, 228, -38, 216), aw * 1.1, aw * .72, v); tube(pt(-62, 142, -88, 216, -24, 238, 40, 212), aw * 1.1, aw * .72, v); hand(X(44), Y(209)); hand(X(-46), Y(222), 7.5)
        elif hold == 'pockets':
            for i in (0, 1): arm(i)
        elif hold == 'hip': hx, hy = arm(1); hand(hx, hy)
        elif hold == 'book':
            for i in (0, 1): arm(i)
            for q in (-1, 1): z = pt(0, 206, q * 40, 196, q * 42, 244, 0, 256); solid(z, 1., 8, .3); [s.line(pt(q * 7, 215 + j * 7, q * 35, 208 + j * 7), 1.4, 1.4, .35) for j in range(5)]
            hand(X(-33), Y(246)); hand(X(33), Y(246))
        elif hold == 'gun':
            s.line(pt(66, 316, 40, 278), 20, 15, 0.); s.line(pt(64, 312, 42, 280), 14, 10, .55); s.line(pt(44, 284, -14, 206), 13, 11, 0.); s.line(pt(40, 278, -14, 206), 8, 7, .4); s.line(pt(-10, 212, -66, 136), 9, 7, 0.); s.line(pt(-10, 212, -65, 137), 4.5, 3.5, .8)
            for i in (0, 1): hx, hy = arm(i); hand(hx, hy)
        elif hold == 'aim':
            for i in (0, 1): arm(i)
            solid(oval(X(0), Y(170), 11), .3, 5, .6); s.fill(oval(X(0), Y(170), 6), 0.); hand(X(-20), Y(184)); hand(X(22), Y(178))
        elif hold == 'pistol': hx, hy = arm(1); z = pt(22, 150, 42, 150, 42, 176, 22, 176); solid(z, .35, 4, .5); s.fill(oval(X(32), Y(158), 4.6), 0.); s.line(oval(X(32), Y(158), 5.4), 1.4, 1.4, .9); hand(X(36), Y(180), 11)
        g, m, sh, _ = s.done(); L = np.where(m, g * (1 - sh), L); a |= m
    s = Sheet(560, 560, 1.)
    if hold == 'lamp': x, y = X(100), Y(272); s.line(oval(x, y + 6, 10, 12), 2.6); solid(oval(x, y + 42, 17, 20), 1., 9, .25); [solid([(x - 15, y + q), (x + 15, y + q), (x + 18, y + q + 9), (x - 18, y + q + 9)], .1, 4, .3) for q in (18, 60)]; s.line([(x, y + 32), (x, y + 50)], 3, 5, .0) if 0 else None; hand(x, y - 2)
    if hold == 'stick': s.line(pt(92, 264, 100, 400, 104, 533), 11, 9, 0.); s.line(pt(92, 264, 100, 400, 104, 531), 6, 5, .7); hand(X(92), Y(272), 10)
    if hold == 'tool': x, y = X(98), Y(300); s.line([(x, y - 12), (x + 6, y + 66)], 12, 11, 0.); s.line([(x, y - 12), (x + 6, y + 66)], 7, 6, .8); z = [(x - 8, y + 62), (x + 18, y + 58), (x + 22, y + 82), (x + 12, y + 74), (x + 4, y + 75), (x - 5, y + 86)]; solid(z, .8, 4, .4); hand(x, y)
    g, m, sh, _ = s.done(); L = np.where(m, g * (1 - sh), L); a |= m
    return L.astype('float32'), a


def anybody(seed, **fixed):
    """A stranger: the same number always gives the same person."""
    r = random.Random(seed); c = r.choice; sex = fixed.get('sex') or c('mf'); age = fixed.get('age') or c([9, 12, 17, 22, 27, 31, 36, 42, 48, 55, 63, 71]); f = sex == 'f'
    tone = c(['grey', 'white', 'grey']) if age > 60 else c(['grey', 'dark', 'brown']) if age > 48 else c(['dark', 'brown', 'fair', 'black', 'dark'])
    if age < 14: o = dict(hair=c(['braid', 'tail', 'bob']) if f else c(['messy', 'short', 'side']), coat=c(['sweater', 'hood']), beard=None, hat=c([None, None, 'beanie']))
    elif f: o = dict(hair=c(['bun', 'long', 'waves', 'bob', 'tail', 'short']), coat=c(['sweater', 'jacket', 'dress', 'jacket', 'hood']), beard=None, hat=c([None, None, None, 'shawl' if age > 45 else 'beanie', 'beanie']), lips=r.uniform(.8, 1.2), arch=r.uniform(-.2, .6))
    else: o = dict(hair=c(['short', 'crop', 'side', 'messy', 'curly'] + (['fringe', 'bald', 'fringe'] if age > 45 else [])), coat=c(['jacket', 'sweater', 'worker', 'hood', 'leather']), beard=c([None, 'stubble', 'shade', 'moustache', 'full', 'goatee', 'short'] + (['long'] if age > 55 else [])) if age > 19 else None, hat=c([None, None, None, 'beanie', 'cap', 'ushanka', 'helmet']))
    o.update(sex=sex, age=age, tone=tone, face=c(['oval', 'round', 'heart', 'long'] if f else ['oval', 'round', 'square', 'long', 'heavy']), w=r.uniform(.96, 1.05), jaw=r.uniform(.94, 1.04), turn=r.choice((-1, 1)) * r.uniform(.15, .5), eyes=r.uniform(.93, 1.1), lid=r.uniform(.2, .5), tilt=r.uniform(-.6, .8), gap=r.uniform(11.8, 13.1),
             brow=r.uniform(.8, 1.4), nose=r.uniform(.92, 1.18), nw=r.uniform(.9, 1.3), hump=c([0, 0, .4, .9]), mouth=r.uniform(.92, 1.1), cloth=c([.2, .3, .4, .5, .62]), scarf=c([None, None, None, .3, .8]), glasses=c([None] * 5 + ['round', 'square', 'half' if age > 45 else 'round']), marks=c([(), (), (), ('mole',), ('freckles',), ('soot',), ('tape',), ('cut',)]), mood=c(['calm', 'calm', 'calm', 'glad', 'grim', 'fear']), teeth=c([0, 0, 1]))
    if o['face'] == 'round' and f: o['w'] = min(o['w'], 1.)
    o.update(fixed); return o


def sheet(rows, path, w=192, h=208):
    im = Image.new('L', (max(len(r) for r in rows) * (w + 6), len(rows) * (h + 6)), 90)
    for y, r in enumerate(rows):
        for x, a in enumerate(r): im.paste(Image.fromarray(np.where(a, 0, 255).astype('uint8')), (x * (w + 6) + 3, y * (h + 6) + 3))
    im.save(ROOT / 'build' / path); return im
def ground(w=192, h=208):  # the dark of the metro with a little light behind the head
    y, x = np.mgrid[0:h, 0:w].astype('float32'); d = np.hypot((x - w * .47) / w, (y - h * .42) / h); v = np.clip(1.62 - d * 1.75, .2, 1); return press.ink(v, 'flat')
def _fig(o): return figure(**o)
def _one(o): return Face(**o).draw().ink(ground())


if __name__ == '__main__':
    import multiprocessing as mp, time; t = time.time()
    with mp.Pool(8) as pool: F = pool.map(_one, list(CAST.values()) + [anybody(i) for i in range(20)] + [{**CAST[k], 'mood': m} for k in ('rita', 'mark') for m in MOODS], 1)
    from sprites import cut, scaled
    with mp.Pool(8) as pool: G = pool.map(_fig, [CAST[k] for k in CAST] + [anybody(i) for i in range(11)], 1)
    b = []
    for l, a in G:
        q = np.zeros((190, 150), bool); i, m = cut(*scaled(l, a, 190), 0); q[:] = np.where(m, i, ground(190, 190)[:, :])[:, 20:170]; b.append(q)
    sheet([b[:10], b[10:20], b[20:30]], 'people_men.png', 150, 190)
    n = len(CAST); sheet([F[:7], F[7:14], F[14:n]], 'people.png'); sheet([F[n:n + 10], F[n + 10:n + 20]], 'people_any.png'); sheet([F[n + 20:]], 'people_moods.png'); print(len(F), 'faces', round(time.time() - t, 1), 's')
