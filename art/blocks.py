"""Walls, floors and ceilings cut into the pieces the reader puts together (src/view.lua has the same geometry).
    python art/blocks.py    build/faces.png to look at"""
import functools, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import textures as T
import press, reliefs
ROOT = pathlib.Path(__file__).resolve().parent.parent
VW, VH, MID, F = 480, 416, 208, 246.
WID = [0, 336, 144, 96, 64, 48, 32]                  # the width of a cell at each depth line; all are multiples of 16
HALF = [208, 145, 62, 41, 28, 20, 14]                # half the height of a wall there
R = .431                                             # half height / width
Z = [-.27] + [F / w for w in WID[1:]]
light = lambda z: np.clip(1.6 / (1 + .13 * z * z), 0, 1.15)
def ink(l, y0, x0, kind='front'): return press.ink(l, kind, y0, x0)
def smp(t, u, v): return t[np.clip((v * 512).astype(int), 0, 511), np.clip((u * 512).astype(int), 0, 511)]
def pack(a): return np.packbits(a, axis=1).tobytes()


def carve(rel, u, v, z, a, far, tall, eye):
    """Looks into the wall: rel = picture and depth; u, v: where the eye meets the face of the wall; z: how much u, a: how far the wall is; far: which way u runs away from the eye."""
    l, d = rel; t = np.zeros_like(u); n = 56; step = reliefs.D / n; du = z * far / a; dv = (v - eye) / a; hit = np.zeros(u.shape, bool); U, V = u.copy(), v.copy(); T_ = np.zeros_like(u)
    for i in range(n + 1):
        t = i * step; q = smp(d, (u + du * t) % 1, np.clip(v + dv * t, 0, .999)); new = ~hit & (q <= t + step * .5); U = np.where(new, (u + du * t) % 1, U); V = np.where(new, np.clip(v + dv * t, 0, .999), V); T_ = np.where(new, t, T_); hit |= new
    out = smp(l, U, V); edge = T_ - smp(d, U, V) > step * 2.5; out = np.where(edge, .42 + .3 * out, out)          # a side of something, never lit straight
    line = np.zeros(u.shape, bool); g = np.abs(np.diff(T_, axis=1)) > .03; line[:, 1:] |= g; g = np.abs(np.diff(T_, axis=0)) > .03; line[1:] |= g; return np.where(line, 0, out)


def side_shape(f, k, tall):  # x from the middle: outer, inner; rows above and below the middle
    X0 = 240 if f == 0 else min(240, int((k - .5) * WID[f])); X1 = int((k - .5) * WID[f + 1])
    if X1 >= 240: return None
    return X0, X1, min(208, int(np.ceil(X0 / (k - .5) * R * tall))), min(208, int(np.ceil(X0 / (k - .5) * R)))


def face(t, tall=1, bright=1., rel=None):
    """One string: the front at five distances, then the sides: every row starts with its first byte and the mask of that byte."""
    out = []
    for i in range(1, 6):
        w, h = WID[i], HALF[i]; up = min(208, h * tall); y = np.arange(MID - up, MID + h) + .5 - MID; x = np.arange(w) + .5
        v = (y + h * (2 * tall - 1) if tall > 1 else y + h) / (h * 2 * tall if tall > 1 else 2 * h); 
        if tall > 1: v = (y + h * tall) / (h * (tall + 1))
        U, V = np.meshgrid(x / w, v); l = (carve((t, rel), U, V, U - .5, Z[i], 1, tall, tall / (tall + 1) if tall > 1 else .5) if rel is not None else smp(t, U, V)) * light(Z[i]) * bright; e = max(1.2 / w, .004); l = np.where((U < e) | (U > 1 - e), l * .25, l)
        out.append(pack(ink(l, MID - up, 240 - w // 2)))
    for f in range(5):
        for k in range(1, 6):
            q = side_shape(f, k, tall)
            if not q: continue
            X0, X1, up, dn = q; y = np.arange(MID - up, MID + dn) + .5 - MID; x = np.arange(X1, X0) + .5; X, Y = np.meshgrid(x, y)
            w = X / (k - .5); z = F / w; u = (z - Z[f]) / (Z[f + 1] - Z[f]); hh = w * R; v = (Y + hh * tall) / (hh * (tall + 1)); m = (v >= 0) & (v < 1)
            for right in (False, True):   # walking past it, the left wall runs away to the right
                uu = 1 - u if right else u; l = (carve((t, rel), uu, v, z, k - .5, -1 if right else 1, tall, tall / (tall + 1)) if rel is not None else smp(t, uu, v)) * light(z) * .8 * bright; l = np.where((u > .985) | (u < .012), 0, l)
                xx = (240 + X - .5).astype(int) if right else (239.5 - X).astype(int); i = ~(press.tone(l) > press.KIND['right' if right else 'left'][(Y + MID - .5).astype(int) % 8, xx % 8] * .95 + .025); i &= m; mm = m
                if not right: i, mm = i[:, ::-1], m[:, ::-1]
                P, M = np.packbits(i, axis=1), np.packbits(mm, axis=1); rows = b''
                for a, b in zip(P, M):
                    on = np.nonzero(b)[0]
                    if not len(on): c, q8 = (len(b), 0) if right else (0, 0)
                    else: c = int(on[0] if right else on[-1]); q8 = int(b[c])
                    rows += bytes((c, q8)) + a.tobytes()
                out.append(rows)
    return b''.join(out)


def flat(t, up, turn, dim=1., height=1):
    """A floor or a ceiling as if it had no end: 208 rows of 60 bytes, from the middle outwards for the floor, from the top for the ceiling."""
    y = np.arange(208) + .5 if not up else 208 - np.arange(208) - .5; w = y / (R*height); z = F / w; f = np.searchsorted(np.array(Z[1:]), z)
    lo, hi = np.array(Z + [F / 20])[np.minimum(f, 6)], np.array(Z[1:] + [F / 20, F / 10])[np.minimum(f, 6)]
    v = np.clip((z - lo) / (hi - lo), 0, .999)[:, None].repeat(VW, 1); x = ((np.arange(VW) + .5 - 240)[None] / w[:, None] + .5) % 1
    l = (smp(t, x, 1 - v) if not turn else smp(t, v, x)) * light(z)[:, None] * dim
    # Light pools under the ceiling fixtures. Soften the horizontal
    # screen pattern on the ground, retaining high contrast at tile joints.
    lateral = (np.arange(VW) + .5 - VW/2) / (VW/2)
    cone = np.exp(-2.5*lateral**2)
    falloff = .76 + .24*cone
    if not up:
        falloff = falloff * (.94 + .12*np.cos(2*np.pi*z[:,None]))
    l = np.where(l > .94, l, l * falloff)
    l = np.where(y[:, None] < HALF[6], 0, l); return pack(ink(l, 0 if up else MID, 0, 'grain'))


# ---- materials ----
def g(t): return np.asarray(t.im.resize((512, 512), Image.LANCZOS), float) / 255
def carriage(k):
    """One module of a ribbed metro car. Belt and sill meet across cells."""
    t = T.Tex(710+len(k),138)
    d = t.d
    for y,h,c in [(0,20,28),(21,19,203),(40,7,40),(48,202,187),(250,14,32),
                  (264,22,247),(286,8,45),(294,104,102),(398,43,9)]:
        d.rectangle((0,y,512,y+h),fill=c)
    for y in [6,26,300,326,352,378,397]:
        d.rectangle((0,y,512,y+6),fill=218)
        d.rectangle((0,y+7,512,y+14),fill=33)
    for x in range(0,512,38):
        d.ellipse((x,52,x+5,57),fill=34)
    def glass(x,w,low,broken=False):
        for pad,c in [(12,229),(9,22),(4,121),(0,14)]:
            d.rounded_rectangle((x-pad,77-pad,x+w+pad,low+pad),radius=18+pad,fill=c)
        d.polygon([(x+15,97),(x+w-14,86),(x+w-25,113),(x+12,142)],fill=52)
        d.line((x+13,119,x+w-13,119),fill=133,width=5)
        for u in (x+28,x+w-37):
            d.line((u,84,u,low-5),fill=72,width=5)
        d.line((x+20,low-21,x+78,103),fill=108,width=7)
        if broken:
            d.polygon([(x+2,110),(x+33,131),(x+17,159),(x+50,low-21),(x+29,low),(x+4,low-4)],fill=215)
            for a,b in [(20,101),(104,81),(w-9,154),(w-60,low),(83,low-9),(9,173)]:
                d.line((x+77,151,x+(77+a)//2+8,(151+b)//2-4,x+a,b),fill=224,width=4)
    if k=='train_door':
        d.rounded_rectangle((49,39,463,412),radius=17,fill=11,outline=239,width=5)
        for x in (66,263):
            d.rectangle((x,52,x+183,395),fill=157,outline=220,width=4)
            glass(x+24,135,224)
            d.rectangle((x,266,x+183,284),fill=238)
            for y in (306,326,346,366): d.line((x+18,y,x+165,y),fill=47,width=6)
        d.rectangle((242,240,270,258),fill=21)
        d.rectangle((40,409,472,420),fill=223)
    elif k=='train_cab':
        d.rounded_rectangle((8,5,504,416),radius=48,outline=21,width=15)
        d.rectangle((165,8,347,54),fill=14)
        t.text(256,30,'17',37,244)
        for x in (51,269):
            glass(x,192,225)
            d.line((x+30,227,x+157,130),fill=3,width=9)
            d.line((x+115,126,x+170,166),fill=146,width=5)
        for x in (81,431):
            for r,c in [(41,9),(32,216),(24,72),(15,246)]: d.ellipse((x-r,345-r,x+r,345+r),fill=c)
        d.rectangle((190,380,322,440),fill=14)
        d.rectangle((214,398,298,432),fill=96,outline=228,width=4)
    else:
        for x in (30,273): glass(x,207,224,k=='train_glass' and x==30)
        d.rectangle((204,312,308,365),fill=32,outline=218,width=4)
        t.text(256,338,'048' if k=='train' else '049',32,234)
    return t.stains(7).grit(14)


def base(k):
    if k == 'tile': return T.tiles(41).stains(4)
    if k == 'brick': return T.brick(11).stains(5)
    if k == 'conc': return T.concrete(21).stains(6)
    if k == 'metal': return T.metal(61)
    if k == 'stone':
        t = T.Tex(87, 186).grit(12); d = t.d; d.rectangle((0, 0, 512, 16), fill=228); d.rectangle((0, 17, 512, 22), fill=40); d.rectangle((0, 404, 512, 441), fill=118); d.rectangle((0, 398, 512, 404), fill=30); return t.stains(3).cracks(1)
    if k == 'plaster':
        t = T.Tex(81, 214).grit(20); t.d.rectangle((0, 250, 512, 441), fill=120); t.d.rectangle((0, 243, 512, 252), fill=30); return t.stains(3).cracks(2)
    if k == 'dark':
        t = T.Tex(83, 60)
        for y in range(0, 441, 55):
            for x in range(-55 * (y // 55 % 2), 512, 110): t.d.rectangle((x + 3, y + 3, x + 106, y + 51), fill=t.r.randint(70, 118))
        return t.grit(16)
    if k == 'weak':
        t = T.brick(16).stains(4); d = t.d
        for a in ((250, 60, 200, 140, 268, 220, 214, 300, 262, 420), (268, 220, 360, 250, 420, 230), (214, 300, 120, 330), (200, 140, 130, 120, 90, 160)):
            p = list(zip(a[::2], a[1::2])); d.line(p, fill=5, width=11); d.line([(x + 6, y + 5) for x, y in p], fill=235, width=3)
        for x, y in ((236, 200), (180, 296), (300, 236)): d.rectangle((x, y, x + 70, y + 26), fill=12)
        return t
    if k == 'rubble':
        t = T.Tex(84, 40); r = t.r
        for i in range(190):
            y = r.randint(0, 440); s = 14 + y * r.uniform(.06, .22); x = r.randint(-20, 512); a = [(x + s * r.uniform(.7, 1.1) * np.cos(q), y + s * .75 * r.uniform(.7, 1.1) * np.sin(q)) for q in np.linspace(0, 5.4, 6)]
            c = r.randint(80, 210); t.d.polygon(a, fill=c, outline=5); t.d.line((*a[3], *a[4]), fill=min(255, c + 60), width=4)
        for _ in range(7): x = r.randint(0, 500); t.d.line((x, r.randint(0, 200), x + r.randint(-120, 120), r.randint(200, 440)), fill=230, width=6)
        return t
    if k == 'train' or k.startswith('train_'): return carriage(k)
    if k == 'fence':
        t = T.Tex(85, 30); d = t.d
        for x in range(-441, 512, 40): d.line((x, 441, x + 441, 0), fill=190, width=5); d.line((x, 0, x + 441, 441), fill=190, width=5)
        d.rectangle((0, 0, 512, 22), fill=220); d.rectangle((0, 0, 22, 441), fill=220); return t
    if k == 'house':   # a street front, three cells high
        t = T.Tex(86, 120, 512).grit(26); d = t.d
        for j in range(5):
            y = 18 + j * 88
            for x in (36, 202, 368):
                b = t.r.random() < .45; d.rectangle((x - 8, y - 8, x + 116, y + 68), fill=205); d.rectangle((x, y, x + 108, y + 60), fill=6 if b else 40)
                if b: d.polygon([(x, y), (x + 40, y), (x + 16, y + 30), (x, y + 24)], fill=170)
                else: d.line((x + 54, y, x + 54, y + 60), fill=190, width=6); d.line((x, y + 26, x + 108, y + 26), fill=190, width=5)
            d.rectangle((0, y + 72, 512, y + 76), fill=60)
        d.rectangle((0, 448, 512, 512), fill=70); return t.stains(12)
    if k == 'door': return doorway(0)
    if k == 'locked': return doorway(1)
    if k == 'gate': return gates()
    if k in ('entry', 'entry1'): return entry(k == 'entry1')
    raise KeyError(k)


def doorway(lock):
    t = T.Tex(62, 26); d = t.d; d.rectangle((40, 20, 472, 441), fill=8); d.rectangle((58, 38, 454, 441), fill=172)
    a = np.asarray(t.im, float); a[38:, 58:454] += T.noise(t.rng, 396, 403, 40, 44); t.im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); t.d = d = ImageDraw.Draw(t.im)
    t.rivets(74, 54, 438, 424, 52); d.rectangle((96, 92, 416, 200), outline=60, width=6); d.rectangle((96, 250, 416, 400), outline=60, width=6)
    if lock:
        d.rectangle((150, 196, 362, 262), fill=235, outline=5, width=8); d.ellipse((232, 206, 280, 254), fill=5); d.rectangle((248, 236, 264, 258), fill=5)
        for y in (120, 330): d.rectangle((58, y, 454, y + 26), fill=230, outline=5, width=6)
    else: d.rounded_rectangle((372, 206, 432, 244), 8, fill=245, outline=5, width=6); d.rectangle((388, 220, 340, 232) if 0 else (330, 220, 388, 232), fill=245, outline=5, width=3)
    return t


def gates():
    t = T.metal(51); d = t.d; T.hazard(t, 336, 435); T.hazard(t, 0, 40); d = t.d
    d.line((256, 40, 256, 336), fill=6, width=11); t.rivets(20, 56, 236, 320, 44); t.rivets(276, 56, 492, 320, 44)
    d.ellipse((156, 88, 356, 288), fill=35, outline=240, width=12); d.ellipse((186, 118, 326, 258), outline=200, width=8)
    for k in range(4): a = k * .785; x, y = np.cos(a) * 96, np.sin(a) * 96; d.line((256 - x, 188 - y, 256 + x, 188 + y), fill=235, width=14)
    d.ellipse((226, 158, 286, 218), fill=245, outline=5, width=8); return t


def thing(t, k):
    d, r = t.d, t.r
    if k in ('books', 'books0'):
        full = k == 'books'; d.rectangle((30, 14, 482, 441), fill=22)
        for i in range(4):
            y = 28 + i * 100; d.rectangle((44, y, 468, y + 86), fill=8 if full else 34); d.rectangle((44, y + 86, 468, y + 98), fill=215); x = 50
            while x < 450:
                if not full and r.random() < .88: x += 40; continue
                w, h = r.randint(16, 34), r.randint(56, 80); d.rectangle((x, y + 86 - h, x + w, y + 85), fill=r.choice((235, 190, 120, 250, 80, 220)), outline=0, width=2)
                if w > 22: d.rectangle((x + 5, y + 98 - h, x + w - 5, y + 106 - h), fill=20)
                x += w + 1
        d.rectangle((30, 14, 482, 441), outline=235, width=10)
    elif k in ('locker', 'locker0'):
        for i, x in enumerate(range(24, 480, 116)):
            d.rectangle((x, 24, x + 112, 441), fill=20 if k == 'locker0' and i != 2 else r.randint(160, 196), outline=8, width=7)
            if k == 'locker0' and i != 2: d.polygon([(x + 112, 24), (x + 88, 50), (x + 88, 441), (x + 112, 441)], fill=190, outline=5); d.line((x + 8, 130, x + 88, 130), fill=150, width=6); continue
            for y in (58, 74, 90): d.line((x + 28, y, x + 86, y), fill=20, width=6)
            d.rectangle((x + 88, 210, x + 98, 252), fill=10)
    elif k in ('shelf', 'shelf0'):
        d.rectangle((20, 30, 492, 441), fill=40, outline=220, width=9)
        for y in (150, 285, 420):
            x = 36
            while x < 460:
                w, h = r.randint(30, 84), r.randint(40, 92)
                if k == 'shelf0' and r.random() < .8: x += w; continue
                d.rectangle((x, y - h, min(476, x + w), y), fill=r.randint(120, 240), outline=6, width=5); d.line((x + 6, y - h // 2, min(470, x + w - 6), y - h // 2), fill=40, width=5); x += w + r.randint(4, 14)
            d.rectangle((24, y, 488, y + 13), fill=225, outline=8, width=3)
    elif k in ('switch', 'switch1'):
        d.rectangle((66, 40, 446, 400), fill=205, outline=8, width=10); t.rivets(86, 60, 426, 380, 60); d.rectangle((110, 90, 402, 230), fill=20, outline=245, width=5)
        for i, x in enumerate((160, 256, 352)): d.ellipse((x - 32, 128, x + 32, 192), fill=250 if k == 'switch1' else 60, outline=235, width=6)
        d.rectangle((238, 256, 274, 376), fill=30); y = 262 if k == 'switch1' else 336; d.rectangle((196, y, 316, y + 34), fill=250, outline=5, width=6)
    elif k in ('med', 'med0'):
        d.rectangle((96, 60, 416, 330), fill=248 if k == 'med' else 30, outline=5, width=10)
        if k == 'med': d.rectangle((232, 110, 280, 280), fill=5); d.rectangle((171, 171, 341, 219), fill=5)
        else: d.polygon([(96, 60), (20, 90), (20, 360), (96, 330)], fill=235, outline=5); d.line((110, 190, 402, 190), fill=200, width=8)
    elif k == 'poster':
        d.rectangle((120, 40, 392, 370), fill=246, outline=5, width=6); d.rectangle((140, 62, 372, 210), fill=25); d.polygon([(256, 80), (330, 200), (182, 200)], fill=240)
        for y in range(232, 350, 20): d.line((146, y, 366 - (y * 7) % 60, y), fill=60, width=7)
    elif k == 'chart':
        d.rectangle((40, 50, 472, 350), fill=246, outline=5, width=8); d.line((80, 260, 180, 260, 260, 180, 430, 180), fill=5, width=14, joint='curve'); d.line((180, 260, 280, 310, 430, 310), fill=5, width=14); d.line((260, 180, 330, 110, 430, 110), fill=120, width=12)
        for x, y in ((80, 260), (180, 260), (260, 180), (345, 180), (430, 180), (280, 310), (430, 310), (330, 110), (430, 110)): d.ellipse((x - 15, y - 15, x + 15, y + 15), fill=250, outline=5, width=6)
    elif k == 'radio':
        d.rectangle((50, 130, 462, 370), fill=188, outline=5, width=10); d.rectangle((80, 160, 250, 250), fill=245, outline=5, width=5); d.line((100, 230, 190, 180), fill=5, width=6)
        for x in (300, 380): d.ellipse((x - 30, 170, x + 30, 230), fill=30, outline=245, width=6)
        for y in range(276, 350, 16): d.line((90, y, 420, y), fill=30, width=8)
        d.line((420, 130, 470, 10), fill=240, width=7)
    elif k == 'window':
        d.rectangle((40, 60, 472, 300), fill=14, outline=235, width=12); d.rectangle((20, 300, 492, 336), fill=235, outline=5, width=5)
        for x in range(90, 460, 48): d.line((x, 70, x, 296), fill=170, width=7)
        d.ellipse((196, 120, 316, 240), fill=250); d.rectangle((40, 60, 472, 92), fill=235)
    elif k == 'phone':
        d.rectangle((170, 80, 342, 330), fill=30, outline=240, width=8); d.rounded_rectangle((150, 100, 206, 310), 24, fill=235, outline=5, width=6); d.ellipse((230, 130, 322, 222), fill=240, outline=5, width=6); d.ellipse((258, 158, 294, 194), fill=30); d.line((180, 310, 160, 420, 220, 380, 200, 441), fill=235, width=6)
    elif k in ('pipe', 'valve', 'valve1'):
        for y in (90, 190, 330): d.rectangle((0, y, 512, y + 44), fill=170, outline=5, width=6); d.rectangle((0, y + 8, 512, y + 16), fill=245)
        for x in (60, 400): 
            for y in (84, 184, 324): d.rectangle((x, y, x + 34, y + 56), fill=215, outline=5, width=5)
        if k != 'pipe':
            d.ellipse((176, 110, 336, 270), fill=20, outline=248, width=20); d.line((190, 124, 322, 256) if k == 'valve' else (256, 110, 256, 270), fill=248, width=16); d.line((322, 124, 190, 256) if k == 'valve' else (176, 190, 336, 190), fill=248, width=16); d.ellipse((234, 168, 278, 212), fill=250, outline=5, width=6)
    elif k == 'escape':   # stairs up
        d.rectangle((40, 0, 472, 441), fill=8)
        for i in range(10): y = 441 - (i + 1) * 42; q = i * 13; d.polygon([(52 + q, y + 42), (460 - q, y + 42), (452 - q, y), (60 + q, y)], fill=max(60, 225 - i * 6)); d.line((52 + q, y + 42, 460 - q, y + 42), fill=5, width=6)
        d.rectangle((170, 0, 342, 24), fill=255)
    elif k == 'bars':
        d.rectangle((30, 20, 482, 441), fill=6, outline=220, width=12)
        for x in range(70, 470, 46): d.line((x, 30, x, 441), fill=215, width=13)
        for y in (150, 300): d.line((30, y, 482, y), fill=215, width=13)
    elif k == 'graffiti': t.text(256, 180, 'M', 260, 250, T.HAND, 8)
    elif k == 'name':
        d.rectangle((0, 120, 512, 250), fill=245, outline=5, width=8); d.line((40, 185, 470, 185), fill=5, width=30); d.rectangle((120, 160, 150, 210), fill=245); d.rectangle((250, 160, 270, 210), fill=245); d.rectangle((390, 160, 410, 210), fill=245)
    else: raise KeyError(k)
    if k in ('locker','locker0','med','med0','switch','switch1','radio','pipe','valve','valve1'):
        t.stains(6,45).grit(12)
    return t


def floors(k):
    if k == 'slab': return np.asarray(T.slab(82, 150).im, float) / 255
    if k == 'conc': return np.asarray(T.slab(83, 96).im, float) / 255
    if k == 'grate': return np.asarray(T.grating(5).im, float) / 255
    if k == 'check': return np.asarray(T.station_floor(6).im, float) / 255
    t = T.Tex(9, 170 if k == 'wood' else 60 if k == 'water' else 92 if k == 'soil' else 118 if k == 'road' else 70, 512); r, d = t.r, t.d
    if k == 'wood':
        t.grit(16); d = t.d
        for x in range(0, 512, 64):
            d.rectangle((x, 0, x + 60, 512), fill=r.randint(150, 215)); d.line((x + 62, 0, x + 62, 512), fill=10, width=5); y = r.randint(60, 440); d.line((x, y, x + 62, y), fill=10, width=5)
            # Rough grain and nail heads survive at the nearest depth.
            for _ in range(15):
                u,v = x+r.randint(4,57),r.randrange(444)
                d.line((u,v,u+2,v+37,u,v+68),fill=r.randrange(94,177),width=2)
            for u in (x+10,x+48):
                for v in (y-8,y+8): d.ellipse((u-3,v-3,u+3,v+3),fill=28)
    elif k == 'water':
        t.grit(6); d = t.d
        for i in range(24): y, x = r.randint(0, 490), r.randint(-40, 440); d.arc((x, y, x + 150, y + 26), 200, 340, fill=230, width=5)
    elif k == 'rail':   # the track runs along x
        for _ in range(730):
            x,y = r.randrange(512),r.randrange(512)
            w,h = r.randrange(4,22),r.randrange(4,17)
            d.polygon([(x-w,y),(x,y-h),(x+w,y-2),(x+3,y+h)],fill=r.randint(44,142),outline=24)
        for x in range(0,512,128):
            d.rectangle((x+20,22,x+107,496),fill=18)
            d.rectangle((x+22,24,x+95,476),fill=84,outline=148,width=4)
            for _ in range(12):
                u,v = x+r.randrange(25,89),r.randrange(30,400)
                d.line((u,v,u+2,v+r.randrange(24,76)),fill=r.randrange(20,136),width=3)
            for y in (112,384):
                d.rectangle((x+27,y-42,x+90,y+49),fill=18,outline=143,width=5)
                for v in (y-29,y+34): d.ellipse((x+49,v-9,x+67,v+9),fill=187,outline=7,width=4)
        for y in (112,384):
            for offset,h,c in [(-17,42,8),(-14,31,164),(-11,14,252),(8,5,57)]:
                d.rectangle((0,y+offset,512,y+offset+h),fill=c)
        t.grit(13)
    elif k == 'soil':
        t.grit(40); d = t.d
        for i in range(46):
            x, y = r.randint(0, 511), r.randint(0, 511); c = r.randint(150, 245)
            for q in range(5): a = r.uniform(3.6, 5.8); d.line((x, y, x + np.cos(a) * 34, y + np.sin(a) * 34), fill=c, width=6)
    elif k == 'road':
        t.grit(40).cracks(9); d = t.d
        for i in range(50): x, y = r.randint(0, 511), r.randint(0, 511); s = r.randint(3, 12); d.ellipse((x, y, x + s * 2, y + s), fill=r.choice((235, 210, 30)))
    return np.asarray(t.im, float) / 255


def sky():   # over the street: low clouds, black broken roofs, a pale sun; not a texture but a picture
    r = np.random.default_rng(3); y, x = np.mgrid[0:208, 0:VW]; n = lambda c, a: np.asarray(Image.fromarray((r.random((208 // c + 3, VW // (c * 3) + 3)) * 255).astype('uint8')).resize((VW, 208), Image.BICUBIC), float) / 255 * a
    l = .62 + n(40, .5) + n(14, .22) - .36 - (208 - y) / 208 * .14; s = np.hypot(x - 330, y - 70); l += np.where(s < 26, .6, .35 * np.exp(-(s - 26) / 30))
    im = Image.fromarray((np.clip(l, 0, 1) * 255).astype('uint8')); d = ImageDraw.Draw(im); q = __import__('random').Random(5); X = -10
    while X < VW:
        w, h = q.randint(24, 70), q.randint(16, 76); d.polygon([(X, 208), (X, 208 - h), (X + w * .3, 208 - h + q.randint(-6, 8)), (X + w * .6, 208 - h + q.randint(0, 16)), (X + w, 208 - h + q.randint(-4, 12)), (X + w, 208)], fill=18)
        for _ in range(w * h // 260): a, b = q.randint(X + 4, X + w - 6), q.randint(208 - h + 18, 210); d.rectangle((a, b, a + 3, b + 4), fill=120)
        X += w
    d.line((96, 208, 104, 60), fill=20, width=3); d.line((112, 208, 104, 60), fill=20, width=3); d.line((104, 60, 104, 34), fill=20, width=2)
    return pack(ink(np.asarray(im, float) / 255, 0, 0, 'grain'))


def ceilings(k):
    if k == 'ceil': return np.asarray(T.ceiling(85).im, float) / 255 * .55
    t = T.Tex(88, 120, 512).grit(18); d = t.d
    if k == 'vault':
        d.rectangle((0, 0, 512, 60), fill=215); d.rectangle((0, 60, 512, 74), fill=20); d.rounded_rectangle((158,125,354,389),24,fill=41,outline=208,width=8); d.rectangle((0, 420, 512, 430), fill=40)
        for x in (25,452):
            d.rectangle((x,0,x+34,512),fill=40)
            d.line((x+9,0,x+9,512),fill=177,width=7)
        for x in (192,245,298):
            d.rounded_rectangle((x,149,x+24,365),10,fill=255)
        for y in (176,256,336): d.line((162,y,350,y),fill=12,width=8)
        return np.asarray(t.im, float) / 255 * .85
    raise KeyError(k)


TALL = {'house': 3, 'entry': 3, 'entry1': 3}
def entry(sign):   # the way down to the metro: the wall above it, three cells high; only what is higher than one cell is ever seen
    t = T.Tex(91, 150, 512).grit(18); d = t.d; d.rectangle((0, 0, 512, 26), fill=225); d.rectangle((0, 26, 512, 34), fill=20)
    for x in range(0, 512, 128): d.rectangle((x + 10, 44, x + 118, 150), outline=60, width=4)
    d.rectangle((0, 160, 512, 172), fill=230); d.rectangle((0, 172, 512, 256), fill=26); d.rectangle((0, 244, 512, 256), fill=235)
    if sign:
        d.ellipse((186, 26, 326, 156), fill=250, outline=5, width=8); t.text(256, 92, 'M', 118, 10)
        t.text(256, 210, 'МЕТРО', 62, 250)
    else:
        for x in range(24, 512, 58): d.rectangle((x, 196, x + 34, 222), fill=215)
    d.rectangle((0, 384, 512, 512), fill=90); return t
def make_face(name):
    hall = name.startswith('hall_')
    b, _, th = name.removeprefix('hall_').partition('+'); t = base(b); rel = None
    if th in reliefs.MODEL:
        shade, depth, own = reliefs.carved(th); a = g(t); rel = depth; t = np.where(own, a * np.clip(shade, 0, 1.1) * np.where(depth > .04, .5, 1), np.clip(shade, 0, 1.15) * .95); t = np.clip(t, 0, 1)
    else:
        if th: thing(t, th)
        t = g(t)
    if hall:
        # Eye height is half a cell. Stack a clerestory above the original wall,
        # leaving the doors and signs at their normal height.
        upper=T.Tex(183,145).grit(19).stains(4)
        d=upper.d
        for y,c,h in ((0,24,36),(43,235,12),(60,66,12),(344,45,32),(380,230,12),(397,54,38)):
            d.rectangle((0,y,512,y+h),fill=c)
        for x in (14,268):
            d.rounded_rectangle((x,98,x+230,316),radius=18,fill=37,outline=216,width=8)
            for j in range(7):
                u=x+20+28*j
                d.rectangle((u,117,u+16,292),fill=187 if j%2 else 118)
        half=lambda a: np.asarray(Image.fromarray(np.vstack(a).astype('float32')).resize((512,512)))
        return face(half((g(upper),t)),3,1.,None if rel is None else half((np.zeros_like(rel),rel)))
    return face(t, TALL.get(b, 1), 1.15 if b == 'house' else 1., rel)
def make_floor(k): return flat(floors(k), False, False) + (flat(floors(k), False, True) if k in ('rail', 'wood') else b'')
def make_ceiling(k):
    if k=='high': return flat(ceilings('vault'),True,False,1.,3)
    return sky() if k == 'sky' else flat(ceilings(k), True, False)


if __name__ == '__main__':
    names = sys.argv[1:] or ['tile', 'brick', 'conc', 'metal', 'plaster', 'dark', 'weak', 'rubble', 'train', 'fence', 'house', 'door', 'locked', 'gate'] + ['brick+' + k for k in ('books', 'books0', 'locker', 'locker0', 'shelf', 'shelf0', 'switch', 'switch1', 'med', 'med0', 'poster', 'chart', 'radio', 'window', 'phone', 'pipe', 'valve', 'escape', 'bars', 'name')]
    n = 9; sh = Image.new('L', (n * 180, (len(names) + n - 1) // n * 160), 255)
    for i, k in enumerate(names): b, _, th = k.partition('+'); t = base(b); t = thing(t, th) if th else t; sh.paste(t.im.resize((176, 152)), (i % n * 180, i // n * 160))
    sh.save(ROOT / 'build/faces.png'); print(len(make_face('brick')), len(make_face('house')))
