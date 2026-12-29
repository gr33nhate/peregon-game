"""Every weapon in the game itself: held, at the moment of a shot, on a dark and on a light station -> build/hands.png:  .venv/bin/python emu/hands.py"""
import tour as T
from PIL import Image

b, e = T.start(); A, F, D = [], [], []; lua = lambda s: e.do("local G, R, P = require('game'), require('raid'), require('place'); local h = G.S.hero; " + s)
def go(s):
    e.press('line'); e.press('sel', s); e.press('depart')
    while not any(z[0] == 'up' for z in e.zones()): e.press(*[(z[0],) if z[1] is None else (z[0], z[1]) for z in e.zones()][-1])
crop = lambda im: im.crop((0, 48, 480, 464)) if im.size == (480, 800) else im.crop((0, im.size[1] * 48 // 800, im.size[0], im.size[1] * 464 // 800))
GUNS = ('knife', 'pistol', 'double', 'pump', 'rifle')
go('sklad')
for g in GUNS: lua(f"h.hand = '{g}'"); e.press('right'); e.press('left'); A.append(crop(e.shot())); e.press('hit' if g == 'knife' else 'fire'); F.append(crop(e.shot()))
e.press('menu'); e.press('dev'); e.press('day')
while not any(z[0] == 'line' for z in e.zones()): e.press(*[(z[0],) if z[1] is None else (z[0], z[1]) for z in e.zones()][-1])
go('klinika')
for g in GUNS: lua(f"h.hand = '{g}'"); e.press('right'); e.press('left'); D.append(crop(e.shot()))
w, h = A[0].size; im = Image.new('L', (5 * (w + 6), 3 * (h + 6)), 128)
for r, l in enumerate((A, F, D)):
    for c, q in enumerate(l): im.paste(q.convert('L'), (c * (w + 6), r * (h + 6)))
im.save(T.ROOT / 'build/hands.png') if hasattr(T, 'ROOT') else im.save('build/hands.png'); print(im.size)
