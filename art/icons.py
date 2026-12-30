"""Small pictures of things for the inventory and the store, drawn with the same pen: 64 x 64, and half of it for the numbers of the base.
    python art/icons.py    build/icons.png to look at"""
import math, pathlib, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import press
from people import Sheet, P, smooth, oval
# the order is known to src/view.lua too
NAMES = ['food', 'water', 'bandage', 'medkit', 'meds', 'parts', 'elec', 'rag', 'token', 'tea', 'a9', 'a12', 'a7', 'filter', 'pick', 'book', 'mask', 'key', 'coil', 'serum', 'orders', 'seeds', 'tape', 'toy', 'mood', 'people', 'jobs', 'hp', 'nerve', 'knife', 'gun', 'letter']


class I:
    def __init__(self): self.s = Sheet(64, 64, 1.)
    def f(self, q, tone=.9, r=5, dark=.5, soft=False, out=2.2):
        z = smooth(P(*q) if not isinstance(q[0], tuple) else q) if soft else (P(*q) if not isinstance(q[0], tuple) else q); m = self.s.fill(z, tone)
        if dark: self.s.round(m, r, dark)
        if out: self.s.line(z + z[:1], out, out, 0.)
        return m
    def box(self, x0, y0, x1, y1, tone=.9, **k): return self.f((x0, y0, x1, y0, x1, y1, x0, y1), tone, **k)
    def o(self, x, y, rx, ry=None, tone=.9, **k): return self.f(oval(x, y, rx, ry), tone, **k)
    def l(self, *q, w=2., tone=0., soft=False): z = smooth(P(*q), True) if soft else P(*q); self.s.line(z, w, w, tone)
    def dark(self, q, v, soft=3, inside=None): self.s.shade(P(*q), v, soft, inside)
    def done(self): l, a, sh, _ = self.s.done(); l = np.where(a, l * (1 - sh), 1.); return press.ink(np.clip(l, 0, 1), 'thing', k=1.15) & a


def draw(k):
    i = I(); f, box, o, l, dark = i.f, i.box, i.o, i.l, i.dark
    if k == 'food': m = box(14, 18, 50, 54, .85); dark((38, 16, 52, 16, 52, 56, 38, 56), .65, 5, m); o(32, 54, 18, 5, .5, out=2.2); box(15.2, 18, 48.8, 53, .85, out=0, dark=0) if 0 else None; o(32, 17, 18, 6, .97, dark=0); o(32, 17, 13, 3.6, .8, dark=0, out=1.4); box(14, 28, 50, 44, 1., dark=.25, r=3); l(20, 36, 30, 31, 40, 34, 45, 38, w=0) if 0 else None; f((20, 36, 27, 31, 38, 33, 44, 30, 44, 42, 38, 39, 27, 41), 0., dark=0, out=0); o(25, 35, 1.2, 1.2, 1., out=0, dark=0)
    elif k == 'water': f((26, 6, 38, 6, 38, 12, 26, 12), .3); m = f((27, 12, 37, 12, 38, 20, 47, 27, 47, 56, 43, 60, 21, 60, 17, 56, 17, 27, 26, 20), .97, 6, .55); dark((17, 38, 47, 34, 47, 60, 17, 60), .55, 2, m); l(18, 37, 26, 39, 36, 35, 46, 37, w=1.8, soft=True); l(22, 30, 22, 52, w=2.6, tone=1.)
    elif k == 'bandage': m = box(10, 26, 40, 52, .97, r=5); [l(11, 31 + j * 5, 39, 31 + j * 5 - 1, w=1.1) for j in range(4)]; o(40, 39, 9, 13, 1., r=4, dark=.3); o(40, 39, 4, 6, .1, dark=0, out=1.4); f((14, 26, 38, 26, 56, 16, 58, 10, 34, 14), 1., 4, .3); l(24, 21, 48, 13, w=1.1)
    elif k == 'medkit': f((22, 18, 24, 10, 40, 10, 42, 18, 38, 18, 37, 14, 27, 14, 26, 18), .2, dark=0); m = box(8, 18, 56, 54, .98, r=6, dark=.35); dark((8, 46, 56, 40, 56, 54, 8, 54), .4, 4, m); f((28, 24, 36, 24, 36, 32, 44, 32, 44, 40, 36, 40, 36, 48, 28, 48, 28, 40, 20, 40, 20, 32, 28, 32), 0., dark=0, out=0)
    elif k == 'meds': box(20, 8, 44, 18, .3, r=3); m = box(17, 18, 47, 58, .8); dark((38, 18, 47, 18, 47, 58, 38, 58), .6, 4, m); box(17, 28, 47, 48, 1., dark=.2, r=3); f((29.5, 31, 34.5, 31, 34.5, 35.5, 39, 35.5, 39, 40.5, 34.5, 40.5, 34.5, 45, 29.5, 45, 29.5, 40.5, 25, 40.5, 25, 35.5, 29.5, 35.5), 0., dark=0, out=0)
    elif k == 'parts':
        def gear(x, y, r, n, tone): q = [(x + math.cos(a) * rr, y + math.sin(a) * rr) for j in range(n) for a, rr in ((j * 6.283 / n - .17 * 8 / n, r), (j * 6.283 / n + .17 * 8 / n, r), (j * 6.283 / n + .3 * 8 / n, r * .78), ((j + 1) * 6.283 / n - .3 * 8 / n, r * .78))]; f(q, tone, 5, .55); o(x, y, r * .32, None, .05, dark=0)
        gear(25, 28, 22, 9, .85); gear(47, 47, 14, 8, .6)
    elif k == 'elec':
        for j in range(4): [box(x0, 16 + j * 10, x1, 20 + j * 10, .95, dark=0, out=1.4) for x0, x1 in ((6, 16), (48, 58))]
        m = box(14, 9, 50, 56, .22, r=5, dark=.5); o(21, 16, 3, 3, 1., dark=0, out=0); box(24, 24, 42, 42, .8, r=4, dark=.4); l(28, 36, 32, 28, 34, 38, 38, 30, w=1.6)
    elif k == 'rag': f((8, 40, 14, 28, 26, 26, 34, 34, 44, 38, 50, 50, 40, 58, 24, 54, 12, 56), .85, 7, .6, True); l(16, 48, 24, 36, 32, 46, w=1.8, soft=True); l(28, 52, 36, 42, 44, 48, w=1.6, soft=True); f((38, 10, 50, 10, 52, 18, 52, 40, 36, 40, 36, 18), .4, 5, .5); f((42, 2, 46, 2, 48, 10, 40, 10), .9, dark=0); box(36, 22, 52, 32, 1., dark=0, out=1.4)
    elif k == 'token': [o(26, 52 - j * 7, 19, 7, .8, r=4, dark=.45) for j in range(4)]; o(41, 24, 17, 17, .9, r=6, dark=.45); f((33, 32, 33, 17, 41, 26, 49, 17, 49, 32, 45, 32, 45, 26, 41, 31, 37, 26, 37, 32), 0., dark=0, out=0)
    elif k == 'tea': f((40, 26, 54, 24, 58, 34, 52, 44, 40, 44, 41, 39, 49, 38, 52, 33, 49, 30, 41, 31), .8, dark=0); m = f((12, 22, 44, 22, 42, 50, 36, 56, 20, 56, 14, 50), .95, 7, .6); o(28, 22, 16, 5, .2, dark=0); [l(20 + j * 8, 14, 17 + j * 8, 9, 23 + j * 8, 5, 20 + j * 8, 1, w=2., soft=True) for j in range(3)]; f((22, 30, 34, 30, 34, 40, 22, 40), 1., dark=0, out=1.3); l(28, 23, 28, 30, w=1.2)
    elif k in ('a9', 'a7'):
        long = k == 'a7'
        for x in ((14, 30, 46) if long else (14, 32, 50)):
            w, y0, y1 = (5.5, 26, 59) if long else (7, 32, 58); m = f((x - w, y1, x - w, y0, x + w, y0, x + w, y1), .82, 4, .6); y = y0; f([(x - w * .85, y), *smooth(P(x - w * .85, y - (8 if long else 5), x - w * .4, y - (18 if long else 13), x, y - (24 if long else 17), x + w * .4, y - (18 if long else 13), x + w * .85, y - (8 if long else 5)), True, 5), (x + w * .85, y)], .45, 4, .6); l(x - w, y1 - 4, x + w, y1 - 4, w=1.6)
    elif k == 'a12':
        for x, y in ((18, 0), (42, 5)): m = box(x - 10, 6 + y, x + 10, 44 + y, .3, r=6); l(x - 5, 9 + y, x - 5, 40 + y, w=2.2, tone=1.); o(x, 7 + y, 10, 3, .6, dark=0, out=1.8); box(x - 11, 40 + y, x + 11, 56 + y, .92, r=5)
    elif k == 'filter': f((22, 8, 42, 8, 42, 18, 22, 18), .5, 4); m = box(10, 18, 54, 50, .8, r=7); [l(11, 24 + j * 6, 53, 24 + j * 6, w=1.6) for j in range(5)]; o(32, 50, 22, 7, .9, dark=0); [o(22 + j * 7, 50 + (j % 2) * 2 - 1, 1.6, 1.4, 0., dark=0, out=0) for j in range(4)]
    elif k == 'pick': o(17, 46, 12, 12, .8, r=4); o(17, 46, 7, 7, 1., dark=0, out=1.6); [(l(24, 38, x, y, w=5.4), l(24, 38, x, y, w=1.8, tone=1.)) for x, y in ((54, 6), (58, 20))]; l(54, 6, 60, 10, w=3.4); l(58, 20, 56, 27, w=3.4)
    elif k == 'book': f((12, 10, 46, 6, 54, 12, 54, 54, 20, 60, 12, 54), .3, 7, .5); f((20, 57, 53, 51, 53, 47, 20, 53), 1., dark=0, out=1.4); l(20, 55, 52, 49.4, w=.8); l(19, 16, 19, 54, w=1.8, tone=1.); box(27, 18, 45, 28, 1., dark=0, out=0); l(30, 23, 42, 22, w=1.8)
    elif k == 'mask': f((14, 14, 32, 6, 50, 14, 54, 32, 44, 48, 20, 48, 10, 32), .5, 8, .55, True); [o(x, 25, 8.5, 9.5, 1., r=3, dark=.3) for x in (22, 42)]; [dark((x - 2, 22, x + 7, 22, x + 7, 34, x - 2, 34), .5, 2) for x in (22, 42)]; o(32, 48, 11, 11, .85, r=4); [o(32 + math.cos(a) * 5.5, 48 + math.sin(a) * 5.5, 1.4, 1.4, 0., dark=0, out=0) for a in np.linspace(0, 5.2, 6)]
    elif k == 'key': o(19, 20, 14, 14, .9, r=4); o(19, 20, 6.5, 6.5, .1, dark=0, out=1.6); f((27, 32, 33, 26, 57, 50, 52, 56, 48, 52, 44, 56, 39, 51, 42, 47), .85, 3)
    elif k == 'coil': box(12, 8, 52, 16, .5, r=3); box(12, 48, 52, 56, .5, r=3); box(17, 16, 47, 48, .7, r=8); [l(17, 19 + j * 4.5, 47, 17 + j * 4.5, w=1.7) for j in range(7)]; l(47, 44, 58, 40, 60, 30, w=2.2, soft=True)
    elif k == 'serum': f((26, 4, 38, 4, 38, 12, 26, 12), .2, dark=0); m = f((27, 12, 37, 12, 37, 26, 50, 52, 46, 59, 18, 59, 14, 52, 27, 26), .98, 5, .4); dark((19, 42, 45, 42, 52, 60, 12, 60), .7, 1.5, m); l(20, 42, 44, 42, w=1.8); [o(x, y, 2.2, 2.2, 1., dark=0, out=1.) for x, y in ((27, 50), (36, 53), (33, 46))]
    elif k == 'orders': f((12, 6, 44, 6, 54, 16, 54, 58, 12, 58), 1., 6, .25); f((44, 6, 44, 16, 54, 16), .5, dark=0, out=1.6); [l(18, 20 + j * 7, 47 - (j % 3) * 5, 20 + j * 7, w=2.) for j in range(3)]; o(40, 47, 8, 8, .2, dark=0); f([(40 + math.cos(a) * r, 47 + math.sin(a) * r) for j in range(5) for a, r in ((j * 1.2566 - 1.57, 5.6), (j * 1.2566 - .94, 2.3))], 1., dark=0, out=0)
    elif k == 'seeds': m = f((14, 12, 50, 12, 52, 58, 12, 58), .95, 7, .4); f((14, 12, 18, 6, 46, 6, 50, 12), .4, dark=0); l(32, 50, 32, 32, w=2.6); f((32, 38, 22, 36, 17, 26, 28, 26, 32, 34), .3, dark=0, soft=False, out=1.4); f((32, 34, 42, 32, 47, 22, 36, 22, 32, 30), .3, dark=0, out=1.4); l(20, 51, 44, 51, w=2.)
    elif k == 'tape': box(5, 14, 59, 52, .3, r=6); box(11, 19, 53, 38, 1., dark=0, out=1.6); [(o(x, 29, 6, 6, .15, dark=0, out=0), o(x, 29, 2.2, 2.2, 1., dark=0, out=0)) for x in (21, 43)]; box(27, 25, 37, 33, .4, dark=0, out=1.); f((18, 52, 21, 43, 43, 43, 46, 52), .8, dark=0)
    elif k == 'toy': box(6, 20, 50, 46, .85, r=6); box(4, 14, 52, 21, .3, r=3); [box(10 + j * 13, 25, 19 + j * 13, 35, .1, dark=0, out=1.4) for j in range(3)]; [o(x, 48, 6, 6, .4, r=2) for x in (16, 40)]; l(50, 34, 57, 34, w=3.); o(59, 29, 4, 5, .9, dark=0); o(59, 40, 4, 5, .9, dark=0); l(28, 14, 22, 5, 34, 5, 28, 14, w=2.)
    elif k == 'mood': f((32, 58, 8, 32, 7, 18, 17, 9, 28, 12, 32, 20, 36, 12, 47, 9, 57, 18, 56, 32), .25, 9, .6); l(15, 20, 21, 15, w=3.4, tone=1.)
    elif k == 'people': f((38, 30, 52, 30, 60, 42, 60, 58, 34, 58), .5, 6); o(45, 21, 9, 10, .9, r=4); f((10, 34, 32, 34, 42, 44, 42, 60, 2, 60, 2, 44), .3, 7); o(21, 21, 11, 12, .97, r=4)
    elif k == 'jobs': [f(q, .85, 4) for q in ((12, 52, 40, 22, 46, 28, 18, 58),)]; f((34, 12, 46, 8, 58, 20, 52, 30, 46, 26, 40, 32, 30, 22), .4, 5)
    elif k == 'hp': f((23, 6, 41, 6, 41, 23, 58, 23, 58, 41, 41, 41, 41, 58, 23, 58, 23, 41, 6, 41, 6, 23, 23, 23), .2, 7, .5)
    elif k == 'nerve': f((38, 2, 12, 36, 28, 36, 22, 62, 52, 24, 34, 24), .95, 6, .5)
    elif k == 'knife': f((8, 6, 14, 6, 44, 38, 38, 44, 10, 18), .97, 4, .4); f((34, 46, 47, 33, 50, 36, 37, 49), .4, dark=0); f((42, 44, 47, 40, 59, 53, 54, 58), .3, 3)
    elif k == 'gun': f((4, 16, 56, 16, 60, 22, 60, 30, 52, 32, 58, 54, 44, 56, 38, 36, 6, 34), .45, 7, .55); l(6, 26, 56, 26, w=1.8); l(36, 36, 30, 44, 40, 45, w=2.4, soft=True); l(12, 20, 44, 20, w=1.4, tone=1.)
    elif k == 'letter': f((6, 14, 58, 14, 58, 52, 6, 52), 1., 6, .3); l(7, 15, 32, 36, 57, 15, w=2.2); l(7, 51, 25, 31, w=1.4); l(57, 51, 39, 31, w=1.4)
    return i


def small(k):  # half the size: thicker lines, fewer lines of shade
    i = draw(k); l, a, sh, _ = i.s.done(); g = np.where(a, l * (1 - sh), 1.); g = np.asarray(Image.fromarray((np.clip(g, 0, 1) * 255).astype('uint8')).resize((32, 32), Image.LANCZOS), float) / 255
    return press.ink(np.clip((g - .5) * 1.5 + .5, 0, 1), 'thing', k=1.3)


def sheet():
    """480 dots wide: 7 things in a row, 5 rows; then the same at half the size, 15 in a row, 3 rows."""
    def rows(pics, n): return np.vstack([np.pad(r, ((0, 0), (0, 480 - r.shape[1]))) for r in (np.hstack(pics[i:i + n]) for i in range(0, len(pics), n))])
    return np.vstack([rows([draw(k).done() for k in NAMES], 7), rows([small(k) for k in NAMES], 15)])


if __name__ == '__main__':
    a = sheet(); Image.fromarray(np.where(a, 0, 255).astype('uint8')).resize((1024, a.shape[0] * 2), Image.NEAREST).save(pathlib.Path(__file__).resolve().parent.parent / 'build/icons.png'); print(a.shape)
