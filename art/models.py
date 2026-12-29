"""The enemies and the weapons as small solid models.
    python art/models.py    build/models.png to look at"""
import ctypes as C, hashlib, math, multiprocessing as mp, pathlib, subprocess, sys
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent


class Shape(C.Structure): _fields_ = [('type', C.c_int), ('op', C.c_int), ('mat', C.c_int), ('k', C.c_float), ('c', C.c_float * 3), ('r', C.c_float * 9), ('s', C.c_float * 3), ('e', C.c_float)]
class Skin(C.Structure): _fields_ = [(k, C.c_float) for k in ('albedo', 'gloss', 'amp', 'freq', 'stretch', 'glow')]
_LIB = None
def lib():
    global _LIB
    if _LIB is None:
        out, src = ROOT / 'build/sculpt.dylib', ROOT / 'art/sculpt.c'
        if not out.exists() or out.stat().st_mtime < src.stat().st_mtime: subprocess.check_call(['clang', '-O3', '-ffast-math', '-march=native', '-shared', '-fPIC', '-Wno-unknown-pragmas', '-o', str(out), str(src), '-lm'])
        _LIB = C.CDLL(str(out))
    return _LIB


def rot(x=0, y=0, z=0):
    x, y, z = (math.radians(a) for a in (x, y, z)); c, s = math.cos, math.sin
    return (np.array([[c(z), -s(z), 0], [s(z), c(z), 0], [0, 0, 1]]) @ np.array([[c(y), 0, s(y)], [0, 1, 0], [-s(y), 0, c(y)]]) @ np.array([[1, 0, 0], [0, c(x), -s(x)], [0, s(x), c(x)]]))
def look(d):  # a rotation that turns the local z axis along d
    z = np.array(d, float); z /= np.linalg.norm(z); a = np.array([0, 1, 0]) if abs(z[1]) < .9 else np.array([1, 0, 0]); x = np.cross(a, z); x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


class Model:
    def __init__(self): self.shapes, self.skins, self.names = [], [], {}; self.R, self.t, self.mirror = np.eye(3), np.zeros(3), False
    def skin(self, name, albedo, gloss=0., amp=0., freq=1., stretch=1., glow=0.): self.names[name] = len(self.skins); self.skins.append(Skin(albedo, gloss, amp, freq, stretch, glow))
    def _p(self, p): return self.R @ np.array(p, float) + self.t
    def _add(self, t, m, k, c, r, s, e, cut): self.shapes.append(Shape(t, int(cut), self.names[m], k, (C.c_float * 3)(*c), (C.c_float * 9)(*np.ravel(r)), (C.c_float * 3)(*s), e))
    def ball(self, c, r, m, k=0., R=None, cut=False):
        r = (r,) * 3 if np.isscalar(r) else r; R = np.eye(3) if R is None else R; self._add(0, m, k, self._p(c), (self.R @ R).T, r, 0, cut)
    def limb(self, a, b, r1, r2, m, k=0., cut=False): self._add(1, m, k, self._p(a), [r2] + [0] * 8, self._p(b), r1, cut)
    def path(self, pts, rs, m, k=0.):
        for (a, b), (r, q) in zip(zip(pts, pts[1:]), zip(rs, rs[1:])): self.limb(a, b, r, q, m, k)
    def box(self, c, half, m, k=0., R=None, e=0., cut=False): R = np.eye(3) if R is None else R; self._add(2, m, k, self._p(c), (self.R @ R).T, half, e, cut)
    def tube(self, a, b, r, m, k=0., e=0., cut=False):
        a, b = np.array(a, float), np.array(b, float); n = np.linalg.norm(b - a); self._add(3, m, k, self._p((a + b) / 2), (self.R @ look(b - a)).T, (r, r, n / 2), e, cut)

    def shoot(self, w, h, cam, at, f=0., zoom=1., far=10., size=1., lamp=(-.4, .5, 0), back=(.6, .7, -.8), up=(0, 1, 0), ss=2, parts=0., pen=1, only=0):
        """light, mask: the lamp stands by the camera, its place is given in the camera's own axes; only: the mask shows nothing but the shapes from this number on"""
        cam, at = np.array(cam, float), np.array(at, float); F = at - cam; F /= np.linalg.norm(F); R = np.cross(F, up); R /= np.linalg.norm(R); U = np.cross(R, F)
        L = cam + R * lamp[0] + U * lamp[1] - F * lamp[2]; B = R * back[0] + U * back[1] - F * back[2]
        W, H = w * ss, h * ss; lum, dep = np.zeros((H, W), 'float32'), np.zeros((H, W), 'float32'); m, ids = np.zeros((H, W), 'uint8'), np.zeros((H, W), 'int32')
        v = lambda q: (C.c_float * 3)(*q); p = lambda a: a.ctypes.data_as(C.c_void_p); sh = (Shape * len(self.shapes))(*self.shapes); sk = (Skin * len(self.skins))(*self.skins)
        h_ = hashlib.sha256(bytes(sh) + bytes(sk) + repr((w, h, [round(float(q), 5) for q in (*cam, *at, *lamp, *back, *up, f, zoom, far, size, parts)], ss, pen, *([only] if only else []))).encode() + (ROOT / 'art/sculpt.c').read_bytes()).hexdigest()[:24]
        keep = ROOT / 'build/shots3d' / (h_ + '.npz'); keep.parent.mkdir(parents=True, exist_ok=True)
        if keep.exists(): q_ = np.load(keep); return q_['l'], q_['a']
        lib().sculpt(sh, len(sh), sk, v(cam), v(R), v(U), v(F), C.c_float(f * ss), C.c_float(zoom * ss), W, H, C.c_float(far), C.c_float(size), v(L), v(B), p(lum), p(m), p(dep), p(ids))
        e = np.zeros((H, W), bool)  # dark lines where one part stands in front of another
        for ax in (0, 1):
            a, b = (dep[1:], dep[:-1]) if ax == 0 else (dep[:, 1:], dep[:, :-1]); g = (np.abs(a - b) > size * .018) & (np.maximum(a, b) < 1e5)
            if parts:  # and a line where two parts meet, if there is a step between them
                mt = np.array([s.mat for s in self.shapes] + [-1]); i, j = (ids[1:], ids[:-1]) if ax == 0 else (ids[:, 1:], ids[:, :-1]); g |= (mt[i] != mt[j]) & (np.maximum(a, b) < 1e5) | (i != j) & (np.abs(a - b) > size * parts) & (np.maximum(a, b) < 1e5)
            if ax == 0: e[1:] |= g; e[:-1] |= g
            else: e[:, 1:] |= g; e[:, :-1] |= g
        for _ in range(pen - 1): q = e.copy(); q[1:] |= e[:-1]; q[:-1] |= e[1:]; q[:, 1:] |= e[:, :-1]; q[:, :-1] |= e[:, 1:]; e = q
        lum = np.where(e, 0, lum)
        if only: m = (ids >= only) & (m > 0); lum = np.where(m, lum, 0)
        f2 = lambda a: a.reshape(h, ss, w, ss).mean((1, 3))
        a = f2(m.astype('float32')); l = np.where(a > 0, f2(lum) / np.maximum(a, 1e-6), 0).astype('float32'); np.savez_compressed(keep, l=l, a=a >= .5); return l, a >= .5


def cloth(m):
    m.skin('coat', .42, 0, .006, 22, .5); m.skin('dark', .16, .1, .004, 30, .6); m.skin('strap', .6, .1); m.skin('rubber', .3, .55); m.skin('glass', .05, 1.6); m.skin('steel', .5, 1.); m.skin('black', .03)
    m.skin('wood', .5, .25, .002, 14, 6); m.skin('glove', .3, .1, .003, 40)


def guard(aim=False):
    """The sentry of post G-17: a hood, a gas mask, a long coat, a rifle. One unit is his height; the feet stand at y = 0."""
    m = Model(); cloth(m)
    m.limb((0, .72, 0), (0, .5, 0), .118, .108, 'coat', .05); m.path([(0, .52, 0), (0, .4, 0), (0, .2, 0)], [.112, .145, .165], 'coat', .04)      # the coat, cut straight at the hem
    m.box((0, 0, 0), (.4, .15, .4), 'coat', cut=True)
    for s in (-1, 1): m.path([(s * .06, .25, 0), (s * .072, .05, 0)], [.05, .05], 'dark'); m.ball((s * .078, .03, .04), (.048, .035, .095), 'dark', .01)
    m.ball((0, .775, 0), (.175, .07, .095), 'coat', .06)
    m.box((0, .3, .17), (.007, .2, .06), 'black', R=rot(7)); m.tube((0, .51, 0), (0, .548, 0), .124, 'black'); m.box((0, .53, .124), (.028, .025, .012), 'steel', e=.004)
    for s in (-1, 1): m.path([(s * .02, .6, .118), (s * .085, .74, .098)], [.012, .03], 'dark', .01); m.box((s * .1, .33, .13), (.036, .006, .03), 'black', R=rot(0, s * 30, s * -8))
    for k in range(3): m.ball((.03, .47 - k * .07, .128 + k * .012), .008, 'steel')
    for s in (-1, 1): m.box((s * .075, .5, .112), (.035, .04, .025), 'dark', R=rot(0, s * 25), e=.01)
    if not aim: m.limb((-.12, .8, .09), (.09, .55, .118), .012, .012, 'strap')
    y = .895                                                                                                                      # the head
    m.ball((0, y, -.02), (.098, .115, .105), 'coat', .03); m.ball((0, y - .06, .015), (.105, .06, .09), 'coat', .04); m.ball((0, y + .002, .075), (.072, .095, .06), 'black')
    m.ball((0, y - .005, .055), (.068, .088, .062), 'rubber'); m.limb((0, y - .055, .11), (0, y - .062, .135), .034, .034, 'rubber', .02); m.tube((0, y - .062, .13), (0, y - .07, .185), .035, 'steel', e=.006)
    m.tube((0, y - .07, .18), (0, y - .0705, .188), .024, 'black')
    for s in (-1, 1): m.tube((s * .032, y + .014, .098), (s * .036, y + .014, .124), .028, 'steel', e=.003); m.tube((s * .033, y + .014, .11), (s * .037, y + .014, .127), .0215, 'glass'); m.ball((s * .042, y + .022, .127), .0055, 'eye' if 'eye' in m.names else 'steel')
    if aim:
        a, b = np.array([.055, .8, .12]), np.array([.03, .79, .62]); g = lambda t, q=(0, 0, 0): tuple(a + (b - a) * t + np.array(q))
        m.path([(-.165, .775, 0), (-.2, .66, .13), g(.55, (-.02, -.03, 0))], [.058, .05, .036], 'coat', .02); m.path([(.165, .775, 0), (.235, .69, .06), g(.12, (.02, -.03, 0))], [.058, .05, .036], 'coat', .02)
        m.ball(g(.55, (0, -.018, 0)), (.032, .03, .035), 'glove'); m.ball(g(.12, (0, -.03, 0)), (.032, .034, .035), 'glove')
        m.limb(g(-.1, (0, -.02, 0)), g(.7), .026, .02, 'wood'); m.tube(g(.1, (0, .012, 0)), g(1, (0, .012, 0)), .019, 'steel'); m.tube(g(.99, (0, .012, 0)), g(1.01, (0, .012, 0)), .013, 'black'); m.box(g(.93, (0, .038, 0)), (.004, .014, .01), 'steel')
    else:
        a, b = np.array([.17, .47, .16]), np.array([-.2, .86, .17]); g = lambda t, q=(0, 0, 0): tuple(a + (b - a) * t + np.array(q))
        m.path([(.165, .775, 0), (.225, .62, .02), g(.2)], [.058, .05, .034], 'coat', .02); m.path([(-.165, .775, 0), (-.225, .63, .05), g(.58)], [.058, .05, .034], 'coat', .02)
        m.ball(g(.2, (0, 0, .015)), .034, 'glove'); m.ball(g(.58, (0, 0, .015)), .034, 'glove')
        m.limb(g(-.12, (0, -.01, 0)), g(.12), .036, .02, 'wood'); m.limb(g(.1), g(.8), .02, .016, 'wood'); m.tube(g(.2, (0, .008, .012)), g(1.12, (0, .008, .012)), .0105, 'steel'); m.limb(g(.3, (.01, .0, .02)), g(.3, (.045, -.02, .05)), .007, .01, 'steel')
    return m


def listener(attack=False):
    """The blind one: long arms, no eyes, a mouth. Stoops, so its head is at .86."""
    m = Model(); m.skin('skin', .62, .22, .005, 26, .7); m.skin('ear', .5, .2, .003, 30); m.skin('mouth', .02); m.skin('tooth', .95, .3); m.skin('rag', .2, 0, .008, 24, .5); m.skin('claw', .85, .5)
    for s in (-1, 1):
        m.path([(s * .07, .42, -.02), (s * .115, .24, .06), (s * .09, .05, -.03)], [.05, .032, .026], 'skin', .03); m.ball((s * .1, .02, .03), (.032, .02, .075), 'skin', .02)
    m.path([(0, .4, -.03), (0, .55, -.06), (0, .72, -.02)], [.075, .07, .115], 'skin', .06); m.ball((0, .7, .02), (.13, .09, .075), 'skin', .05)
    for k in range(5):                                                                                                               # ribs
        for s in (-1, 1): m.path([(0, .69 - k * .03, .085 - k * .006), (s * .075, .675 - k * .031, .07 - k * .006), (s * .115, .66 - k * .03, .0)], [.008, .0105, .008], 'skin', .012)
    m.path([(0, .42, 0), (0, .33, .02)], [.085, .1], 'rag', .02); m.box((.02, .27, .05), (.07, .08, .03), 'rag', .03, R=rot(0, 0, 6), e=.02)
    for s in (-1, 1):
        if attack: el, w = (s * .285, .68, .13), (s * .235, .87, .3)
        else: el, w = (s * .235, .5, .03), (s * .2, .25, .13)
        m.ball((s * .145, .755, 0), .052, 'skin', .04); m.path([(s * .145, .755, 0), el, w], [.042, .03, .026], 'skin', .02)
        W, E = np.array(w), np.array(el); d = (W - E) / np.linalg.norm(W - E); side = np.array([1, 0, 0]) if not attack else np.array([1, 0, 0]); m.ball(tuple(W + d * .025), (.034, .04, .026), 'skin', .02)
        for k in range(4):
            q = W + d * .045 + side * (k - 1.5) * .019; j = q + d * .055 + side * (k - 1.5) * .012 + np.array([0, .012, .03]); t = j + d * .035 + np.array([0, -.035 if attack else -.02, .045])
            m.path([tuple(q), tuple(j), tuple(t)], [.0125, .0105, .008], 'skin', .006); m.limb(tuple(t), tuple(t + np.array([0, -.03, .03])), .008, .001, 'claw')
        q = W + d * .02; t = q - side * s * .055 + d * .03 + np.array([0, 0, .03]); m.limb(tuple(q), tuple(t), .013, .009, 'skin', .01); m.limb(tuple(t), tuple(t + d * .03 + np.array([0, 0, .02])), .008, .001, 'claw')
    h = np.array([0, .84, .1]); H = lambda x, y, z: tuple(h + np.array([x, y, z]))
    m.limb((0, .74, .0), H(0, -.02, -.03), .055, .05, 'skin', .04); m.ball(H(0, .015, 0), (.076, .092, .088), 'skin', .02)
    for s in (-1, 1):
        m.ball(H(s * .033, .02, .082), (.021, .017, .02), 'skin', cut=True); m.limb(H(s * .012, .045, .083), H(s * .058, .052, .062), .011, .009, 'skin', .015)                     # sockets grown over
        m.ball(H(s * .1, .02, -.01), (.045, .085, .016), 'ear', .012, R=rot(0, s * -28, s * -24)); m.ball(H(s * .106, .022, .008), (.026, .058, .013), 'mouth', cut=True, R=rot(0, s * -28, s * -24))
    gap = .058 if attack else .034
    m.limb(H(0, -.05 - gap * .8, .035), H(0, -.06 - gap, .06), .052, .034, 'skin', .03)
    m.ball(H(0, -.048 - gap * .45, .085), (.041, gap, .045), 'mouth', cut=True); m.ball(H(0, -.045 - gap * .5, .03), (.05, gap + .012, .03), 'mouth')
    for s in (-1, 1): m.ball(H(s * .008, -.012, .094), (.005, .009, .01), 'mouth', cut=True)
    for k in range(-3, 4):
        x = k * .0105; y = -.05 - gap * .45; e = gap * math.sqrt(max(0, 1 - (x / .042) ** 2)); L = .026 if k % 2 else .017
        m.limb(H(x, y + e, .083 - abs(k) * .004), H(x, y + e - L, .09 - abs(k) * .004), .0058, .001, 'tooth'); m.limb(H(x, y - e, .083 - abs(k) * .004), H(x, y - e + L * .8, .09 - abs(k) * .004), .0055, .001, 'tooth')
    return m


def rats(attack=False):
    """Three rats: two on the floor, one behind on its hind legs. One unit is the width of the group."""
    m = Model(); m.skin('fur', .4, .05, .009, 60, .5); m.skin('pink', .72, .3); m.skin('eye', .0, 1., glow=1.3); m.skin('tooth', 1., .3); m.skin('mouth', .02)
    def rat(x, z, yaw, k, up=0., open_=False):
        m.R, m.t = rot(0, yaw) * k, np.array([x, 0, z - .16]); f = lambda *q: tuple(q); a = math.radians(up)
        def P(X, Y, Z): return (X, .11 + (Y - .11) * math.cos(a) + (Z + .2) * math.sin(a), -.2 + (Z + .2) * math.cos(a) - (Y - .11) * math.sin(a))
        r = lambda *q: tuple(k * v for v in q)
        def ball(c, q, mat, kk=0., cut=False): m.ball(P(*c), r(*q), mat, kk * k, cut=cut)
        def limb(p, q, r1, r2, mat, kk=0.): m.limb(P(*p), P(*q), r1 * k, r2 * k, mat, kk * k)
        ball((0, .14, -.18), (.13, .13, .19), 'fur', .05); ball((0, .15, .02), (.1, .1, .14), 'fur', .08)
        limb((0, .16, .1), (0, .125, .27), .078, .03, 'fur', .05); ball((0, .125, .3), (.018, .014, .016), 'pink', .01)
        for s in (-1, 1):
            ball((s * .07, .245, .1), (.05, .055, .016), 'fur', .01); ball((s * .072, .245, .114), (.034, .04, .012), 'pink')
            ball((s * .044, .178, .2), (.0165, .0165, .0165), 'eye'); limb((s * .07, .1, .06), (s * .085, .02 if not up else .06, .15), .032, .015, 'fur', .02); limb((s * .085, .02 if not up else .06, .15), (s * .09, .012 if not up else .03, .2), .015, .008, 'pink')
            for q in (-1, 0, 1): limb((s * .02, .115, .27), (s * .13, .115 + q * .03, .3), .0035, .001, 'pink')
            m.limb((s * .1, .07, -.22), (s * .13, .015, -.1), .05 * k, .017 * k, 'fur', .03 * k); m.limb((s * .13, .015, -.1), (s * .14, .01, -.03), .015 * k, .008 * k, 'pink')
        if open_: ball((0, .085, .24), (.026, .03, .04), 'mouth')
        for s in (-1, 1): limb((s * .008, .1, .285), (s * .009, .062, .292), .008, .004, 'tooth')
        if open_: limb((0, .06, .19), (0, .05, .25), .022, .014, 'fur', .02); limb((0, .06, .26), (0, .088, .268), .008, .004, 'tooth')
        m.path([(0, .1, -.34), (.12, .05, -.42), (.26, .03, -.3), (.36, .025, -.12)], [.028 * k, .02 * k, .014 * k, .006 * k], 'pink', .01)
        m.R, m.t = np.eye(3), np.zeros(3)
    rat(.0, -.32, 6, 1.12, 52, True); rat(-.25, .06, 20, 1., 26 if attack else 0, attack); rat(.27, .1, -24, .95, 0, True); rat(.02, .24, 2, .72, 18 if attack else 0, attack)
    return m


# ---- weapons: centimetres, the barrel looks along -z, y is up ----
def gunskins(m):
    m.skin('steel', .34, 1.1); m.skin('pale', .44, 1.1); m.skin('dark', .13, .5); m.skin('wood', .3, .25, .05, .8, 3); m.skin('grip', .2, .2, .05, 3); m.skin('hole', 0.); m.skin('brass', .85, .9)
    m.skin('glove', .46, .06, .1, 1.1); m.skin('sleeve', .3, 0, .16, .55, .8)


def fist(m, c, s=1, out=(6, -22, 30), tilt=0):
    """A gloved hand round a grip at c; the forearm goes to `out` from it."""
    c = np.array(c, float); R0, t0 = m.R, m.t; m.t = R0 @ c + t0; m.R = R0 @ rot(0, 0, tilt)
    m.ball((s * 1.2, -.6, 1.2), (3.3, 4.4, 3.6), 'glove', 1.2)
    for k in range(4): y = 2.6 - k * 2.1; m.path([(s * 3.2, y, .6), (s * 2.6, y, -3.4), (-s * 1.6, y - .2, -3.9), (-s * 2.7, y - .3, -1.2)], [1.15, 1.15, 1.05, .9], 'glove', .25)
    m.path([(-s * .8, 2.6, 3.2), (-s * 2.6, 3.4, .4), (-s * 2.3, 3.4, -2.6)], [1.35, 1.15, .95], 'glove', .5)
    m.R, m.t = R0, t0; o = np.array(out, float); w = c + o / np.linalg.norm(o) * 7; e = c + o
    m.limb(tuple(c + np.array([s * .8, -1.5, 2])), tuple(w), 3.2, 3.1, 'glove', 1.); m.limb(tuple(w), tuple(e), 4.4, 6., 'sleeve', .6)


def knife(m, hand=True):
    m.box((0, 1.1, -13), (.28, 1.55, 9), 'pale', e=.1); m.box((0, 2.6, -21.5), (1, 1.6, 4.5), 'pale', R=rot(-24), cut=True); m.box((0, 1.6, -11), (.5, .28, 6), 'dark'); m.box((0, 0, -13), (.12, .9, 9), 'pale')
    m.box((0, .9, -3.6), (.7, 2.9, .5), 'steel', e=.3); m.box((0, .7, 1.8), (1.1, 1.5, 5.2), 'grip', e=.8); m.ball((0, .7, 7.2), (1.3, 1.7, 1), 'steel')
    for z in (-1, 1.8, 4.6): m.tube((-1.25, .7, z), (1.25, .7, z), .35, 'brass')
    if hand: R0 = m.R; m.R = R0 @ rot(0, 0, 180) @ rot(-78); fist(m, (0, -1.6, -.8), -1, (-7, -16, 26)); m.R = R0


def pistol(m, hand=True):
    m.box((0, 1.2, -6), (1.35, 1.5, 9), 'steel', e=.5); m.tube((0, 1.5, -14), (0, 1.5, -16), .75, 'pale'); m.tube((0, 1.5, -15.8), (0, 1.5, -16.1), .45, 'hole')
    m.box((0, -.9, -5), (1.15, .9, 7.6), 'dark', e=.2); m.box((1.3, 1.4, -5.5), (.2, .7, 2), 'hole'); m.box((0, 3, -14), (.18, .45, .5), 'pale'); m.box((-.5, 3, 2.1), (.25, .5, .35), 'pale'); m.box((.5, 3, 2.1), (.25, .5, .35), 'pale')
    for k in range(6): m.box((0, 1.6, .2 + k * .5), (1.45, 1., .1), 'hole')
    m.box((0, -5, 1.6), (1.35, 4.6, 2.1), 'grip', R=rot(-14), e=.7); m.box((0, -9.6, 2.8), (1.5, .5, 2.4), 'dark', R=rot(-14), e=.2)
    m.path([(0, -1.6, -5), (0, -4.2, -4.6), (0, -4.6, -2)], [.35, .35, .35], 'dark'); m.limb((0, -1.8, -2.6), (0, -3.6, -3.2), .3, .25, 'pale'); m.limb((0, 1.6, 3.2), (0, 3, 4), .5, .4, 'pale')
    if hand: fist(m, (0, -4.6, 1.4), 1, (9, -19, 26))


def double(m, hand=True):
    for s in (-1, 1): m.tube((s * 1.25, 1.2, 4), (s * 1.25, 1.2, -52), 1.22, 'steel', e=.12); m.tube((s * 1.25, 1.2, -50), (s * 1.25, 1.2, -53), .92, 'hole', cut=True); m.tube((s * 1.25, 1.2, -49.8), (s * 1.25, 1.2, -50), .95, 'hole')
    m.box((0, 2.2, -24), (.3, .25, 28), 'dark'); m.ball((0, 2.75, -51), .38, 'brass'); m.box((0, .2, 7), (2.4, 2.3, 4.6), 'pale', e=.7); m.box((0, 2.2, 9), (.7, .4, 1.6), 'dark', e=.2)
    for s in (-1, 1): m.limb((s * 1.5, 2, 8.6), (s * 1.7, 3.9, 10.2), .55, .45, 'steel')
    m.box((0, -1.1, -12), (2, 1.5, 11), 'wood', e=1.1); m.path([(0, -.6, 11), (0, -3, 19), (0, -5, 28), (0, -7, 42)], [1.9, 1.8, 2.7, 4.2], 'wood', 1.2)
    m.path([(0, -2, 6), (0, -4.8, 7.5), (0, -4.6, 11.5), (0, -2.4, 13)], [.35] * 4, 'dark'); m.limb((0, -2, 8.6), (0, -3.9, 9.2), .3, .25, 'pale')
    if hand: fist(m, (0, -2.4, -13), -1, (-12, -22, 16), 62); fist(m, (0, -2.6, 17), 1, (10, -17, 24), -20)


def pump(m, hand=True):
    m.tube((0, 1.6, 2), (0, 1.6, -50), 1.25, 'steel', e=.12); m.tube((0, 1.6, -49.6), (0, 1.6, -50.6), .92, 'hole'); m.tube((0, -1.1, 2), (0, -1.1, -44), 1.2, 'dark', e=.3); m.tube((0, -1.1, -43), (0, -1.1, -46), 1.4, 'steel', e=.4)
    m.box((0, .3, -45), (.6, 2.4, .7), 'steel', e=.2); m.box((0, 3.3, -49), (.2, .7, .6), 'brass'); m.box((0, .4, 9), (2., 3., 8), 'dark', e=.8); m.box((2., 1.2, 7), (.25, 1.1, 3.4), 'pale'); m.box((0, 3.5, 6), (.7, .25, 9), 'steel')
    m.tube((0, -1.1, -14), (0, -1.1, -32), 2.35, 'wood', e=.6)
    for k in range(7): m.tube((0, -1.1, -16 - k * 2.3), (0, -1.1, -16.7 - k * 2.3), 2.55, 'grip')
    m.path([(0, -.8, 16), (0, -3.4, 22), (0, -4.6, 30), (0, -5.4, 44)], [2., 1.9, 2.8, 4.], 'wood', 1.2)
    m.path([(0, -2.6, 9), (0, -5.6, 10), (0, -5.4, 14.6), (0, -3, 16)], [.35] * 4, 'steel'); m.limb((0, -2.6, 11.6), (0, -4.6, 12), .3, .25, 'pale')
    if hand: fist(m, (0, -3.2, -23), -1, (-12, -22, 18), 62); fist(m, (0, -3.4, 20), 1, (10, -17, 24), -20)


def rifle(m, hand=True):
    m.tube((0, 1.1, 0), (0, 1.1, -62), .85, 'steel', e=.1); m.tube((0, 1.1, -61.8), (0, 1.1, -62.3), .45, 'hole'); m.box((0, 2.5, -59.5), (.18, .9, .6), 'pale')
    m.box((0, -.1, -24), (1.55, 1.7, 26), 'wood', e=1.1); m.box((0, 1.3, -20), (1.2, .6, 22), 'wood', e=.5)
    for z in (-30, -47): m.box((0, .3, z), (1.75, 2., .8), 'steel', e=.6)
    m.tube((0, 1.6, 8), (0, 1.6, -4), 1.35, 'steel', e=.3); m.tube((0, 1.7, 13), (0, 1.7, 4), .95, 'pale', e=.3); m.path([(.6, 1.6, 5), (3.2, .9, 5.4), (4.6, -.6, 5.8)], [.55, .5, .55], 'pale'); m.ball((4.9, -1, 5.9), 1., 'pale')
    m.box((0, 2.9, -9), (.8, .4, 3), 'dark', R=rot(-5)); m.box((0, -3, 1.5), (1., 2.4, 2.6), 'dark', e=.5)
    m.tube((0, 5.2, 9), (0, 5.2, -9), 1.25, 'dark', e=.2); m.tube((0, 5.2, -9), (0, 5.2, -13), 1.75, 'dark', e=.3); m.tube((0, 5.2, 9), (0, 5.2, 12.5), 1.7, 'dark', e=.3); m.tube((0, 5.2, 12.2), (0, 5.2, 12.7), 1.3, 'pale'); m.tube((0, 5.2, -12.8), (0, 5.2, -13.1), 1.35, 'pale')
    for z in (-4, 4): m.box((0, 3.6, z), (.8, 1.6, .7), 'steel', e=.2)
    m.path([(0, -.6, 8), (0, -2.6, 16), (0, -4.4, 26), (0, -5.6, 40)], [1.8, 1.7, 2.8, 4.], 'wood', 1.2)
    m.path([(0, -2, 4), (0, -4.8, 5.5), (0, -4.4, 9.5), (0, -2.2, 11)], [.35] * 4, 'dark'); m.limb((0, -2, 7), (0, -3.8, 7.4), .3, .25, 'pale')
    if hand: fist(m, (0, -2.4, -20), -1, (-12, -22, 18), 62); fist(m, (0, -2.2, 14), 1, (10, -17, 24), -20)


GUNS = {'knife': (knife, (13, -13.5, -42), (30, 24, -8), .8), 'pistol': (pistol, (12, -11, -40), (3, 12, 0), .8), 'double': (double, (12, -15, -52), (6, 11, 0), .8), 'pump': (pump, (12, -15, -52), (6, 11, 0), .8), 'rifle': (rifle, (12, -16, -52), (5, 10, 0), .8)}
GRIP = {'knife': (0, .7, 2.5), 'pistol': (0, -5, 1.6), 'double': (0, -2.6, 15), 'pump': (0, -3, 18), 'rifle': (0, -2, 12)}


def in_hand(name):
    """What the player holds: only the weapon and one plain sleeve with a mitten, low in the right corner. No fingers to puzzle over."""
    f, at, turn, k = GUNS[name]; m = Model(); gunskins(m); m.R, m.t = rot(*turn) * k, np.array(at, float); n0 = 0; f(m, False)
    for s in m.shapes: s.s = (C.c_float * 3)(*(v if s.type == 1 else v * k for v in s.s)); s.e *= k; s.k *= k; s.r = (C.c_float * 9)(*((v / k for v in s.r) if s.type != 1 else [s.r[0] * k] + [0] * 8))
    g = GRIP[name]; c = m.R @ np.array(g, float) + m.t; m.R, m.t = np.eye(3), np.zeros(3); K = 1.05
    m.ball(tuple(c), (3.1 * K, 3.0 * K, 3.6 * K), 'glove', .8); m.limb(tuple(c), tuple(c + np.array([3.5, -5, 7])), 3.0, 3.3, 'glove', 1.); m.limb(tuple(c + np.array([3.5, -5, 7])), tuple(c + np.array([9, -15, 16])), 4.3, 6, 'sleeve', .5)
    return m.shoot(480, 416, (0, 0, 0), (0, 0, -1), f=430, far=140, size=60, lamp=(-16, 20, 4), back=(.5, .8, -.6))


def aside(name, w, h, pad=6):
    """The whole weapon from the side, the muzzle to the left."""
    f = GUNS[name][0]; m = Model(); gunskins(m); f(m, False); z0, z1 = {'knife': (-23, 9), 'pistol': (-17, 6), 'double': (-54, 47), 'pump': (-52, 49), 'rifle': (-64, 45)}[name]; y = {'knife': .9, 'pistol': -3.4}.get(name, -1.5)
    zoom = min((w - pad) / (z1 - z0), (h - pad) / {'knife': 7, 'pistol': 17}.get(name, 19))
    return m.shoot(w, h, (60, y, (z0 + z1) / 2), (0, y, (z0 + z1) / 2), zoom=zoom, far=130, size=40, lamp=(-30, 60, 30), back=(.4, .9, -.3), ss=3, parts=.004)


def figure(m, n, height=1., dist=3.2, lamp=(-.5, .45, .3), yaw=0, high=0., **kw):
    """n x n picture; the feet stand on the line .955; yaw turns the thing, high lifts the eye."""
    a = math.radians(yaw); s, c = math.sin(a), math.cos(a); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); eye = (0, .55 * height + high, dist)
    return m.shoot(n, n, tuple(eye @ R), (0, .5 * height, 0), f=n * dist * .91 / height, far=dist * 2, size=height, lamp=tuple(np.array(lamp) @ R), back=tuple(np.array((.7, .4, -.6)) @ R), **kw)


def punch(l): return np.clip(np.clip(l * 1.35, 0, 1.6) ** 1.5, 0, 1)
