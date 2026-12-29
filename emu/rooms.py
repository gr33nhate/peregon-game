"""The same rooms on foot: nothing built, the first thing, everything -> build/rooms_walk.png:  .venv/bin/python emu/rooms.py"""
import tour as T

SPOTS = dict(radio=(3, 4, 1), library=(9, 4, 1), clinic=(15, 4, 1), power=(3, 9, 1), shop=(15, 9, 1), water=(3, 14, 1), kitchen=(9, 14, 1))
b, e = T.start(); rows = []
def at(x, y, d): e.do(f"local R = require('raid'); R.p.x, R.p.y, R.p.d = {x}, {y}, {d}; require('place').look({x}, {y}, {d})"); e.press('right'); e.press('left'); return e.shot().crop((0, 48, 480, 464))
for lvl, mask in ((0, 0), (1, 1), (3, 7)):
    e.press('folk'); e.do(f"local b = require('game').S.base; for _, m in pairs(b.mods) do m[1], m[2], m[3] = {lvl}, {90 if lvl else 0}, {mask} end"); e.press('back'); top = e.shot().crop((0, 104, 480, 520)); e.press('walk')
    rows += [top] + [at(*s) for s in SPOTS.values()]
    e.do("local R = require('raid'); R.p.x, R.p.y, R.p.d = 15, 14, 3; require('place').look(15, 14, 3)"); e.press('right'); e.press('left')
    e.press('menu'); e.press(*next((z[0],) if z[1] is None else (z[0], z[1]) for z in e.zones() if z[0] in ('dev',))); e.press('day')
    while not any(z[0] == 'folk' for z in e.zones()): e.press(*[(z[0],) if z[1] is None else (z[0], z[1]) for z in e.zones()][-1])
from PIL import Image
im = Image.new('L', (8 * 486, 3 * 422), 128)
for i, r in enumerate(rows): im.paste(r.convert('L'), (i % 8 * 486, i // 8 * 422))
im.resize((im.width * 5 // 10, im.height * 5 // 10), Image.LANCZOS).save('build/rooms_walk.png'); print(im.size)
# close: what one sees inside the rooms when everything is there, and one empty room
NEAR = dict(radio=(2, 2, 4), radio2=(3, 3, 1), library=(9, 3, 1), library2=(8, 3, 4), clinic=(15, 3, 1), power=(4, 7, 4), power2=(3, 8, 1), shop=(15, 8, 1), water=(4, 12, 4), water2=(3, 13, 1), kitchen=(9, 13, 1), hall=(9, 9, 1))
def near(mask):
    e.press('folk'); e.do(f"local b = require('game').S.base; for _, m in pairs(b.mods) do m[1], m[2], m[3] = {bin(mask).count('1')}, 90, {mask} end"); e.press('back'); e.press('walk'); return [at(*s) for s in NEAR.values()]
l = near(7); im = Image.new('L', (4 * 486, 3 * 422), 128)
for i, r in enumerate(l): im.paste(r.convert('L'), (i % 4 * 486, i // 4 * 422))
im.save('build/rooms_near.png')
