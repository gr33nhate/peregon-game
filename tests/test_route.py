"""Reader emulator. Measure moving steps separately from collisions and map visits."""
from collections import Counter
from pathlib import Path
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'emu'))
from emu import Emu, Py

LUA = "local P,R,V,G=require('place'),require('raid'),require('view'),require('game'); "
PKG = Path(os.environ.get('STATION_PKG', ROOT/'build/pkg'))


def test_route():
    counts = Counter()
    line, inflate, bits = Py.line, Py.inflate, Py.set_bits

    def read(self, name, offset):
        data = line(self, name, offset)
        counts['read'] += len(data or b'')
        return data

    def unpack(self, data):
        raw = inflate(self, data)
        counts['inflated'] += len(raw)
        return raw

    def render(self, index, data, y):
        counts['writes'] += 1
        return bits(self, index, data, y)

    Py.line, Py.inflate, Py.set_bits = read, unpack, render
    try:
        e = Emu(books=False, pkg=PKG)
        for key in [('settings',), ('dev',), ('line',), ('sel','sklad'), ('depart',)]:
            e.press(*key)
        e.do(LUA + """P.st.foes={}
          local collect=ctx.gc.collect
          function ctx.gc:collect() ctx.gc.runs=ctx.gc.runs+1; collect(self) end
          ctx.gc.runs=0""")
        # One draw per action. Emu.press would also query (redraw) the old screen.
        def press(key):
            u=e.H[b'env'][b'require'](b'ui')
            z=next(t for t in u[b'hot'].values() if t[5]==key.encode())
            e.tap(int(z[1]+z[3]/2),int(z[2]+z[4]/2))
            e.ops()
        e.ops()
        for name, moves in [('walk', ['up']*18+['down']*18),('turn',['right']*12)]:
            counts.clear()
            e.do('ctx.gc.runs=0')
            for key in moves:
                x,d=e.do(LUA+'return R.p.x,R.p.d')
                press(key)
                assert (x,d)!=e.do(LUA+'return R.p.x,R.p.d')
                counts['input']+=e.costs[-1]
                counts['draw']+=e.draw_costs[-1]
            print(name,len(moves), 'GC',e.do('return ctx.gc.runs'),
                  {k:round(v/len(moves)) for k,v in counts.items()})
            if not os.getenv('STATION_BASELINE'):
                assert counts['input'] < len(moves)*(105000 if name=='walk' else 50000)
                assert counts['inflated'] < len(moves)*20000
                assert e.do('return ctx.gc.runs') < 2*len(moves)
        counts.clear()
        press('down')
        bump=counts['writes']
        press('map')
        press('zoom')
        draw=e.draw_costs[-1]
        counts.clear()
        press('back')
        press('bag')
        press('back')
        print('map',draw,'bump writes',bump,'return writes',counts['writes'])
        if not os.getenv('STATION_BASELINE'):
            assert draw<225000 and not bump and not counts['writes']
            assert e.do(LUA+'return V.stats.hits')>=8
        assert not e.problems(), e.problems()
    finally:
        Py.line,Py.inflate,Py.set_bits=line,inflate,bits


def test_changes():
    e=Emu(books=False,pkg=PKG)
    for k in [('settings',), ('dev',), ('line',), ('sel','sklad'), ('depart',)]:
        e.press(*k)
    def render(code):
        e.do(LUA+code+';V.show(R.view())')
        return next(data[0].tobytes() for data in e.images.values() if data[0].shape==(416,480))
    closed=render("P.st.foes={};R.p.x,R.p.y,R.p.d=4,8,1")
    opened=render("P.st.open[P.K[R.ahead(1)]]=true")
    assert closed!=opened
    assert render("P.st.open={}")==closed
    bin0=render("R.p.x,R.p.y,R.p.d=3,9,2")
    bin1=render("P.st.damage={[P.K[R.ahead(1)]]=1}")
    assert bin0!=bin1
    assert render("P.st.damage={}")==bin0
    empty=render("R.p.x,R.p.y,R.p.d=1,10,2")
    enemy=render("P.st.foes={{hp=6,k='dog',i=R.ahead(2),al=0}}")
    assert enemy!=empty
    assert render('P.st.foes={}')==empty
    assert render("G.S.hero.hand='knife'")!=empty


def test_enemy_routes():
    e=Emu(books=False,pkg=PKG)
    for k in [('settings',), ('dev',), ('line',), ('sel','sklad'), ('depart',)]:
        e.press(*k)
    e.do(LUA+"""
        local paths, calls=P.paths,0
        P.paths=function(...) calls=calls+1; return paths(...) end
        R.p.x,R.p.y,R.p.d=1,10,2
        local dog={hp=6,k='dog',al=0,i=P.i(12,10)}
        local listener={hp=14,k='listener',al=0,i=P.i(5,10)}
        P.st.foes={dog,listener,{hp=4,k='rats',al=0,i=P.i(8,10)}}
        R.play('wait')
        assert(calls==0 and dog.al==0 and listener.al==0)
        dog.i=P.i(7,10)
        R.play('up')
        assert(calls==1 and dog.al==9 and listener.al==9)
        assert(dog.i==P.i(6,10) and listener.i==P.i(4,10))
    """)


if __name__=='__main__':
    test_route()
    if not os.getenv('STATION_BASELINE'):
        test_changes()
        test_enemy_routes()
