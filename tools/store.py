"""Everything the store asks for, from the real screens of the build:  .venv/bin/python tools/store.py
store/en and store/zh: promo_1..4.png (720 x 1200, the reader on light grey with a real screen in it) and screen_1..6.png (480 x 800); store/icon_512.png.
For the form in the Developer Center: form_1..4.png (1440 x 2400) and store/cover_1200.png (1200 x 675).
The sizes and the rules are in docs/xtapp-docs.en.md, "Store assets". The words of the listing are in store/en.md and store/zh.md, written by hand."""
import json, multiprocessing as mp, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / p) for p in ('emu', 'tests', 'art', 'tools')]
FACE = {'en': '/System/Library/Fonts/Supplemental/Arial Black.ttf', 'zh': '/System/Library/Fonts/Hiragino Sans GB.ttc'}
SAY = {'en': ['A trip through a dead metro', 'Every step is a turn', 'Your station, your people', 'Twelve stations, one line'],
       'zh': ['穿越死寂的地铁', '每一步都是一个回合', '你的车站，你的居民', '一条线路，十二座车站']}


def screens(code):  # the title, a fight, the base, the map of the line, a room of the base, the bag
    import bot as B
    b = B.Bot('line', 11, locale=code); out = {}; first = b.e.shot(); look = b.look
    class Done(Exception): pass
    def watch():
        z = look()
        if 'fight' not in out and b.name() == 'raid':
            q = b.e.do("local R = require('raid'); local f, n = R.aim(); if f and f.k == 'dog' and n <= 3 and not R.outside() then return n end")
            if q and q <= 2: out['fight'] = b.e.shot(); raise Done
        return z
    b.look = watch
    try: b.play()
    except Done: pass
    from emu import Emu
    e = Emu(books=False, locale=code); e.press('settings'); e.press('dev')
    e.do("local b = require('game').S.base; b.food, b.water, b.meds, b.parts, b.elec = 24, 19, 6, 31, 8; require('game').S.hero.hand = 'pump'")
    base = e.shot(); e.press('line'); e.press('sel', 'zarechnaya'); line = e.shot(); e.press('depart'); walk = e.shot(); e.press('bag'); bag = e.shot()
    bad = b.e.problems() + e.problems(); assert not bad and 'fight' in out, bad[:4]
    return code, [first, out['fight'], base, line, walk, bag]


def reader(screen, z=1):  # the front of the reader: a dark body, the screen, the round key under it
    k = 2; w, h = 560, 984; im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * k - 1, h * k - 1), 46 * k, fill=(58, 59, 62, 255)); d.rounded_rectangle((3 * k, 3 * k, (w - 3) * k, (h - 3) * k), 43 * k, fill=(24, 25, 27, 255))
    d.rounded_rectangle((34 * k, 44 * k, (w - 34) * k, 856 * k), 8 * k, fill=(16, 16, 17, 255)); d.ellipse(((w / 2 - 34) * k, 886 * k, (w / 2 + 34) * k, 954 * k), fill=(34, 35, 38, 255), outline=(60, 61, 65, 255), width=2 * k)
    if z > 1: screen = screen.resize((480 * z, 800 * z), Image.NEAREST)
    im = im.resize((w * z, h * z), Image.LANCZOS); g = np.asarray(screen.convert('L'), float)[..., None] / 255
    im.paste(Image.fromarray((np.array([26, 26, 28]) * (1 - g) + np.array([238, 238, 233]) * g).astype('u1')), (40 * z, 50 * z)); return im


def promo(screen, words, code, z=1):  # z=2 is the 1440 x 2400 of the listing form
    W, H = 720 * z, 1200 * z; y, x = np.mgrid[:H, :W]; v = 238 - 16 * (y / H) - 10 * np.hypot(x / W - .5, y / H - .4)
    im = Image.fromarray(np.repeat(v[..., None], 3, 2).astype('u1')).convert('RGBA'); r = reader(screen, z); at = (80 * z, 158 * z)
    s = Image.new('RGBA', im.size, (0, 0, 0, 0)); s.paste((0, 0, 0, 120), (at[0] + 6 * z, at[1] + 26 * z), r.split()[3]); im.alpha_composite(s.filter(ImageFilter.GaussianBlur(24 * z))); im.alpha_composite(r, at)
    d = ImageDraw.Draw(im); size = 44 * z
    while (f := ImageFont.truetype(FACE[code], size, index=2 if code == 'zh' else 0)).getlength(words) > 620 * z: size -= 1
    d.text((W / 2, 88 * z), words, font=f, fill=(28, 28, 30), anchor='mm'); return im.convert('RGB')


def paint(g, warm):  # grey to colour: cold walls, warm light
    at = np.array([0, .25, .6, 1.]); tint = lambda *c: np.stack([np.interp(g, at, [q[i] for q in c]) for i in range(3)], -1)
    return tint((6, 9, 14), (24, 44, 56), (74, 116, 128), (190, 214, 210)) * (1 - warm) + tint((10, 7, 6), (92, 44, 18), (232, 138, 44), (255, 240, 200)) * warm


def cover():  # 1200 x 675 for the listing form
    import comics
    p = comics.Pic(4); comics.tunnel(p, 480, 520, 66, 9, True, 230); p.glow(480, 520, 330, 200); p.fig('man_hero', 480, 900, 520, flat=0, edge=235)
    w = p.im.width; k = w / 960 if w > 1000 else 1; h = int(960 * k * 675 / 1200); top = int(330 * k); im = p.im.convert('L').crop((0, top, int(960 * k), top + h))
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)).resize((1200, 675), Image.LANCZOS), float) / 255
    y, x = np.mgrid[:675, :1200]; warm = np.clip(1.25 - np.hypot(x - 600, y - 237) / 460, 0, 1)[..., None]; a = np.clip(paint(g, warm), 0, 255)
    im = Image.fromarray(a.astype('u1')); d = ImageDraw.Draw(im)
    for words, code, size, at in (('LAST', 'en', 74, (235, 520)), ('STATION', 'en', 74, (235, 600)), ('终点站', 'zh', 92, (960, 560))):
        f = ImageFont.truetype(FACE[code], size, index=2 if code == 'zh' else 0); d.text(at, words, font=f, fill=(255, 244, 214), anchor='mm', stroke_width=6, stroke_fill=(8, 9, 12))
    return im


def icon():  # the tunnel of the title in colour: warm light at the end, cold walls
    import comics
    p = comics.Pic(4); comics.tunnel(p, 480, 520, 66, 9, True, 230); p.glow(480, 520, 330, 200); p.fig('man_hero', 480, 900, 520, flat=0, edge=235)
    g = np.asarray(p.im.convert('L').crop((60, 60, 900, 900)).filter(ImageFilter.GaussianBlur(1.2)).resize((1024, 1024), Image.LANCZOS), float) / 255
    y, x = np.mgrid[:1024, :1024] / 1024 - .5; warm = np.clip(1.25 - np.hypot(x, y) * 2.4, 0, 1)[..., None]; a = paint(g, warm)
    m = Image.new('L', (1024, 1024), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 1023, 1023), 230, fill=255)
    im = Image.fromarray(np.clip(a, 0, 255).astype('u1')).convert('RGBA'); im.putalpha(m); return im.resize((512, 512), Image.LANCZOS)


if __name__ == '__main__':
    out = ROOT / 'store'; out.mkdir(exist_ok=True); icon().save(out / 'icon_512.png'); cover().save(out / 'cover_1200.png')
    with mp.Pool(2) as pool:
        for code, shots in pool.imap_unordered(screens, ('en', 'zh')):
            (out / code).mkdir(exist_ok=True)
            for i, s in enumerate(shots, 1): s.save(out / code / f'screen_{i}.png')
            for i, s in enumerate(shots[:4]): promo(s, SAY[code][i], code).save(out / code / f'promo_{i + 1}.png')
            for i, s in enumerate(shots[:4]): promo(s, SAY[code][i], code, 2).save(out / code / f'form_{i + 1}.png')
            print(code, 'is ready')
