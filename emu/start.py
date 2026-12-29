"""The beginning and the troubles: four pasts, the goal on the map, a way of one's own, a riot -> build/start.png:  .venv/bin/python emu/start.py"""
import tour as T
from emu import Emu

e = Emu(); L = []; shot = lambda: L.append(e.shot()); lua = lambda s: e.do("local G, R, P, B = require('game'), require('raid'), require('place'), require('base'); local h, b = G.S.hero, G.S.base; " + s)
e.press('new'); e.press('face', 1); shot(); e.press('take', 'loader'); e.press('skip')
b, e = T.start()
lua("G.S.dev = nil; h.pk = {}; h.bag = {}; h.force, h.mech, h.talk, h.shoot = 2, 0, 0, 0; h.past = 'loader'; h.xf, h.xs, h.xm, h.xt = 20, 0, 0, 0; G.S.fl = {}")
e.press('line'); shot(); lua("G.S.fl = { done_sklad = true, done_rechnaya = true, pass = true, been_sklad = true, been_rechnaya = true, been_uzlovaya = true, done_uzlovaya = true }"); e.press('back'); e.press('line'); shot(); lua("G.S.fl = {}")
e.press('sel', 'sklad'); e.press('depart')
while not any(z[0] == 'up' for z in e.zones()): e.press(*[(z[0],) if z[1] is None else (z[0], z[1]) for z in e.zones()][-1])
lua("local x, y = P.xy(P.letter('E')); R.p.x, R.p.y, R.p.d = x - 1, y, 2"); e.press('right'); e.press('left'); shot(); e.press('act'); shot(); e.press('pick', 1); shot()
e.press('pick', 1); lua("local x, y = P.xy(P.letter('A')); R.p.x, R.p.y, R.p.d = x + 1, y, 4"); e.press('right'); e.press('left'); lua("b.low, b.riot, b.mood, b.food = 3, 1, 8, 20"); e.press('act'); shot(); e.press('next'); shot(); e.press('pick', 2); shot()
while not any(z[0] == 'rest' for z in e.zones()): e.press(*[(z[0],) if z[1] is None else (z[0], z[1]) for z in e.zones()][-1])
lua("b.low, b.mood = 2, 22; for _, f in pairs(b.folk) do f.op = 0 end; B.picture()"); shot(); e.press('folk'); shot()
print(T.sheet(L, 'start.png', 6, .66))
