"""Experience on the screen: the trip with a knife and with a gun, a kill, the hero, perks -> build/skills.png:  .venv/bin/python emu/skills.py"""
import tour as T

b, e = T.start(); L = []; shot = lambda: L.append(e.shot())
lua = lambda s: e.do("local G, R, P = require('game'), require('raid'), require('place'); local h = G.S.hero; " + s)
def kill(arm):  # one enemy right in front, one blow
    lua(f"h.hand = '{arm}'; h.force, h.shoot, h.xf, h.xs = 1, 1, 11, 11; local f = P.st.foes[1]; local i = R.ahead(1); f.i, f.hp, f.al, f.k = i, 1, 9, 'raider'")
    e.press('right'); e.press('left'); shot(); e.press('hit' if arm == 'knife' else 'fire'); shot()
b.press('line'); e.press('sel', 'sklad'); e.press('depart')
while not any(z[0] == 'up' for z in e.zones()): e.press(*[(z[0],) if z[1] is None else (z[0], z[1]) for z in e.zones()][-1])
kill('knife'); kill('pistol'); e.press('menu'); e.press('hero'); shot()
lua("h.due = { 'force:1' }"); print(T.sheet(L, 'skills.png', 5, .7))
