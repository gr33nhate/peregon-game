"""The dog and the rats: drawn with the same pen as the people. 560 x 560, the paws stand at 535.
    python art/beasts.py    build/beasts.png to look at"""
import math, pathlib, random, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from people import Sheet, P, smooth, oval
from sprites import shaggy
N = 560


class Pen:
    def __init__(self, seed): self.s = Sheet(N, N, 1.); self.r = random.Random(seed); self.at = (0, 0, 1., 1)
    def p(self, *q): x0, y0, k, f = self.at; return [(x0 + x * k * f, y0 + y * k) for x, y in P(*q)]
    def body(self, q, tone, r=16, dark=.7, fur=0, soft=True, out=2.6):
        z = smooth(self.p(*q)) if soft else self.p(*q)
        if fur: z = shaggy(self.r, z[::2], 9 * self.at[2], fur * self.at[2] * -self.at[3])
        m = self.s.fill(z, tone); self.s.round(m, r * self.at[2], dark); self.s.line(z + z[:1], out, out, 0.); return m
    def leg(self, q, w0, w1, tone, mid=None, dark=.7):
        z = smooth(self.p(*q), True, 6); k = self.at[2]; self.s.line(z, w0 * k + 5, w1 * k + 5, 0., None if mid is None else mid * k + 5); m = self.s.line(z, w0 * k, w1 * k, tone, None if mid is None else mid * k); self.s.pat[m] = 0; self.s.round(m, 8 * k, dark); return m
    def line(self, *q, w=2., a=.6, tone=0., inside=None): self.s.line(smooth(self.p(*q), True), a, a, tone, w, inside)
    def hair(self, m, n, flow, tone=0., l=(8, 20), w=1.6, where=None):  # short strokes that lie with the fur
        ys, xs = np.nonzero(m[::4, ::4])
        for _ in range(n):
            i = self.r.randrange(len(xs)); x, y = float(xs[i]), float(ys[i])
            if where and not where(x, y): continue
            a = flow(x, y) + self.r.uniform(-.3, .3); e = self.r.uniform(*l); self.s.line([(x, y), (x + math.cos(a) * e, y + math.sin(a) * e)], w, .5, tone, None, m)
    def done(self): l, a, sh, _ = self.s.done(); return l * (1 - sh), a


def dog(bite=False):
    """A thin stray: tall ears, a long muzzle, ribs, long legs, the tail low."""
    d = Pen(5); T = .5; J = 1. if bite else .35
    d.leg((436, 262, 492, 300, 516, 372, 540, 410), 15, 3, .3, 13)                                                   # the tail
    for q, t in (((452, 300, 470, 390, 500, 440, 478, 522), .2),): d.leg(q, 46, 15, t, 22); d.body((462, 516, 480, 512, 492, 524, 490, 535, 456, 535, 450, 526), t, 5)
    d.leg((222, 340, 196, 410, 206, 462, 186, 522), 34, 15, .24, 21); d.body((168, 518, 184, 511, 198, 521, 198, 535, 160, 535, 158, 526), .24, 5)   # the far fore leg
    m = d.body((236, 214, 300, 196, 380, 214, 440, 236, 470, 290, 452, 340, 408, 352, 352, 344, 312, 372, 262, 398, 218, 378, 200, 320, 206, 258), T, 30, .75, 9)
    d.hair(m, 420, lambda x, y: .25 + (y - 280) * .004, l=(9, 22)); d.hair(m, 60, lambda x, y: .2, 1., (8, 16), 1.6, lambda x, y: y < 250)
    for i in range(6): x = 292 + i * 21; d.line(x, 262 + i * 3, x + 13, 296, x + 4, 336 - i * 3, w=3.4, inside=m); d.line(x + 6, 266 + i * 3, x + 19, 298, x + 10, 332 - i * 3, w=2.2, tone=1., inside=m)
    m = d.body((396, 250, 446, 250, 470, 300, 452, 360, 416, 402, 392, 392, 384, 330), T, 18, .7, 5); d.hair(m, 130, lambda x, y: 1.5)       # the near haunch and leg
    d.leg((416, 384, 408, 410, 440, 452, 420, 522), 30, 15, T, 18); d.body((398, 516, 418, 510, 434, 522, 432, 535, 390, 535, 386, 526), T, 5)
    m = d.body((226, 268, 272, 262, 296, 320, 286, 384, 262, 412, 238, 396, 220, 340), T, 18, .7, 5); d.hair(m, 130, lambda x, y: 1.6)     # the near shoulder and leg
    d.leg((262, 390, 266, 430, 258, 470, 246, 522), 32, 17, T, 22); d.body((224, 517, 244, 510, 260, 521, 260, 535, 216, 535, 212, 526), T, 5)
    for x in (222, 234, 246, 396, 408, 420, 166, 177, 188): d.line(x, 526, x - 2, 534, w=2.2)
    m = d.body((150, 190, 200, 140, 268, 176, 306, 212, 292, 270, 250, 330, 212, 350, 182, 316, 160, 260), .42, 22, .7, 13)               # the neck, its hair on end
    d.hair(m, 260, lambda x, y: 1.0 + (x - 200) * .004, l=(10, 26)); d.hair(m, 50, lambda x, y: 1.1, 1., (10, 20), 1.6)
    def ear(q, i): d.body(q, .3, 7, .6, 3); d.body(i, .85, 6, .8, 0, True, 1.2)
    ear((196, 128, 214, 66, 232, 34, 246, 78, 242, 138, 220, 152), (212, 126, 222, 80, 231, 60, 236, 92, 231, 130)); ear((120, 124, 116, 66, 122, 30, 146, 64, 164, 116, 140, 138), (130, 116, 127, 76, 128, 56, 142, 78, 150, 114))
    # the lower jaw hangs behind the teeth
    y = 26 * J; d.body((140, 214, 176, 218, 186, 232, 158, 250 + y * 2, 118, 262 + y * 2.4, 96, 256 + y * 2.4, 98, 240 + y * 1.6, 120, 226 + y), .38, 7, .6)
    d.body((104, 220, 172, 210, 180, 226, 150, 240 + y * 1.6, 112, 252 + y * 2.1, 102, 244 + y * 1.8), 0., 3, 0, 0, True, 0.)
    if bite: d.body((114, 262, 140, 250, 158, 246, 148, 268, 124, 288), .7, 5, .6, 0, True, 1.4)
    for x, l in ((108, 15), (117, 9), (127, 9), (137, 8), (147, 7)): b = 252 + y * 2.0 - (x - 104) * (.18 + .5 * J * .9); d.body((x - 4.5, b, x + 4.5, b, x + .5, b - l), 1., 1, 0, 0, False, 1.2)
    m = d.body((128, 124, 168, 106, 212, 122, 236, 160, 232, 200, 200, 226, 160, 224, 128, 228, 92, 236, 72, 228, 66, 210, 78, 196, 106, 176, 114, 146), .66, 17, .62, 3)      # the skull and the long muzzle
    d.hair(m, 150, lambda x, y: .5 + (x - 140) * .008, l=(7, 17), where=lambda x, y: x > 128 or y < 180); d.s.shade(d.p(150, 206, 236, 176, 236, 226, 160, 230), .5, 7, m)
    d.line(130, 128, 124, 156, 104, 184, 82, 200, w=2.2, inside=m); d.line(150, 122, 146, 150, 126, 176, w=2., inside=m)
    d.body((60, 208, 66, 197, 82, 194, 92, 203, 84, 214, 68, 217), 0., 2, 0, 0, True, 2.); d.line(70, 201, 80, 199, w=2.4, tone=1.)                                       # the nose
    for i in range(4): d.line(98 + i * 9, 190 - i * 5, 106 + i * 9, 197 - i * 5, 108 + i * 9, 208 - i * 4, w=2.2, inside=m)                                              # the snarl
    d.line(76, 228, 104, 231, 132, 222, 168, 219, 186, 206, w=4.6, a=2.)
    for x, l in ((79, 10), (88, 26 + 8 * J), (99, 10), (109, 11), (120, 12), (132, 11), (143, 10), (154, 8)): b = 229 - max(0, x - 100) * .12; d.body((x - 5 - (l > 20) * 1.5, b - 3, x + 5 + (l > 20) * 1.5, b - 3, x + 1, b + l), 1., 1, 0, 0, False, 1.2)
    for q, e in (((158, 166, 172, 156, 194, 148, 188, 162, 172, 169), (174, 160)), ((106, 154, 118, 156, 130, 166, 122, 170, 112, 166), (118, 162))): d.body(q, 1., 2, 0, 0, True, 2.8); d.s.fill(oval(e[0], e[1], 2.6, 4.4, 12), 0., 0)
    d.line(144, 172, 164, 152, 202, 138, w=11., a=3.); d.line(138, 170, 126, 154, 102, 144, w=9., a=2.5); d.line(198, 198, 184, 188, 190, 206, w=2., inside=m)
    return d.done()


def rats(attack=False):
    """Three of them; the middle one is up on its hind legs."""
    d = Pen(9)
    def rat(x, y, k, f, up=False, open_=False):
        d.at = (x, y, k, f); d.leg((96, -34, 150, -22, 180, -44, 232, -24) if not up else (60, -12, 110, -4, 150, -20, 196, -8), 11, 2.5, .8, 8, .4)
        for i in range(8): u = 104 + i * 13; d.line(u, -36 + (i > 3) * -3, u + 2, -24, w=1.2) if not up else None
        if up:
            d.body((22, -10, 54, -14, 62, -4, 58, 0, 14, 0), .75, 3); m = d.body((-22, -176, 14, -186, 40, -140, 62, -84, 66, -30, 40, -4, 4, -6, -16, -48, -26, -110), .42, 18, .72, 7); d.hair(m, 190, lambda a, b: 1.4 - .3 * f)
            for q in ((-18, -128, -46, -118, -58, -136), (4, -112, -26, -92, -44, -104)): d.leg(q, 13, 6, .55, 9); d.line(q[4], q[5], q[4] - 9, q[5] - 4, w=3., tone=0.); d.line(q[4], q[5], q[4] - 9, q[5] + 4, w=3.)
            hx, hy = -6, -196
        else:
            d.body((52, -12, 86, -14, 96, -4, 92, 0, 40, 0), .75, 3); d.body((-54, -10, -34, -14, -28, -4, -32, 0, -62, 0), .75, 3)
            m = d.body((-52, -72, -14, -98, 40, -112, 88, -88, 108, -46, 92, -14, 40, -8, -20, -12, -56, -30), .42, 18, .72, 7); d.hair(m, 220, lambda a, b: (.35 if f > 0 else math.pi - .35)); d.line(44, -70, 28, -40, 44, -14, w=2.6, inside=m); hx, hy = -62, -58
        o = d.at; d.at = (x + hx * k * f, y + hy * k, k, f); d.body((18, -34, 34, -46, 44, -28, 34, -12, 18, -16), .85, 5, .6)                                # the far ear
        g = 12 if open_ else 3; d.body((-8, 8, -36, 14 + g, -58, 14 + g, -50, 20 + g, -20, 24 + g, 6, 18), .5, 4, .6) if open_ else None
        if open_: d.body((-52, 6, -10, 4, -12, 16, -48, 20), 0., 1, 0, 0, True, 0)
        m = d.body((-76, 2, -62, -8, -34, -22, 0, -32, 30, -20, 36, 6, 14, 22, -22, 18, -56, 12, -74, 10), .5, 10, .65, 3); d.hair(m, 60, lambda a, b: (.3 if f > 0 else math.pi - .3), l=(5, 11), w=1.3)
        d.body((6, -30, 0, -52, 18, -60, 34, -44, 30, -22), .92, 6, .55); d.body((12, -32, 9, -46, 19, -51, 27, -40, 23, -28), .6, 4, .7, 0, True, 1.2)
        d.s.fill(d_oval(d, -76, 4, 6, 5), 0.); d.s.fill(d_oval(d, -22, -10, 8, 8), 1.); d.s.fill(d_oval(d, -23, -10, 5.6, 5.6), 0.); d.s.fill(d_oval(d, -25, -13, 1.8, 1.8), 1.)
        d.body((-68, 11, -57, 12, -61, 30 + g * .5), 1., 1, 0, 0, False, 1.4)
        for q in (-6, 2, 9): d.line(-60, 4 + q * .3, -84, q + 2, -104, q * 1.7 + 4, w=1.2, a=.6)
        d.at = o
    rat(286, 430, .92, 1, True, True); rat(420, 486, 1.05, 1, attack, True); rat(150, 520, 1.18, -1, attack, True)
    return d.done()
def d_oval(d, x, y, rx, ry): x0, y0, k, f = d.at; return oval(x0 + x * k * f, y0 + y * k, rx * k, ry * k, 14)


if __name__ == '__main__':
    from sprites import cut, scaled
    import press
    im = Image.new('L', (4 * 300, 470), 128); fs = [dog(), dog(True), rats(), rats(True)]
    for q, (l, a) in enumerate(fs):
        for n, x, y in ((290, 0, 0), (110, 0, 310), (72, 120, 330)): i, m = cut(*scaled(l, a, n), 2); im.paste(Image.fromarray(np.where(i, 0, 255).astype('uint8')), (q * 300 + x, y), Image.fromarray((m * 255).astype('uint8')))
    im.save(pathlib.Path(__file__).resolve().parent.parent / 'build/beasts.png')
