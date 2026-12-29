"""The view of every station for the map of the line -> art/post/*.png:  .venv/bin/python art/postcards.py
The game itself draws them in the emulator, so build it first; tools/build.py packs what lies in art/post.
PLACES: where to stand and how to look; what is not given is chosen by itself: a deep view with many things in it."""
import multiprocessing as mp, pathlib, sys
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'emu')]
from emu import Emu  # noqa: E402
IDS = ('sklad', 'rechnaya', 'uzlovaya', 'klinika', 'botanika', 'kazarma', 'arsenal', 'zarechnaya', 'prospekt', 'depo', 'konechnaya')
PLACES = {}
TOP, HIGH = 128, 150


def view(id):
    e = Emu(books=False, heap=64 << 20); e.press('new'); e.press('face', 1); e.press('take', 'fitter'); e.press('skip')
    r = e.do((b"""local G,R,P,V=require('game'),require('raid'),require('place'),require('view'); require('base').start(); G.S.hero.bag={{'mask',1}}; R.go('""" + id.encode() + b"""')
      local best,at=-1 """ + (b"at={%d,%d,%d}" % PLACES[id] if id in PLACES else b"""
      for i in pairs(P.m.cell) do local x,y=P.xy(i); if P.m.cell[i]==0 and not P.block(i) and not P.m.ent[i] then for d=1,4 do
        R.p.x,R.p.y,R.p.d=x,y,d; local n=0; for f=1,5 do local q=R.ahead(f); if not q or P.wall(q) then break end; n=n+1 end
        if n>=4 then local l=R.view(); local s,kinds=0,{}; for _,e in ipairs(l.list) do local k=e[1]:match('^%a+'); if e[2]>=2 and math.abs(e[3])<=e[2] then s=s+(kinds[k] and .3 or 2)*(e[2]==1 and 0 or 1); kinds[k]=true end end
          if s>best then best,at=s,{x,y,d} end end end end end""") + b"""
      R.p.x,R.p.y,R.p.d=at[1],at[2],at[3]; local l=R.view(); l.hand=nil; V.show(l); return at[1]..','..at[2]..','..at[3]""").decode())
    img = max((v for v in e.images.values() if v[0].shape == (416, 480)), key=lambda v: v[0].shape); a = np.where(img[0], 0, 255).astype('u1')
    return id, r.decode() if isinstance(r, bytes) else r, a[TOP:TOP + HIGH]


if __name__ == '__main__':
    out = ROOT / 'art/post'; out.mkdir(exist_ok=True)
    with mp.Pool(6) as pool: L = pool.map(view, IDS, 1)
    s = Image.new('L', (480 * 2 + 8, (HIGH + 6) * 6), 128)
    for n, (id, at, a) in enumerate(L): Image.fromarray(a).convert('1').save(out / f'{id}.png'); s.paste(Image.fromarray(a), (n % 2 * 488, n // 2 * (HIGH + 6))); print(id, at)
    s.save(ROOT / 'build/postcards.png')
