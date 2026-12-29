"""The world and the story hold together:  .venv/bin/python tests/test_world.py
Flags that are asked for are set somewhere; the plates lead to a thing that can be reached; the talk at the end can be put off;
a woman is spoken to as a woman; nobody who is gone speaks; a base can always be repaired."""
import concurrent.futures as cf, glob, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'emu')]
from emu import Emu  # noqa: E402
LUA = "local G,R,P,B,V,Sg=require('game'),require('raid'),require('place'),require('base'),require('view'),require('signs'); "
IDS = 'sklad rechnaya uzlovaya klinika botanika kazarma arsenal zarechnaya prospekt depo konechnaya'.split()


def start(face=1, **kw):
    e = Emu(books=False, heap=8 << 20, **kw); e.press('new'); e.press('face', face); e.press('take', 'fitter'); e.press('skip')
    e.do(LUA + "B.start(); G.S.day=9"); return e


def flags():
    a = ''.join(open(f).read() for f in glob.glob(str(ROOT / 'src/*.lua')))
    made = set(re.findall(r"G\.set\('(\w+)'", a)) | set(re.findall(r"\.fl\.(\w+)\s*=[^=]", a))
    asked = set(re.findall(r"G\.is\('(\w+)'", a)) | set(re.findall(r"S\.fl\.(\w+)", a))
    made |= {'been_' + i for i in IDS}
    assert not asked - made, ('asked but never set', sorted(asked - made))
    story = open(ROOT / 'src/story.lua').read(); diary = set(re.findall(r"G\.diary\('(\w+)'\)", a)); known = set(re.findall(r"[{,]\s*(\w+) = \{ '", story)) | {'end'}
    assert not diary - known, ('no words in the diary', sorted(diary - known))
    return f'{len(asked)} flags, {len(diary)} pages of the diary'


def reach(id):  # from the start of a station to every letter with something to do, all doors taken as open
    e = start(); r = e.do(LUA + """R.go('""" + id + """'); local m=P.m; local far,list,n={},{R.me()},1; far[R.me()]=true
      while list[n] do local q=list[n]; for _,s in ipairs{1,-1,m.w,-m.w} do local z=q+s; local c=m.cell[z]
        if c and not far[z] then far[z]=true; local d=P.ent(z); if (c==0 or c==2 or c==3 or c==4) and not (d and d.prop and not d.gun and not d.item and P.block(z)) then list[#list+1]=z end end end; n=n+1 end
      local bad,k={},0; for i,q in pairs(m.ent) do local d=q.d; if d.exit or d.npc or d.act or d.item or d.gun or type(d.loot)=='table' then k=k+1; if not far[i] then bad[#bad+1]=q.c end end end
      return k..'|'..table.concat(bad,' ')""")
    r = r.decode() if isinstance(r, bytes) else r; n, bad = r.split('|'); assert not bad, (id, 'cannot be reached', bad); return int(n)


def signs(id):  # at the first step there is an aim, and the plates know the way to it
    e = start(); r = e.do(LUA + """R.go('""" + id + """'); local a=Sg.at(); local g=G.L(R.goal()); return (a and 'yes' or 'no')..'|'..g..'|'..tostring(a and Sg.way(R.p.x,R.p.y,R.p.d))""")
    r = r.decode() if isinstance(r, bytes) else r; a, g, w = r.split('|'); assert a == 'yes' and len(g) > 5 and w in '1234', (id, r); return g


def gender():
    out = {}
    for f in (1, 3):
        e = start(f); out[f] = e.do(LUA + "return G.L(require('story').ENDS.quiet[2])")
    a, b = (x.decode() if isinstance(x, bytes) else x for x in (out[1], out[3]))
    assert 'вернулся один' in a and 'вернулась одна' in b and '|' not in a + b, (a, b)
    a = ''.join(open(f).read() for f in glob.glob(str(ROOT / 'src/*.lua')))
    e = start(3)
    for t in set(re.findall(r"'((?:[^'\\\n]|\\.)*\{[^{}'|]*\|[^{}'|]*\}(?:[^'\\\n]|\\.)*)'", a)): assert re.search('[а-я]', t), t
    return 'both'


def later():  # Vera: the talk about the end can be put off
    e = start(); e.do(LUA + "R.go('konechnaya'); P.st.used[P.K[P.m.at.Q]]=true; P.st.read=true")
    n = e.do(LUA + "local t=P.m.ent[P.m.at.V].d.talk(); local q=t.o[#t.o]; return #t.o..(q.f and 'f' or '')..(q.to and 't' or '')")
    n = n.decode() if isinstance(n, bytes) else n; assert n == '4', n
    s = e.do(LUA + "P.st.used={}; local t=P.m.ent[P.m.at.V].d.talk(); return G.L(t.t,t.p)"); s = s.decode() if isinstance(s, bytes) else s; assert '9-й день' in s, s
    return 'yes'


def events():  # every event of the base runs with everybody at home and with nobody but the first three, without Gleb Petrovich too
    e = start(); n = e.do(LUA + """local n=0; G.S.fl.letter=true; G.S.fl.forgave='mark'
      for turn=1,3 do
        if turn==1 then for id in pairs(B.FOLK) do B.join(id,true) end elseif turn==2 then for id in pairs(B.FOLK) do if id~='mark' then G.S.base.folk[id]=nil end end else for _,id in ipairs(B.list()) do G.S.base.folk[id]=nil end end
        for id,ev in pairs(B.EVENTS) do ev.w(G.S.base); if ev.w(G.S.base)>0 or turn==1 then
          local t=ev.run(); if t then n=n+1; local s=type(t.t)=='function' and t.t() or t.t; s=G.L(s,t.p)
            if turn>1 and (s:find('Глеб') or t.who=='gleb') then error(id..' speaks for one who is gone') end
            for _,o in ipairs(t.o) do if o.c then o.c() end; local x=G.L(o.t,t.p); if turn>1 and x:find('Глеб') and o.c and o.c() then error(id..' '..x) end end end end end
      end return n""")
    return f'{n} events'


def repair():  # thirty days with nothing brought home and every hand at a post, the worst case: parts still come in, one in two days
    e = start(); n = e.do(LUA + "G.S.base.parts=0; G.S.base.elec=0; for _=1,30 do G.S.base.food=40; G.S.base.water=40; G.S.base.mood=60; B.day(true) end; return G.S.base.parts*100+G.S.base.elec")
    assert n // 100 >= 15 and n % 100 >= 3, n; return f'{n // 100} parts, {n % 100} electronics in 30 days'


JOBS = [('flags', flags, ()), ('gender', gender, ()), ('later', later, ()), ('events', events, ()), ('repair', repair, ())] + [('reach ' + i, reach, (i,)) for i in IDS + ['intro']] + [('signs ' + i, signs, (i,)) for i in IDS]
if __name__ == '__main__':
    bad = 0
    with cf.ProcessPoolExecutor(6) as pool:
        for name, job in [(n, pool.submit(f, *a)) for n, f, a in JOBS]:
            try: print('ok  ', name, job.result())
            except Exception as x: bad += 1; print('FAIL', name, str(x)[:600])
    print(f'{len(JOBS) - bad} of {len(JOBS)} passed'); sys.exit(bad > 0)
