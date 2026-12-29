"""From light to ink: scaling, two colours, outlines; and the dog, which is drawn, not modelled."""
import io, math, pathlib, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'art'))
import press


def blur(a, r):
    for _ in range(2):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], mode='edge'), axis=ax, dtype='float64')
            n = a.shape[ax]; a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(c, range(n), ax)) / (2 * r + 1)
    return a


def sym(pts): return pts + [(1000 - x, y) for x, y in reversed(pts)]


def shaggy(r, pts, step, out):
    """An outline broken into tufts of fur."""
    res = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step)); nx, ny = (y1 - y0), -(x1 - x0); k = math.hypot(nx, ny) or 1
        for i in range(n):
            t = i / n; x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; e = out * r.uniform(.4, 1.3)
            res += [(x, y), (x + (x1 - x0) / n * .8 + nx / k * e, y + (y1 - y0) / n * .8 + ny / k * e + e * .5)]
    return res


def dog(bite, lamp=1.):
    """The dog from the front, 1000 x 1000: shoulders above the lowered head. Returns light and a mask."""
    r = random.Random(17); im = Image.new('L', (1000, 1000), 0); a = Image.new('L', (1000, 1000), 0); d, m = ImageDraw.Draw(im), ImageDraw.Draw(a)
    def part(pts, v, step=26, out=15):
        q = shaggy(r, pts, step, out) if out else pts; d.polygon(q, fill=v); m.polygon(q, fill=255)
    def strokes(n, box, flow, lo, hi, inside, w=4):
        for _ in range(n):
            x, y = r.uniform(box[0], box[2]), r.uniform(box[1], box[3])
            if not inside(x, y): continue
            f = flow(x, y) + r.uniform(-.35, .35); l = r.uniform(18, 46); d.line((x, y, x + math.cos(f) * l, y + math.sin(f) * l), fill=int(r.uniform(lo, hi)), width=w)
    hind = [(560, 560), (640, 600), (655, 760), (618, 880), (640, 935), (560, 935), (570, 860), (590, 760), (545, 660)]
    for q in (hind, [(1000 - x, y) for x, y in reversed(hind)]): part(q, 26, 24, 8)
    part(sym([(500, 196), (580, 204), (668, 250), (742, 350), (768, 470), (760, 600), (742, 700), (752, 830), (778, 930), (786, 972), (640, 972), (648, 920), (640, 800), (628, 690), (590, 640), (500, 690)]), 22, 24, 17)
    body = np.asarray(a) > 0
    ins = lambda x, y: 0 <= x < 1000 and 0 <= y < 1000 and body[int(y), int(x)]
    strokes(900, (200, 190, 800, 700), lambda x, y: math.pi / 2 + (500 - x) * -.0016, 40, 95, ins)
    strokes(520, (225, 260, 775, 640), lambda x, y: math.pi / 2 + (500 - x) * -.002, 100, 190, lambda x, y: ins(x, y) and 120 < abs(x - 500) < 250 and r.random() < .75)
    strokes(240, (225, 640, 775, 950), lambda x, y: math.pi / 2, 90, 200, lambda x, y: ins(x, y) and 165 < abs(x - 500) < 235)
    for s in (-1, 1):
        for k in range(4): d.polygon([(500 + s * (165 + k * 34), 958), (500 + s * (177 + k * 34), 985), (500 + s * (189 + k * 34), 958)], fill=235); m.polygon([(500 + s * (165 + k * 34), 958), (500 + s * (177 + k * 34), 985), (500 + s * (189 + k * 34), 958)], fill=255)
    dy = 26 if bite else 0; J = 78 if bite else 26
    def h(pts): return [(x, y + dy) for x, y in pts]
    ear = h([(560, 322), (668, 222), (690, 236), (682, 330), (628, 398)])
    for q in (ear, [(1000 - x, y) for x, y in reversed(ear)]): part(q, 18, 22, 6)
    inner = h([(612, 330), (664, 256), (660, 330), (628, 370)])
    for q in (inner, [(1000 - x, y) for x, y in inner]): d.polygon(q, fill=105)
    part(sym(h([(500, 286), (570, 300), (622, 352), (648, 430), (640, 505), (590, 560), (560, 640 + J), (500, 668 + J)])), 30, 22, 13)
    head = np.asarray(a) > 0
    strokes(520, (350, 290 + dy, 650, 500 + dy), lambda x, y: math.atan2(y - 520 - dy, (x - 500) * 1.6 + .01), 90, 215, lambda x, y: abs(x - 500) < 140 - max(0, 350 + dy - y) * .8, 4)
    d.polygon(sym(h([(500, 330), (524, 380), (540, 450), (566, 500), (572, 552), (500, 540)])), fill=158)                 # the bridge of the nose
    strokes(170, (440, 340 + dy, 560, 540 + dy), lambda x, y: -math.pi / 2 + (x - 500) * .01, 60, 240, lambda x, y: abs(x - 500) < 50, 3)
    for s in (-1, 1):                                                                                             # brows, eyes, wrinkles of the snarl
        X = lambda x: 500 + s * x
        d.polygon([(X(22), 424 + dy), (X(112), 356 + dy), (X(122), 392 + dy), (X(52), 446 + dy)], fill=0)
        d.polygon([(X(40), 437 + dy), (X(104), 394 + dy), (X(98), 424 + dy), (X(60), 446 + dy)], fill=255)
        d.ellipse((X(74) - 6, 414 + dy, X(74) + 6, 434 + dy), fill=0)
        for k in range(3): d.line([(X(12 + k * 4), 462 + k * 17 + dy), (X(44 + k * 6), 452 + k * 18 + dy), (X(64 + k * 3), 470 + k * 18 + dy)], fill=10, width=6)
    d.polygon(sym(h([(500, 556), (574, 540), (596, 574), (572, 610 + J), (540, 640 + J), (500, 646 + J)])), fill=0)             # the mouth
    d.polygon(sym(h([(500, 508), (528, 502), (540, 520), (520, 548), (500, 556)])), fill=0); d.line(h([(478, 512), (522, 512)]), fill=190, width=5)
    d.line(h([(420, 548), (450, 552), (500, 566), (550, 552), (580, 548)]), fill=120, width=9)
    for s in (-1, 1):
        X = lambda x: 500 + s * x
        for x, w, l in ((8, 7, 24), (24, 7, 26), (46, 12, 62 + J * .35), (66, 8, 28), (80, 7, 22)):
            y = 562 - x * .12 + dy; d.polygon([(X(x - w), y), (X(x + w), y), (X(x), y + l)], fill=255)
        for x, w, l in ((8, 6, 18), (22, 7, 20), (38, 10, 44 + J * .25), (54, 6, 18)):
            y = 640 + J - x * .55 + dy; d.polygon([(X(x - w), y), (X(x + w), y - 5), (X(x), y - l)], fill=250)
        d.line([(X(0), 652 + J + dy), (X(40), 640 + J + dy), (X(66), 600 + J * .8 + dy)], fill=150, width=8)
    if bite: d.ellipse((474, 636 + dy, 526, 700 + dy), fill=120)
    lum = np.asarray(im, float) / 255 * lamp; return lum, np.asarray(a) > 0


def scaled(lum, a, size):
    f = lambda q: np.asarray(Image.fromarray((q * 255).astype('uint8')).resize((size, size), Image.LANCZOS), float) / 255
    return f(np.clip(lum, 0, 1)), f(a) >= .5


def cut(lum, a, halo=2, kind='thing', line=False):
    """Two colours and a mask, with a light outline so that the shape reads against a black corridor."""
    n = a.shape[0]; g = np.clip(lum, 0, 1.2) ** .72; g = np.clip(g + .9 * (g - blur(g, 4)), 0, 1)
    ink = press.ink(g, kind, k=.95)
    if line: ink |= edge(a)
    big = a.copy()
    for _ in range(halo):
        m = big.copy(); m[1:] |= big[:-1]; m[:-1] |= big[1:]; m[:, 1:] |= big[:, :-1]; m[:, :-1] |= big[:, 1:]; big = m
    return np.where(a, ink, False) & big, big


def edge(a):  # the outline of a mask, one dot inside
    m = a.copy(); m[1:-1, 1:-1] &= ~(a[:-2, 1:-1] & a[2:, 1:-1] & a[1:-1, :-2] & a[1:-1, 2:]); return m & a


def trim(ink, a):
    ys, xs = np.nonzero(a); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    return ink[y0:y1, x0:x1], a[y0:y1, x0:x1], x0, y0


