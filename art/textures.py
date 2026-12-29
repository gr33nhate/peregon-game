"""Wall, floor and prop materials, 512x512 grey. Drawn once per build, deterministic."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
N, WH = 512, 441  # a wall face is 1 x 0.862 units: drawn at 512x441, stored square
SUP = '/System/Library/Fonts/Supplemental/'
BOLD, NARROW, HAND = SUP + 'Arial Bold.ttf', SUP + 'Arial Narrow Bold.ttf', SUP + 'Bradley Hand Bold.ttf'
DIN = SUP + 'DIN Condensed Bold.ttf'


def font(path, size):
    return ImageFont.truetype(path, size)


def noise(rng, w, h, cell, amp):
    small = rng.random((max(2, h // cell + 2), max(2, w // cell + 2))) * 255
    im = Image.fromarray(small.astype('uint8')).resize((w, h), Image.BICUBIC)
    return (np.asarray(im, float) / 255 - .5) * amp


class Tex:
    def __init__(self, seed, base, h=WH):
        self.r, self.rng, self.h = random.Random(seed), np.random.default_rng(seed), h
        self.im = Image.new('L', (N, h), base)
        self.d = ImageDraw.Draw(self.im)

    def grit(self, amp=26):
        a = np.asarray(self.im, float)
        a = a + noise(self.rng, N, self.h, 60, amp * 1.6) + noise(self.rng, N, self.h, 14, amp) + noise(self.rng, N, self.h, 3, amp * .5)
        self.im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); self.d = ImageDraw.Draw(self.im)
        return self

    def stains(self, n, dark=60):
        lay = Image.new('L', (N, self.h), 0); d = ImageDraw.Draw(lay)
        for _ in range(n):
            x, y, l = self.r.randint(0, N), self.r.choice([0, 0, 30, 90, 150]), self.r.randint(60, 300)
            w = self.r.randint(3, 16)
            for k in range(w):
                xx = x + k * 2 - w; ll = l * (1 - abs(k - w / 2) / w) * self.r.uniform(.6, 1.1)
                d.line((xx, y, xx + self.r.randint(-3, 3), y + ll), fill=self.r.randint(dark // 2, dark), width=2)
        lay = lay.filter(ImageFilter.GaussianBlur(2.5))
        a = np.asarray(self.im, float) - np.asarray(lay, float)
        self.im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); self.d = ImageDraw.Draw(self.im)
        return self

    def cracks(self, n):
        for _ in range(n):
            x, y = self.r.randint(0, N), self.r.randint(0, self.h); a = self.r.uniform(0, 6.3)
            for _ in range(self.r.randint(8, 22)):
                a += self.r.uniform(-.6, .6); p = x + math.cos(a) * 13, y + math.sin(a) * 13
                self.d.line((x, y, *p), fill=25, width=2); x, y = p
        return self

    def text(self, x, y, s, size, fill=0, path=BOLD, angle=0, spacing=0):
        f = font(path, size); w = int(f.getlength(s)) + 40
        lay = Image.new('L', (w, size * 2), 0)
        ImageDraw.Draw(lay).text((w // 2, size), s, font=f, fill=255, anchor='mm')
        if angle: lay = lay.rotate(angle, expand=True, resample=Image.BICUBIC)
        self.im.paste(fill, (int(x - lay.width / 2), int(y - lay.height / 2)), lay)
        self.d = ImageDraw.Draw(self.im)
        return self

    def plate(self, y, s, size=58, ink=245, bg=12, w=440, x=256):
        f = font(BOLD, size)
        while f.getlength(s) > w - 40: size -= 2; f = font(BOLD, size)
        h = size + 34
        self.d.rectangle((x - w // 2, y, x + w // 2, y + h), fill=bg, outline=ink, width=5)
        for cx in (x - w // 2 + 14, x + w // 2 - 14):
            for cy in (y + 14, y + h - 14): self.d.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=ink)
        return self.text(x, y + h // 2 + 2, s, size, ink)

    def rivets(self, x0, y0, x1, y1, step=40, r=5):
        xs = np.linspace(x0, x1, max(2, int((x1 - x0) // step) + 1)); ys = np.linspace(y0, y1, max(2, int((y1 - y0) // step) + 1))
        for x, y in [(x, y0) for x in xs] + [(x, y1) for x in xs] + [(x0, y) for y in ys] + [(x1, y) for y in ys]:
            self.d.ellipse((x - r + 2, y - r + 2, x + r + 2, y + r + 2), fill=20); self.d.ellipse((x - r, y - r, x + r, y + r), fill=225)

    def out(self):
        return np.asarray(self.im.resize((N, N), Image.LANCZOS), 'uint8')


# ---- walls ----
def tiles(seed):
    t = Tex(seed, 60)
    for j, y in enumerate(range(0, 330, 33)):
        for x in range(-64 + (j % 2) * 32, N, 64):
            c = t.r.randint(205, 246)
            if t.r.random() < .035: c = t.r.randint(70, 120)
            t.d.rectangle((x + 2, y + 2, x + 61, y + 30), fill=c); t.d.line((x + 3, y + 3, x + 60, y + 3), fill=255, width=2)
    t.d.rectangle((0, 330, N, 352), fill=40)
    for y in (352, 397):
        for x in range(0, N, 128): t.d.rectangle((x + 2, y + 2, x + 125, y + 42), fill=t.r.randint(100, 125))
    return t


def brick(seed):
    t = Tex(seed, 58)
    for j, y in enumerate(range(0, WH, 32)):
        for x in range(-86 + (j % 2) * 43, N, 86):
            c = t.r.randint(128, 200)
            if t.r.random() < .08: c = t.r.randint(60, 95)
            t.d.rounded_rectangle((x + 3, y + 3, x + 82, y + 28), 4, fill=c); t.d.line((x + 6, y + 4, x + 79, y + 4), fill=min(255, c + 45), width=2)
    return t.grit(26)


def concrete(seed):
    t = Tex(seed, 172).grit(34)
    for y in (147, 294): t.d.line((0, y, N, y), fill=70, width=4); t.d.line((0, y + 4, N, y + 4), fill=215, width=2)
    t.d.line((2, 0, 2, WH), fill=70, width=5)
    for x in (128, 384):
        for y in (74, 220, 367): t.d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=60); t.d.arc((x - 9, y - 9, x + 9, y + 9), 20, 160, fill=230, width=2)
    return t


def plaster(seed):
    t = Tex(seed, 214).grit(22)
    t.d.rectangle((0, 236, N, WH), fill=116); t.d.line((0, 236, N, 236), fill=20, width=6)
    a = np.asarray(t.im, float); a[240:] += noise(t.rng, N, WH - 240, 30, 26); t.im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); t.d = ImageDraw.Draw(t.im)
    for _ in range(5):  # fallen plaster
        x, y = t.r.randint(0, N), t.r.randint(0, WH); p = [(x + t.r.randint(18, 52) * math.cos(k * .7), y + t.r.randint(12, 36) * math.sin(k * .7)) for k in range(9)]
        t.d.polygon(p, fill=88, outline=245)
    return t


def metal(seed, ribs=True):
    t = Tex(seed, 150).grit(16)
    if ribs:
        for x in range(0, N, 64):
            t.d.rectangle((x, 0, x + 18, WH), fill=212); t.d.rectangle((x + 19, 0, x + 28, WH), fill=62)
    t.d.rectangle((0, 0, N, 26), fill=92); t.d.rectangle((0, WH - 30, N, WH), fill=80)
    return t


def hazard(t, y0, y1):
    lay = Image.new('L', (N, y1 - y0), 238); d = ImageDraw.Draw(lay)
    for x in range(-80, N + 80, 72): d.polygon([(x, y1 - y0), (x + 36, y1 - y0), (x + 76, 0), (x + 40, 0)], fill=14)
    t.im.paste(lay, (0, y0)); t.d = ImageDraw.Draw(t.im)
    return t


def door(seed, title):
    t = Tex(seed, 34)
    t.d.rectangle((34, 22, 478, WH), fill=8); t.d.rectangle((48, 36, 464, WH - 8), fill=170)
    a = np.asarray(t.im, float); a[36:WH - 8, 48:464] += noise(t.rng, 416, WH - 44, 40, 40); t.im = Image.fromarray(np.clip(a, 0, 255).astype('uint8')); t.d = ImageDraw.Draw(t.im)
    t.rivets(64, 52, 448, WH - 26, 44)
    for y in (150, 330): t.d.rectangle((84, y, 428, y + 12), fill=228); t.d.rectangle((84, y + 13, 428, y + 22), fill=52)
    t.plate(64, title, 52, w=350)
    t.d.ellipse((206, 190, 306, 290), outline=20, width=18); t.d.ellipse((210, 194, 302, 286), outline=245, width=5)
    for k in range(3):
        x, y = math.cos(k * 1.047) * 46, math.sin(k * 1.047) * 46; t.d.line((256 - x, 240 - y, 256 + x, 240 + y), fill=20, width=13); t.d.line((256 - x, 238 - y, 256 + x, 238 + y), fill=230, width=4)
    t.d.ellipse((242, 226, 270, 254), fill=240, outline=10, width=4)
    return t


def gate(seed):
    t = metal(seed)
    hazard(t, 336, WH - 6); hazard(t, 0, 40)
    t.d.line((256, 40, 256, 336), fill=6, width=9); t.rivets(20, 56, 236, 320, 44); t.rivets(276, 56, 492, 320, 44)
    t.d.rectangle((110, 78, 402, 214), fill=238, outline=8, width=8); t.text(256, 148, 'Г-17', 104, 8, BOLD)
    t.d.rectangle((146, 236, 366, 316), fill=10, outline=240, width=5)  # the line telephone
    t.d.rounded_rectangle((164, 252, 262, 300), 12, fill=235); t.d.rectangle((184, 262, 242, 290), fill=10)
    for x in range(288, 350, 22):
        for y in (256, 276, 296): t.d.ellipse((x - 6, y - 6, x + 6, y + 6), fill=235)
    return t


def switchboard(on):
    t = Tex(77, 120).grit(14)
    t.d.rectangle((14, 10, 498, 430), fill=196, outline=10, width=9); t.rivets(34, 30, 478, 410, 56)
    t.plate(44, 'ЩИТ 17', 60, w=390)
    for i, x in enumerate((120, 256, 392)):
        t.d.ellipse((x - 46, 160, x + 46, 252), fill=250, outline=8, width=8)
        for k in range(7):
            a = 3.6 + k * .45; t.d.line((x + 32 * math.cos(a), 206 + 32 * math.sin(a), x + 40 * math.cos(a), 206 + 40 * math.sin(a)), fill=8, width=4)
        a = (5.2 + i * .2) if on else 3.7; t.d.line((x, 206, x + 34 * math.cos(a), 206 + 34 * math.sin(a)), fill=0, width=6)
    t.d.rectangle((60, 272, 452, 400), fill=20, outline=245, width=4)
    for x in (110, 183, 256, 329, 402):
        t.d.rectangle((x - 9, 284, x + 9, 388), fill=90)
        y = 288 if on else 352; t.d.rectangle((x - 25, y, x + 25, y + 32), fill=250); t.d.rectangle((x - 25, y + 22, x + 25, y + 32), fill=150)
    return t


def cabinet(seed, title=None):
    t = Tex(seed, 176).grit(14)
    t.d.rectangle((6, 6, 505, 434), outline=10, width=9); t.d.line((256, 8, 256, 434), fill=10, width=7)
    for x in (24, 276):
        for y in range(40, 120, 16): t.d.line((x + 30, y, x + 180, y), fill=20, width=6); t.d.line((x + 30, y + 5, x + 180, y + 5), fill=240, width=2)
        t.d.rectangle((x + 14, 146, x + 196, 412), outline=60, width=4)
    for x in (226, 286): t.d.rounded_rectangle((x - 8, 210, x + 8, 270), 6, fill=20)
    t.d.polygon([(150, 190), (98, 280), (202, 280)], fill=245, outline=8, width=7); t.d.polygon([(156, 212), (132, 248), (150, 248), (142, 272), (170, 236), (152, 236)], fill=8)
    if title: t.plate(300, title, 44, w=210, x=392)
    return t


def locker(seed):
    t = Tex(seed, 158).grit(12)
    for x in range(0, N, 128):
        t.d.rectangle((x + 4, 6, x + 123, 434), fill=t.r.randint(150, 190), outline=16, width=6)
        for y in (40, 54, 68): t.d.line((x + 34, y, x + 94, y), fill=20, width=5)
        t.d.rectangle((x + 98, 200, x + 108, 240), fill=18); t.text(x + 62, 110, str(41 + x // 128), 34, 20)
    return t


def paper(t, x, y, w, h, title, n, angle=0):
    p = Image.new('L', (w, h), 250); d = ImageDraw.Draw(p); d.rectangle((0, 0, w - 1, h - 1), outline=30, width=3)
    d.text((w // 2, 24), title, font=font(NARROW, 24), fill=0, anchor='mm')
    for i in range(n): d.line((14, 48 + i * 15, w - 14 - (i * 37) % 50, 48 + i * 15), fill=70, width=4)
    p = p.convert('LA').rotate(angle, expand=True, resample=Image.BICUBIC)
    m = Image.new('L', (w, h), 255).rotate(angle, expand=True)
    t.im.paste(p.convert('L'), (x, y), m); t.d = ImageDraw.Draw(t.im)
    return t


def rack(seed):  # what is left of the arms: a wall rack, two rifles, empty places
    t = metal(seed, False)
    t.d.rectangle((16, 60, 496, 400), fill=70, outline=16, width=6)
    for x in range(48, 490, 52):
        if t.r.random() < .3:
            t.d.polygon([(x - 4, 80), (x + 4, 80), (x + 6, 270), (x + 16, 300), (x + 18, 384), (x - 12, 384), (x - 6, 290)], fill=196, outline=8); t.d.line((x, 84, x, 260), fill=20, width=3)
        else: t.d.rectangle((x - 9, 352, x + 9, 384), fill=30)
    for y in (120, 300): t.d.rectangle((16, y, 496, y + 18), fill=226, outline=14, width=3)
    for x in range(22, 490, 52): t.d.rectangle((x - 2, 114, x + 4, 146), fill=240)
    return t


def shelf(seed):  # jars and boxes on three shelves
    t = Tex(seed, 60).grit(12)
    for y in (140, 270, 400):
        x = 14
        while x < 470:
            w, h = t.r.randint(28, 84), t.r.randint(36, 96)
            if t.r.random() < .2: x += w; continue
            c = t.r.randint(120, 235)
            if w < 46: t.d.rounded_rectangle((x, y - h, x + w, y), 8, fill=c, outline=10, width=4); t.d.rectangle((x + 3, y - h - 8, x + w - 3, y - h + 4), fill=40); t.d.rectangle((x + 6, y - h // 2 - 8, x + w - 6, y - h // 2 + 12), fill=250)
            else: t.d.rectangle((x, y - h, x + w, y), fill=c, outline=10, width=4); t.d.line((x + w // 2, y - h, x + w // 2, y), fill=60, width=4); t.d.line((x, y - h + 14, x + w, y - h + 14), fill=60, width=3)
            x += w + t.r.randint(4, 16)
        t.d.rectangle((0, y, N, y + 12), fill=225, outline=8, width=3)
    return t


# ---- floors and ceilings (square) ----
def slab(seed, base=134):
    t = Tex(seed, base, N).grit(34); t.d.rectangle((0, 0, N - 1, N - 1), outline=40, width=5); t.d.line((8, 8, N - 8, 8), fill=200, width=2)
    # A worn lip, chipped aggregate and grit at the joints.
    d,r=t.d,t.r
    for _ in range(42):
        x,y=r.randrange(N),r.choice((r.randrange(25),N-r.randrange(25)))
        if r.random()<.5: x,y=y,x
        w=r.randrange(3,14)
        d.polygon(((x-w,y),(x,y-w//2),(x+w,y+1),(x+3,y+5)),fill=r.randrange(40,106))
        d.line((x-w,y+2,x+3,y+6),fill=195,width=2)
    for _ in range(18):
        x,y=r.randrange(N),r.randrange(N)
        d.line((x,y,x+r.randrange(8,42),y-r.randrange(3,10)),fill=base+28,width=2)
    return t.cracks(3)


def station_floor(seed):
    t = Tex(seed, 60, N)
    for y in range(0, N, 128):
        for x in range(0, N, 128): t.d.rectangle((x + 3, y + 3, x + 125, y + 125), fill=(196 if (x + y) // 128 % 2 else 96) + t.r.randint(-12, 12))
    return t.grit(20).cracks(2)


def grating(seed):
    t = Tex(seed, 150, N)
    for y in range(0, N, 32):
        for x in range(0, N, 32): t.d.rectangle((x + 6, y + 6, x + 27, y + 27), fill=18)
    t.d.rectangle((0, 0, N - 1, N - 1), outline=230, width=8)
    return t


def ceiling(seed):
    t = Tex(seed, 104, N).grit(26)
    t.d.rectangle((0, 0, N, 34), fill=150); t.d.rectangle((0, 35, N, 46), fill=40); t.d.rectangle((0, 0, 34, N), fill=150); t.d.rectangle((35, 46, 46, N), fill=40)
    return t


def build():
    """name -> 512x512 uint8. Names are used by art/render.py to dress the walls."""
    T = {}
    def add(k, t): T[k] = t.out()
    add('tile0', tiles(1).stains(4)); add('tile1', tiles(2).stains(7).cracks(1))
    add('st_name', tiles(3).plate(84, 'РЕЧНАЯ', 96, w=470).stains(3)); add('st_poster', paper(paper(tiles(4), 60, 70, 170, 210, 'ВНИМАНИЕ', 9), 290, 96, 150, 180, 'СХЕМА', 8, -4).stains(3))
    add('st_days', tiles(5).stains(3).text(250, 130, 'ДЕНЬ 48', 104, 10, HAND, 5).text(270, 240, 'света нет', 70, 20, HAND, -3))
    add('brick0', brick(11).stains(5)); add('brick1', brick(12).stains(9)); add('brick2', brick(13).stains(3).cracks(3))
    add('b_pump', brick(14).plate(120, 'НАСОСНАЯ', 70).stains(4)); add('b_dog', brick(15).stains(3).text(256, 130, 'СВЕТ', 110, 248, HAND, 4).text(262, 240, 'ИХ ЗОВЁТ', 82, 248, HAND, -3))
    add('b_south', brick(16).stains(3).text(250, 120, 'УШЛИ', 110, 248, HAND, 6).text(268, 235, 'К ВОРОТАМ', 76, 248, HAND, 2))
    add('b_cable', brick(17).plate(120, 'КАБЕЛЬНАЯ', 66).stains(4)); add('b_duty', brick(18).plate(120, 'ДЕЖУРНАЯ', 66).stains(3))
    add('conc0', concrete(21).stains(6)); add('conc1', concrete(22).stains(9).cracks(3)); add('c_kv', concrete(23).stains(4).plate(170, 'КАБЕЛЬ 6 кВ', 62)); add('c_num', concrete(24).stains(6).text(256, 222, 'К-4', 190, 30, DIN))
    add('c_gate', concrete(25).stains(4).plate(150, 'ПОСТ Г-17', 62))
    add('plas0', plaster(31).stains(5)); add('plas1', paper(paper(plaster(32), 80, 60, 150, 160, 'СМЕНА 3', 7, 3), 280, 50, 170, 130, 'ПРИКАЗ', 5, -5).stains(3)); add('locker', locker(33))
    add('pump0', concrete(41).stains(14)); add('pump1', concrete(42).stains(18).cracks(2)); add('p_name', concrete(43).stains(8).plate(150, 'НАСОС 02', 60))
    add('shield0', metal(51, False).stains(4)); add('cab0', cabinet(52)); add('cab1', cabinet(53, 'ВВОД 1')); add('board_off', switchboard(False)); add('board_on', switchboard(True))
    add('post0', metal(61).stains(5)); add('post1', hazard(metal(62), 300, 360).stains(3)); add('p_stop', metal(63).plate(120, 'СТОЙ!  ЗОНА', 62).stains(3)); add('gate', gate(64))
    add('door_duty', door(71, 'ДЕЖУРНАЯ')); add('door_shield', door(72, 'ЩИТОВАЯ'))
    add('rack', rack(91)); add('shelf0', shelf(92)); add('shelf1', shelf(93)); add('c_arms', concrete(94).stains(4).plate(150, 'ОРУЖЕЙНАЯ', 62)); add('b_store', brick(95).plate(120, 'КЛАДОВАЯ', 66).stains(3))
    add('fl_station', station_floor(81)); add('fl_slab', slab(82)); add('fl_grate', grating(83)); add('fl_wet', slab(84, 92)); add('ceil', ceiling(85))
    return T


if __name__ == '__main__':
    T = build(); keys = list(T); cols = 8; s = 190
    sheet = Image.new('L', (cols * s, (len(keys) + cols - 1) // cols * s), 255)
    for i, k in enumerate(keys): sheet.paste(Image.fromarray(T[k]).resize((s - 6, int((s - 6) * .862))), (i % cols * s, i // cols * s))
    sheet.save('build/textures.png')
