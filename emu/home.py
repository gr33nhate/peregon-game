"""The home station in pictures: empty and built, the rooms, the walk -> build/home.png:  .venv/bin/python emu/home.py"""
import tour as T

b, e = T.start(); L = []; shot = lambda: L.append(e.shot())
shot(); e.press('mod', 'library'); shot(); e.press('back'); e.press('walk')
def at(x, y, d): e.do(f"local R = require('raid'); R.p.x, R.p.y, R.p.d = {x}, {y}, {d}; require('place').look({x}, {y}, {d})"); e.press('right'); e.press('left'); shot()
for q in ((15, 13, 1), (3, 13, 1), (3, 8, 1), (3, 4, 1), (9, 4, 1), (15, 4, 1), (15, 9, 1), (9, 13, 1), (9, 9, 1), (4, 3, 4)): at(*q)
e.press('map'); shot(); e.press('back'); at(14, 2, 1); e.press('act'); shot()
print(T.sheet(L, 'home.png', 5, .62))
