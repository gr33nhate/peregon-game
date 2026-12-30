"""Whole pictures: the comics, the title, the base seen from above at an angle, and the strips with faces for talks.
    python art/comics.py    build/comics.png to look at"""
import hashlib, math, multiprocessing as mp, pathlib, random, sys
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import actors, blocks
import press
from models import Model, rot, punch
from sprites import blur
import beasts
ROOT = pathlib.Path(__file__).resolve().parent.parent
BLACK = '/System/Library/Fonts/Supplemental/Arial Black.ttf'
N = 960
class Art(dict):  # models are kept on the disk, so a worker takes only those it needs
    def __missing__(self, k): self[k] = actors._job(k)[1]; return self[k]
ART = Art()
def art(): return ART


class Pic:
    """Light 0..255 drawn at double size; ink() makes it black and white."""
    kind = 'front'
    def __init__(self, v=0): self.im = Image.new('L', (N, N), v); self.d = ImageDraw.Draw(self.im)
    def a(self): return np.asarray(self.im, 'float32')
    def set(self, a): self.im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); self.d = ImageDraw.Draw(self.im)
    def grad(self, top, bottom, y0=0, y1=N): a = self.a().copy(); a[y0:y1] = np.linspace(top, bottom, y1 - y0)[:, None]; self.set(a)
    def poly(self, pts, v): self.d.polygon([tuple(p) for p in pts], fill=v)
    def line(self, pts, v, w=4): self.d.line([tuple(p) for p in pts], fill=v, width=w, joint='curve')
    def noise(self, k, seed=1, cell=60):
        r = np.random.default_rng(seed); m = 0
        for c, q in ((cell, 1), (cell // 3, .5), (cell // 9 + 1, .25)): m = m + q * np.asarray(Image.fromarray((r.random((N // c + 2, N // c + 2)) * 255).astype('uint8')).resize((N, N), Image.BICUBIC), 'float32')
        self.set(self.a() + (m / 1.75 - 127) / 127 * k)
    def glow(self, x, y, r, k, sx=1., sy=1.): Y, X = np.mgrid[0:N, 0:N]; q = np.hypot((X - x) / sx, (Y - y) / sy) / r; self.set(self.a() + k * np.clip(1 - q, 0, 1) ** 1.6)
    def shade(self, pts, k, soft=30):  # brighter or darker inside a polygon with a soft edge
        m = Image.new('L', (N, N), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=255); m = np.asarray(m.filter(ImageFilter.GaussianBlur(soft)), 'float32') / 255; self.set(self.a() * (1 + (k - 1) * m) if k < 1 else self.a() + (k - 1) * 100 * m)
    def fig(self, name, x, foot, h, gain=1., flip=False, flat=None, edge=0, cut=None):
        """name: a model of actors; x: its middle, foot: where it stands, h: its height; flat: a silhouette of this light"""
        l, a = art()[name]; n = int(h / .92); f = Image.fromarray((np.clip(punch(l) * gain, 0, 1) * 255).astype('uint8')).resize((n, n), Image.LANCZOS); m = Image.fromarray((a * 255).astype('uint8')).resize((n, n), Image.LANCZOS)
        if flip: f, m = f.transpose(Image.FLIP_LEFT_RIGHT), m.transpose(Image.FLIP_LEFT_RIGHT)
        if flat is not None: f = Image.new('L', (n, n), flat)
        p = (int(x - n / 2), int(foot - n * .955))
        if edge: self.im.paste(edge, p, m.filter(ImageFilter.MaxFilter(9)))
        else: self.im.paste(0, p, m.filter(ImageFilter.MaxFilter(5)))
        self.im.paste(f, p, m); self.d = ImageDraw.Draw(self.im)
    def model(self, m, x, y, w, h, cam, at, gain=1., **kw):
        l, a = m.shoot(w, h, cam, at, **kw); self.im.paste(Image.fromarray((np.clip(punch(l) * gain, 0, 1) * 255).astype('uint8')), (int(x), int(y)), Image.fromarray((a * 255).astype('uint8'))); self.d = ImageDraw.Draw(self.im)
    def quad(self, tex, q, k=1.):  # a square picture put on four corners: left top, right top, right bottom, left bottom
        t = tex if isinstance(tex, Image.Image) else Image.fromarray(np.clip(tex * 255, 0, 255).astype('uint8')); S = t.size[0]; src = [(0, 0), (S, 0), (S, S), (0, S)]
        A = []
        for (x, y), (u, v) in zip(q, src): A += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        c = np.linalg.solve(np.array(A, float), np.array([z for p in src for z in p], float)); o = t.transform((N, N), Image.PERSPECTIVE, c, Image.BICUBIC); m = Image.new('L', (N, N), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in q], fill=255)
        self.im.paste(o.point(lambda v: int(min(255, v * k))), (0, 0), m); self.d = ImageDraw.Draw(self.im)
    def frame(self): self.d.rectangle((0, 0, N - 1, N - 1), outline=0, width=8)
    def ink(self, h=480):
        a = np.asarray(self.im.resize((480, 480), Image.LANCZOS), 'float32') / 255; a = np.clip(a + (a - blur(a, 2)) * .9, 0, 1)
        return press.ink(a, self.kind)


def tex(k): return blocks.g(blocks.base(k)) if False else blocks.base(k)
def skyline(p, y, seed, v, lit=0, h=(120, 330)):
    r = random.Random(seed); x = -20
    while x < N:
        w = r.randint(90, 190); t = y - r.randint(*h); p.poly([(x, N), (x, t), (x + w * .4, t - r.randint(0, 24)), (x + w, t + r.randint(0, 30)), (x + w, N)], v)
        if lit:
            for i in range(int(w // 34)):
                for j in range(int((y - t) // 46)):
                    if r.random() < lit: p.d.rectangle((x + 14 + i * 34, t + 26 + j * 46, x + 28 + i * 34, t + 50 + j * 46), fill=230)
        x += w + r.randint(-6, 22)
def plane(p, x, y, s, v=0): p.poly([(x - 9 * s, y), (x + 9 * s, y - 1.5 * s), (x + 12 * s, y), (x + 9 * s, y + 1.2 * s)], v); p.poly([(x - 1 * s, y), (x - 6 * s, y + 8 * s), (x + 1 * s, y + 8 * s - 6 * s), (x + 4 * s, y)], v); p.poly([(x - 1 * s, y), (x - 5 * s, y - 6 * s), (x + 3 * s, y)], v); p.poly([(x - 9 * s, y), (x - 11 * s, y - 4 * s), (x - 7 * s, y)], v)
def letter_m(p, x, y, s, v=255, back=0): p.d.ellipse((x - s, y - s, x + s, y + s), fill=back, outline=v, width=int(s * .1) + 1); f = ImageFont.truetype(BLACK, int(s * 1.15)); p.d.text((x, y), 'M', fill=v, font=f, anchor='mm')
def tunnel(p, cx, cy, light=60, rings=9, floor=True, far=0):
    """The inside of a round tunnel looking along it."""
    for i in range(rings):
        k = .8 ** i; r = 720 * k; v = int(light * (1 - i / rings) ** 1.3 + far * (i / rings) ** 2); p.d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=v, outline=max(0, v - 34), width=int(16 * k) + 2)
        for q in range(24): t = q * math.pi / 12 + .13 * (i % 2); p.d.line((cx + math.cos(t) * r, cy + math.sin(t) * r, cx + math.cos(t) * r * .8, cy + math.sin(t) * r * .8), fill=max(0, v - 28), width=int(5 * k) + 1)
    if floor:
        p.poly([(0, N), (cx - 60, cy + 60), (cx + 60, cy + 60), (N, N)], int(light * .5)); z = [1.0 / (1 + i * .42) for i in range(24)]
        for k in z: y = cy + 50 + (N - cy) * k; w = 420 * k; p.d.line((cx - w, y, cx + w, y), fill=int(light * .15 + 8), width=int(30 * k) + 1)
        for s in (-1, 1): p.poly([(cx + s * 270, N), (cx + s * 304, N), (cx + s * 17, cy + 62), (cx + s * 14, cy + 62)], min(255, light * 3 + 40))


def c_news():
    p = Pic(70); p.noise(26, 3, 90)
    for y in range(0, N, 150): p.d.line((0, y + 20, N, y - 10), fill=20, width=6)
    im = Image.new('L', (760, 900), 236); d = ImageDraw.Draw(im); r = random.Random(5)
    d.rectangle((40, 40, 720, 58), fill=20); d.rectangle((40, 128, 720, 134), fill=20); f = ImageFont.truetype(BLACK, 54); d.rectangle((60, 74, 700, 118), fill=30)
    for i in range(9): d.rectangle((60 + i * 72, 74, 66 + i * 72, 118), fill=236)
    for x0, x1, y in ((40, 720, 156), (40, 560, 212)): d.rectangle((x0, y, x1, y + 40), fill=0); [d.rectangle((x, y, x + 9, y + 40), fill=236) for x in range(x0 + 38, x1, 52)]
    d.rectangle((40, 280, 460, 580), fill=150)                                  # the photograph: columns of machines on a road
    d.polygon([(40, 580), (40, 470), (240, 380), (300, 380), (460, 500), (460, 580)], fill=60)
    for i in range(5):
        k = 1 - i * .17; x, y = 170 + i * 24, 520 - i * 32; d.rectangle((x - 64 * k, y - 26 * k, x + 64 * k, y + 22 * k), fill=10); d.rectangle((x - 30 * k, y - 52 * k, x + 30 * k, y - 26 * k), fill=0); d.line((x + 20 * k, y - 40 * k, x + 100 * k, y - 46 * k), fill=0, width=int(9 * k))
    for cx, y0, y1 in ((40, 610, 860), (270, 610, 860), (500, 280, 860)):
        for y in range(y0, y1, 15): d.rectangle((cx, y, cx + (200 if (y // 15) % 7 else r.randint(70, 150)), y + 6), fill=90)
    p.quad(im.resize((900, 900)), [(120, 60), (800, 20), (900, 880), (170, 930)]); p.line([(800, 20), (900, 880), (170, 930)], 0, 8); p.line([(462, 40), (535, 905)], 160, 8)
    for q, v in ((128, 235), (112, 60), (98, 120)): p.d.ellipse((820 - q, 760 - q, 820 + q, 760 + q), fill=v)
    p.d.arc((880, 690, 1010, 830), -80, 80, fill=235, width=24); p.d.ellipse((770, 700, 830, 740), fill=180); p.shade([(0, 0), (N, 0), (N, 300), (0, 620)], .62, 80); p.glow(420, 420, 700, 40); return p
def c_siren():
    p = Pic(); p.grad(26, 190, 0, 760); p.noise(46, 8, 200)
    for x, t in ((250, -.42), (640, .3), (840, .06)): p.shade([(x, 800), (x + 760 * math.sin(t) - 50, 800 - 760 * math.cos(t)), (x + 760 * math.sin(t) + 50, 800 - 760 * math.cos(t))], 2.0, 10)
    for i, (x, y) in enumerate(((560, 150), (700, 210), (830, 130), (690, 90), (440, 230))): plane(p, x, y, 3.4 - i * .2)
    skyline(p, 840, 3, 34, .1); skyline(p, 940, 9, 8, .06, (90, 200)); p.d.rectangle((228, 300, 262, N), fill=0)
    m = Model(); m.skin('i', .72, .8); m.skin('b', .03); m.skin('d', .3, .5)
    for s, y in ((1, .3), (-1, -.05)): m.limb((0, y, 0), (.34 * s, y, .12), .09, .13, 'd'); [m.tube((.2 * s + s * .09 * i, y, .07 + .035 * i), (.2 * s + s * .09 * (i + 1), y, .07 + .035 * (i + 1)), .1 + .05 * i, 'i') for i in range(5)]; m.ball((.69 * s, y, .26), (.03, .24, .24), 'b', R=rot(0, -20 * s))
    m.box((0, .12, 0), (.1, .5, .1), 'd', e=.02); p.model(m, -60, 180, 620, 620, (0.1, -.5, 3.6), (0, .1, 0), 1.15, f=1500, far=9, lamp=(-.6, .9, .4), back=(.8, .3, -.6))
    for s, cx, cy in ((1, 440, 380), (-1, 60, 520)):
        for r in (110, 160, 210): a0, a1 = (-34, 34) if s > 0 else (146, 214); p.d.arc((cx - r, cy - r, cx + r, cy + r), a0, a1, fill=245, width=9)
    return p
def c_street():
    p = Pic(); p.grad(40, 200, 0, 560); p.noise(40, 12, 180); t = blocks.g(blocks.base('house')) if hasattr(blocks.base('house'), 'im') else None
    p.poly([(0, N), (0, 760), (430, 520), (560, 520), (N, 760), (N, N)], 96); r = random.Random(4)
    for s in (0, 1):
        X = lambda x: N - x if s else x
        for x0, x1, h0 in ((0, 180, 0), (180, 310, 120), (310, 400, 230)):
            k0, k1 = (430 - x0) / 430, (430 - x1) / 430; Y = lambda k, u: 520 - u * k * 2.1 + k * 240; p.poly([(X(x0), Y(k0, 330)), (X(x1), Y(k1, 330)), (X(x1), Y(k1, 0)), (X(x0), Y(k0, 0))], 36 + 12 * s)
            for i in range(4):
                for j in range(5):
                    a, b = x0 + (x1 - x0) * (i + .2) / 4, x0 + (x1 - x0) * (i + .72) / 4; ka, kb = (430 - a) / 430, (430 - b) / 430; u, v = 58 + j * 54, 88 + j * 54; p.poly([(X(a), Y(ka, u)), (X(b), Y(kb, u)), (X(b), Y(kb, v)), (X(a), Y(ka, v))], 235 if r.random() < .16 else 8)
    p.d.rectangle((395, 430, 600, 545), fill=225); p.d.rectangle((380, 408, 615, 436), fill=20); [p.d.rectangle((410 + i * 46, 450, 442 + i * 46, 545), fill=60) for i in range(4)]; p.d.rectangle((492, 250, 502, 410), fill=0); letter_m(p, 497, 240, 62); p.glow(497, 500, 260, 90)
    for n, x, f, h in (('man_folk', 455, 580, 90), ('man_folk2', 540, 590, 96), ('man_lev', 420, 620, 120), ('man_zhuk', 590, 640, 130), ('man_rita', 500, 690, 190), ('man_mark', 350, 760, 260), ('man_folk2', 690, 800, 310)): p.fig(n, x, f, h, flat=6, edge=150)
    p.fig('man_hero', 510, 1130, 620, flat=0, edge=190); p.poly([(300, N), (360, 900), (660, 900), (720, N)], 0) if False else None
    for i in range(3): plane(p, 170 + i * 90, 110 + i * 34, 3 - i * .4)
    return p
def leaf(p, x0, x1, v=120, y0=70, y1=880, seed=1):  # one half of the great gate
    p.d.rectangle((x0, y0, x1, y1), fill=v, outline=0, width=10); w = x1 - x0
    for i in range(1, 5): y = y0 + (y1 - y0) * i / 5; p.d.rectangle((x0 + 8, y - 16, x1 - 8, y + 16), fill=min(255, v + 46), outline=0, width=5); [p.d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=20) for x in np.linspace(x0 + 34, x1 - 34, max(2, int(w // 80)))]
    for x in np.linspace(x0, x1, max(2, int(w // 110)) + 1)[1:-1]: p.d.rectangle((x - 9, y0 + 8, x + 9, y1 - 8), fill=int(v * .6))
def c_gate(gap, k):
    p = Pic(18); p.d.rectangle((0, 0, N, 70), fill=52); p.poly([(0, N), (0, 880), (N, 880), (N, N)], 66); p.d.rectangle((480 - gap - 40, 70, 480 + gap + 40, 880), fill=235)
    if gap > 60:
        skyline_y = 520; p.d.rectangle((480 - gap - 40, 70, 480 + gap + 40, 880), fill=250); [p.poly([(480 - gap, y), (480 + gap, y), (480 + gap, y + 16), (480 - gap, y + 16)], 150) for y in range(560, 880, 44)]
        for n, x, f, h in (('man_folk', 430, 830, 330), ('man_folk2', 520, 800, 300), ('man_rita', 575, 850, 350)): p.fig(n, x, f, h, flat=10, edge=250)
    leaf(p, 480 - gap - 520, 480 - gap, 120); leaf(p, 480 + gap, 480 + gap + 520, 104)
    p.shade([(480 - gap, 880), (480 + gap, 880), (480 + gap * 3 + 160, N), (480 - gap * 3 - 160, N)], 2.4, 14)
    if k == 1:
        p.fig('man_mark', 170, 950, 520, gain=1.1, edge=230); p.line([(210, 640), (330, 560), (330, 520)], 0, 26); p.line([(210, 640), (330, 560), (330, 520)], 200, 12)
        p.fig('man_gleb', 800, 960, 560, gain=1.05, edge=230)
    if k == 2:
        for i in range(4): y = 470 + i * 34; p.poly([(500, y), (400 - (8 if i in (1, 2) else 0), y + 4), (394 - (8 if i in (1, 2) else 0), y + 14), (402, y + 26), (500, y + 26)], 235); p.line([(500, y), (400, y + 3)], 0, 5); p.line([(402, y + 28), (500, y + 28)], 0, 5)
        p.poly([(480 - gap, 440), (480 + gap, 440), (480 + gap, 640), (480 - gap, 640)], 30); p.poly([(500, 610), (440, 560), (426, 574), (470, 650), (500, 660)], 225)
    if k == 3:
        p.shade([(0, 0), (N, 0), (N, N), (0, N)], .5, 1); p.glow(480, 120, 640, 165, .9, 1.25); p.d.line((480, 0, 480, 84), fill=0, width=8); p.poly([(420, 116), (450, 80), (510, 80), (540, 116)], 10); p.d.ellipse((446, 100, 514, 140), fill=255)
        for n, x, h in (('man_folk', 90, 380), ('man_rita', 210, 400), ('man_gleb', 350, 420), ('man_tasya', 470, 300), ('man_hero', 590, 440), ('man_mark', 740, 430), ('man_folk2', 880, 390)): p.fig(n, x, 990, h, flat=8, edge=120)
    return p
def c_weeks():
    p = Pic(120); p.noise(30, 5, 120); r = random.Random(8)
    for y in range(0, 760, 95): p.d.line((0, y, N, y), fill=86, width=5); [p.d.line((x + (y // 95 % 2) * 70, y, x + (y // 95 % 2) * 70, y + 95), fill=86, width=5) for x in range(0, N, 140)]
    p.glow(250, 190, 620, 130); p.shade([(620, 0), (N, 0), (N, N), (700, N)], .45, 90); n = 0
    for w in range(6):
        for q in range(7):
            x, y = 380 + w % 3 * 176 + min(q, 5) * 22, 110 + w // 3 * 170; n += 1
            if q == 5: p.line([(x - 118, y + 86), (x + 8, y + 12)], 0, 9)
            elif q < 5: p.line([(x + r.randint(-4, 4), y), (x + r.randint(-4, 4), y + 100)], 0, 9)
            else: p.line([(x + 14, y + 8), (x + 18, y + 92)], 0, 9)
    p.poly([(0, N), (0, 780), (N, 780), (N, N)], 52); p.d.line((0, 780, N, 780), fill=0, width=8)
    p.d.line((250, 0, 250, 130), fill=0, width=6); p.poly([(190, 178), (226, 130), (274, 130), (310, 178)], 14); p.d.ellipse((222, 160, 278, 214), fill=255)
    p.fig('prop_table', 230, 900, 360, 1.1); p.fig('man_tasya', 470, 930, 500, 1.1); p.fig('man_gleb', 760, 960, 600, .95); return p
def c_sky():
    p = Pic(); p.grad(90, 235, 0, 800); p.noise(60, 21, 220)
    for i in range(7): x, y = 200 + i % 4 * 170 + i * 14, 150 + i // 4 * 130 + i % 4 * 26; p.line([(x - 260, y + 70), (x - 40, y + 10)], 250, 7); plane(p, x, y, 5)
    skyline(p, 860, 17, 16, .07); p.d.rectangle((716, 380, 726, N), fill=0); letter_m(p, 721, 380, 70); return p
def c_radio():
    p = Pic(56); p.noise(20, 4, 100); [p.d.line((0, y, N, y), fill=34, width=5) for y in range(0, N, 120)]; [p.d.line((x, 0, x, N), fill=34, width=5) for x in range(0, N, 120)]
    p.glow(500, 330, 560, 150); m = Model(); m.skin('b', .16, 1.1); m.skin('w', .85, .3); m.skin('k', .03); m.skin('s', .6, 1.)
    m.box((0, 0, 0), (.42, .56, .16), 'b', e=.05); m.tube((0, -.02, .16), (0, -.02, .2), .27, 'w'); m.tube((0, -.02, .2), (0, -.02, .215), .1, 'b')
    for i in range(10): t = i * .56 + .5; m.tube((math.cos(t) * .195, math.sin(t) * .195 - .02, .18), (math.cos(t) * .195, math.sin(t) * .195 - .02, .206), .04, 'k')
    for i in range(3): m.box((-.2 + i * .2, .42, .17), (.05, .03, .02), 's')
    for s in (-1, 1): m.limb((s * .3, .6, .12), (s * .3, .7, .2), .04, .03, 's')
    m.path([(.52, -.5, .3), (.62, -.2, .36), (.56, .1, .32)], [.075, .05, .075], 'b'); m.ball((.5, -.54, .34), (.13, .1, .13), 'b', .04); m.ball((.55, .15, .34), (.13, .1, .13), 'b', .04)
    p.model(m, 190, 40, 680, 680, (.3, .1, 4), (0.05, 0, 0), 1.2, f=1600, far=9, lamp=(-.8, .9, .3), back=(.9, .2, -.5)); r = random.Random(3)
    x = [700 + 60 * math.sin(i * .5) for i in range(26)]; p.line([(a, 560 + i * 14) for i, a in enumerate(x)], 0, 14)
    for i in range(5): R = 70 + i * 34; p.d.arc((790 - R, 520 - R, 790 + R, 520 + R), -30, 40, fill=250, width=6)
    p.fig('man_gleb', 180, 1240, 760, 1.05); p.fig('man_tasya', 420, 1130, 520, 1.05); p.fig('man_mark', 860, 1290, 800, .9); return p
def c_rubble():
    p = Pic(10); tunnel(p, 480, 420, 110, 7); r = random.Random(6); m = Model(); m.skin('c', .6, 0, .02, 9); m.skin('r', .3, .4); m.skin('k', .1)
    for i in range(60): t = r.random(); x = r.uniform(-1.5, 1.5) * (1.1 - t * .55); y = t * 1.5 * (1 - abs(x) * .3); s = r.uniform(.1, .28) * (1.2 - t * .5); m.box((x, y, -abs(x) * .1 - t * .5), (s, s * r.uniform(.4, .8), s), 'c', R=rot(r.uniform(-40, 40), r.uniform(0, 90), r.uniform(-40, 40)), e=.02)
    for i in range(9): x = r.uniform(-1.2, 1.2); m.path([(x, r.uniform(.1, .7), .2), (x + r.uniform(-.2, .2), r.uniform(.8, 1.3), .4), (x + r.uniform(-.4, .4), r.uniform(1., 1.6), .5)], [.014, .012, .01], 'r')
    m.box((.55, .06, .75), (.09, .05, .2), 'k', e=.04, R=rot(0, 30)); m.limb((.62, .1, .62), (.68, .3, .5), .07, .08, 'k')
    p.model(m, 0, 150, 960, 760, (0, .9, 5.2), (0, .72, 0), 1.2, f=1500, far=12, lamp=(-1.4, 1.2, .5), back=(.7, .6, -.6)); p.fig('man_hero', 170, 1010, 430, flat=0, edge=200); return p
def c_city():
    p = Pic(); p.grad(70, 245, 0, 640); p.noise(70, 33, 260); p.glow(640, 210, 420, 120); p.d.ellipse((580, 150, 700, 270), fill=255)
    skyline(p, 640, 41, 150, 0, (60, 260)); skyline(p, 700, 5, 96, 0, (100, 340)); r = random.Random(11); p.poly([(0, N), (0, 700), (N, 700), (N, N)], 178)
    p.poly([(120, N), (450, 690), (560, 690), (900, N)], 120); [p.poly([(500 + (i - .3) * 5, y), (512 + i * 6, y), (516 + i * 8, y + 14 + i * 6), (496 + i * 4, y + 14 + i * 6)], 235) for i, y in enumerate((715, 745, 790, 850, 925))]
    for s in (0, 1):
        X = lambda x: N - x if s else x; h = 40 if s else 28
        p.poly([(X(0), 60 + s * 70), (X(110), 90 + s * 50), (X(130), 170), (X(210), 190 + s * 40), (X(230), 300), (X(290), 330), (X(290), 730), (X(0), 900)], h)
        for i in range(5):
            for j in range(7): x, k = 20 + i * 52, 1 - i * .12; y = 230 + i * 26 + j * 78 * k; (y < 700 - i * 8) and p.poly([(X(x), y), (X(x + 30 * k), y + 5), (X(x + 30 * k), y + 50 * k), (X(x), y + 48 * k)], 4 if r.random() < .8 else 130)
    p.fig('prop_car', 300, 850, 170, 1.); p.fig('prop_car', 690, 800, 120, .9); p.fig('prop_tree', 800, 860, 420, .5); p.fig('prop_tree', 90, 940, 560, .5); p.fig('man_hero', 470, 940, 330, flat=0, edge=250)
    for i in range(90): x, y = r.randint(0, N), r.randint(0, N); p.d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=255)
    return p
def c_library():
    p = Pic(40); p.poly([(0, N), (300, 560), (660, 560), (N, N)], 86); p.d.rectangle((300, 130, 660, 560), fill=66); r = random.Random(12)
    p.d.rectangle((400, 160, 560, 470), fill=250); [p.d.line((x, 160, x, 470), fill=20, width=9) for x in (400, 480, 560)]; [p.d.line((400, y, 560, y), fill=20, width=9) for y in (160, 262, 366, 470)]; p.poly([(400, 160), (470, 160), (440, 230), (400, 250)], 40)
    for s in (0, 1):
        X = lambda x: N - x if s else x
        p.poly([(X(0), 0), (X(300), 130), (X(300), 560), (X(0), N)], 26)
        for i in range(6):
            Y = lambda x, u: (u * (N - (N - 430) * x / 300)) + 130 * x / 300; u0 = i / 6
            p.line([(X(0), Y(0, u0)), (X(300), Y(300, u0))], 130, 8); x = 6
            while x < 290:
                w = r.randint(9, 20) * (1.3 - x / 330); k = r.uniform(.03, .06)
                if r.random() < .84: p.poly([(X(x), Y(x, u0 + k)), (X(x + w), Y(x + w, u0 + k)), (X(x + w), Y(x + w, u0 + .155)), (X(x), Y(x, u0 + .155))], r.choice((70, 120, 170, 215, 40)))
                x += w + 2
    p.shade([(400, 160), (560, 160), (760, N), (240, N)], 1.9, 26); p.fig('prop_table', 480, 930, 520, 1.25, edge=20)
    for x in (430, 500): p.d.ellipse((x - 28, 640, x + 28, 684), outline=0, width=8)
    p.line([(458, 660), (472, 660)], 0, 7); p.poly([(560, 650), (650, 640), (664, 690), (572, 702)], 250); [p.d.line((574, 662 + i * 11, 648, 654 + i * 11), fill=60, width=3) for i in range(4)]
    for i in range(12): x, y = r.randint(120, 860), r.randint(780, 940); p.poly([(x, y), (x + 52, y - 12), (x + 66, y + 18), (x + 10, y + 30)], r.choice((230, 200, 150))); p.line([(x, y), (x + 52, y - 12), (x + 66, y + 18), (x + 10, y + 30), (x, y)], 0, 3)
    return p
def c_ride():
    p = Pic(6); tunnel(p, 480, 400, 86, 9, True, 40); p.shade([(480, 560), (180, 250), (780, 250)], 1.8, 70); p.glow(480, 400, 300, 190)
    m = actors.prop('trolley'); l, a = m.shoot(620, 460, (0, 1.4, -4.2), (0, .3, 0), f=1900, far=9, size=1., lamp=(-.8, .4, .2), back=(.2, .5, -1)); p.im.paste(Image.fromarray((np.clip(punch(l), 0, 1) * 255).astype('uint8')), (170, 500), Image.fromarray((a * 255).astype('uint8'))); p.d = ImageDraw.Draw(p.im)
    p.fig('man_hero', 430, 800, 380, flat=0, edge=215); p.fig('man_folk', 570, 800, 0, flat=0) if False else None
    for s in (-1, 1): p.d.ellipse((480 + s * 330 - 16, 250, 480 + s * 330 + 16, 282), fill=255); p.glow(480 + s * 330, 266, 120, 140)
    return p
def c_end_line():
    p = Pic(30); p.noise(12, 3, 90); pts = [(90, 180), (250, 180), (400, 180), (520, 110), (690, 110), (520, 250), (690, 250), (820, 180), (900, 260), (860, 380)]
    for a, b in ((0, 1), (1, 2), (2, 3), (3, 4), (2, 5), (5, 6), (4, 7), (6, 7), (7, 8), (8, 9)): p.line([pts[a], pts[b]], 200, 12)
    for x, y in pts: p.glow(x, y, 120, 150); p.d.ellipse((x - 20, y - 20, x + 20, y + 20), fill=255, outline=0, width=6)
    p.glow(480, 640, 520, 110); p.fig('prop_table', 480, 960, 560, 1.15); p.fig('man_vera', 480, 1130, 760, .85, edge=140); p.fig('man_ilina', 130, 1090, 620, .9); p.fig('man_kornev', 830, 1120, 680, 1.1); p.fig('man_foma', 285, 1160, 600, .8, flat=20, edge=140) if False else None
    p.d.rectangle((0, 860, N, N), fill=22); p.d.rectangle((0, 852, N, 866), fill=190); m = Model(); m.skin('b', .2, 1.); m.skin('w', .9)
    m.box((0, 0, 0), (.4, .14, .3), 'b', e=.06); m.tube((0, .1, .1), (0, .2, .16), .2, 'w'); m.path([(-.4, .32, 0), (0, .38, 0), (.4, .32, 0)], [.09, .06, .09], 'b'); p.model(m, 560, 690, 260, 190, (0, 1, 4), (0, .1, 0), 1.2, f=1000, far=8, lamp=(-.6, .9, .3)); return p
def c_end_home():
    p = Pic(46); p.poly([(0, N), (0, 700), (N, 700), (N, N)], 90)
    for x in (120, 480, 840): p.d.rectangle((x - 44, 0, x + 44, 720), fill=100); p.d.rectangle((x - 44, 0, x - 24, 720), fill=170); p.d.rectangle((x - 60, 690, x + 60, 726), fill=60)
    for x in (300, 660): p.glow(x, 130, 480, 165); p.d.line((x, 0, x, 110), fill=0, width=6); p.poly([(x - 60, 150), (x - 26, 104), (x + 26, 104), (x + 60, 150)], 8); p.d.ellipse((x - 28, 130, x + 28, 182), fill=255)
    back = (('man_kornev', 70, 400), ('man_folk2', 190, 380), ('man_lev', 330, 400), ('man_folk', 610, 400), ('man_ilina', 760, 390), ('man_matvey', 890, 400))
    for n, x, h in back: p.fig(n, x, 800, h, .85)
    for n, x, h in (('man_mark', 150, 500), ('man_gleb', 310, 500), ('man_anna', 690, 490), ('man_rita', 850, 480)): p.fig(n, x, 900, h, 1.1)
    p.fig('man_vera', 490, 940, 560, .95, edge=200); p.fig('man_tasya', 610, 960, 400, 1.15); p.fig('man_zhuk', 380, 970, 420, 1.05); l, a = art()['dogsit'] if 'dogsit' in art() else (None, None); return p
def c_end_quiet():
    p = Pic(4); p.glow(420, 420, 560, 190); p.shade([(0, 0), (N, 0), (N, 160), (0, 160)], .3, 60); p.d.line((420, 0, 420, 210), fill=60, width=6); p.poly([(340, 280), (390, 206), (450, 206), (500, 280)], 8); p.d.ellipse((384, 254, 456, 314), fill=255)
    p.fig('man_hero', 420, 1040, 640, 1.1); p.fig('prop_table', 430, 1000, 720, 1.2)
    for s in (-1, 1): p.poly([(430, 690), (430 + s * 120, 660), (430 + s * 136, 730), (430, 762)], 250); p.line([(430, 690), (430 + s * 120, 660), (430 + s * 136, 730), (430, 762), (430, 690)], 0, 5); [p.line([(430 + s * 18, 702 + i * 13), (430 + s * 112, 678 + i * 13)], 90, 3) for i in range(4)]
    return p
def c_dead():
    p = Pic(50); p.noise(18, 9, 100); p.poly([(0, N), (0, 640), (N, 640), (N, N)], 40); p.glow(480, 260, 560, 150); p.d.line((480, 0, 480, 150), fill=0, width=6); p.poly([(410, 210), (450, 146), (510, 146), (550, 210)], 8); p.d.ellipse((448, 190, 512, 244), fill=255)
    p.fig('prop_bed', 480, 900, 860, 1.2); p.poly([(560, 560), (700, 540), (740, 600), (590, 624)], 150); p.line([(560, 560), (700, 540), (740, 600), (590, 624), (560, 560)], 0, 6); p.line([(630, 550), (662, 612)], 0, 5); return p
def c_dog():
    p = Pic(40); p.noise(14, 2, 100); p.poly([(0, N), (0, 700), (N, 700), (N, N)], 80); p.glow(480, 420, 620, 130)
    l, a = beasts.dog(False); l = np.asarray(l, 'float32'); l = l / max(1., l.max()); a = np.asarray(a, 'float32'); m = Image.fromarray(((a > a.max() / 2) * 255).astype('uint8')).resize((800, 800), Image.LANCZOS); f = Image.fromarray((np.clip(l * 1.25, 0, 1) * 255).astype('uint8')).resize((800, 800), Image.LANCZOS)
    p.im.paste(235, (80, 90), m.filter(ImageFilter.MaxFilter(9))); p.im.paste(f, (80, 90), m); p.d = ImageDraw.Draw(p.im); p.d.ellipse((380, 860, 580, 930), fill=200, outline=0, width=8); p.d.ellipse((400, 868, 560, 902), fill=40); return p
STROKES = [  # the name of the game in Chinese, drawn by hand: no font may be put into the package and none is copied. Three signs in squares of 100
    [((30, 4), (12, 30)), ((12, 30), (34, 30)), ((34, 30), (8, 58)), ((8, 58), (40, 54)), ((5, 90), (40, 80)),
     ((62, 2), (45, 32)), ((58, 16), (90, 16)), ((90, 16), (44, 62)), ((56, 30), (98, 60)), ((60, 64), (78, 73)), ((52, 82), (76, 96))],
    [((50, 0), (50, 32)), ((50, 15), (84, 15)), ((20, 33), (82, 33)), ((20, 33), (20, 64)), ((82, 33), (82, 64)), ((20, 64), (82, 64)),
     ((14, 78), (5, 97)), ((34, 79), (39, 95)), ((57, 79), (63, 95)), ((78, 77), (93, 97))],
    [((22, 2), (27, 13)), ((4, 24), (46, 24)), ((13, 38), (19, 68)), ((39, 36), (32, 68)), ((3, 86), (48, 79)),
     ((72, 0), (72, 46)), ((72, 21), (98, 21)), ((55, 48), (95, 48)), ((55, 48), (55, 94)), ((95, 48), (95, 94)), ((55, 94), (95, 94))]]
def strokes(p, x, y, k, w, fill):
    for n, sign in enumerate(STROKES):
        for a, b in sign:
            (ax, ay), (bx, by) = ((x + (n * 128 + u) * k, y + v * k) for u, v in (a, b)); d = max(1., ((bx - ax) ** 2 + (by - ay) ** 2) ** .5); u, v = (bx - ax) / d * w / 2, (by - ay) / d * w / 2
            p.d.polygon([(ax - u - v, ay - v + u), (ax - u + v, ay - v - u), (bx + u + v, by + v - u), (bx + u - v, by + v + u)], fill=fill)
def c_title(name='КОНЕЧНАЯ'):
    p = Pic(4); tunnel(p, 480, 470, 66, 9, True, 230); p.glow(480, 470, 300, 190); p.fig('man_hero', 480, 800, 380, flat=0, edge=235); p.fig('prop_lamp', 590, 800, 0) if False else None
    p.shade([(0, 0), (N, 0), (N, 210), (0, 210)], .35, 40)
    if name == '终点站':
        for w, c in ((46, 0), (17, 255)): strokes(p, 178, 40, 1.7, w, c)
        return p
    for y, s, t in ((128, 146, name),):
        f = ImageFont.truetype(BLACK, s)
        while f.getlength(t) > 860: s -= 2; f = ImageFont.truetype(BLACK, s)
        p.d.text((N / 2, y), t, fill=0, font=f, anchor='mm', stroke_width=16); p.d.text((N / 2, y), t, fill=255, font=f, anchor='mm')
    return p
PICS = {'c_news': c_news, 'c_siren': c_siren, 'c_street': c_street, 'c_gate1': lambda: c_gate(150, 1), 'c_gate2': lambda: c_gate(34, 2), 'c_gate3': lambda: c_gate(0, 3), 'c_weeks': c_weeks, 'c_sky': c_sky, 'c_radio': c_radio, 'c_rubble': c_rubble, 'c_city': c_city, 'c_library': c_library,
        'c_ride': c_ride, 'c_end_line': c_end_line, 'c_end_home': c_end_home, 'c_end_quiet': c_end_quiet, 'c_dead': c_dead, 'c_title': c_title, 'c_title_zh': lambda: c_title('终点站'), 'c_title_en': lambda: c_title('LAST STATION'), 'dog': c_dog}


# ---- the base: seven rooms in parallel projection ----
def faces():  # strips 480 x 208: a portrait on the left, white on the right for the name
    _, F, _ = actors.build(); out = {}
    for k, v in F.items():
        s = np.zeros((208, 480), bool); s[:, :192] = v; s[:, 192:196] = True; out[k] = s
    return out
def _pic(n): return n, PICS[n]().ink()
def build():
    actors.solid(); f = ROOT / 'build/art' / ('comics-' + hashlib.sha256(b''.join(actors.atlas.fingerprint(k).encode() for k in ('cast','props','patrol','loot','beasts')) + b''.join((ROOT / 'art' / n).read_bytes() for n in ('comics.py', 'people.py', 'models.py', 'press.py', 'beasts.py', 'actors.py', 'blocks.py', 'textures.py'))).hexdigest()[:12] + '.npz')
    if f.exists(): z = np.load(f); out = {k: z[k] for k in z.files}
    else:
        for old in f.parent.glob('comics-*.npz'): old.unlink()
        with mp.Pool(min(8, max(1, mp.cpu_count() - 2))) as pool: out = dict(pool.map(_pic, PICS, 1))
        np.savez_compressed(f, **out)
    for k, a in faces().items(): out['face_' + k] = a
    return out


if __name__ == '__main__':
    import time; t = time.time(); out = build(); print(len(out), round(time.time() - t, 1), 's'); big = [k for k in out if len(out[k]) == 480]
    for part, names in (('1', big[:12]), ('2', big[12:])):
        w = Image.new('L', (490 * 6, 490 * 2), 128)
        for i, k in enumerate(names): w.paste(Image.fromarray(np.where(out[k], 0, 255).astype('uint8')), (i % 6 * 490, i // 6 * 490))
        w.save(ROOT / f'build/comics{part}.png')
