"""Check the real station plans, including generated courtyards, without packaging."""
from pathlib import Path
from lupa.lua55 import LuaRuntime


def test_levels():
    lua = LuaRuntime()
    lua.execute("""
    package.path='src/?.lua'
    G,P,R=require('game'),require('place'),require('raid')
    G.new(1); G.lang=1; require('base').start()
    """)
    check=lua.eval("""function(id)
      R.go(id)
      local m, W=P.m,P.m.w
      local function solid(i) return m.cell[i]==1 end
      local function exit(i) return m.ent[i] and m.ent[i].d.exit end
      local function free(i) return exit(i) or not P.block(i) end
      local function verify(ok,i,what)
        local x,y=P.xy(i)
        assert(ok,id..' ('..x..','..y..') '..what)
      end
      for i,c in ipairs(m.cell) do
        local x=P.xy(i)
        local ns=x>0 and x<W-1 and solid(i-1) and solid(i+1)
        local ew=solid(i-W) and solid(i+W)
        if c>=2 then
          verify(ns and free(i-W) and free(i+W) or ew and free(i-1) and free(i+1),i,'blocked or unsupported passage')
        elseif exit(i) then
          verify(ns or ew,i,'gate without frame')
        end
        if (m.face[i] or ''):match('^train') then
          local function car(q) return (m.face[q] or ''):match('^train') end
          verify((x>0 and car(i-1)) or (x<W-1 and car(i+1)),i,'isolated train')
        end
        local e=m.ent[i]
        if e and e.d.prop=='bench' and not m.d.home then
          local back=P.DX[e.front]+W*P.DY[e.front]
          verify(solid(i+back) and not P.block(i-back),i,'bench facing an obstacle')
        end
      end
      for i,faces in pairs(m.rel or {}) do
        for room,name in pairs(faces) do
          local straight=false
          for d=1,4 do
            local front=P.DX[d]+W*P.DY[d]
            local side=P.DY[d]-W*P.DX[d]
            if m.room[i+front]==room and solid(i+side) and solid(i-side)
              and m.cell[i+front-side]==0 and m.cell[i+front+side]==0 then straight=true end
          end
          verify(straight and not name:find('train'),i,'misplaced relief')
        end
      end
      if m.d.parent or m.at.stairs then
        local route=P.paths(R.me(),true,W*m.h)
        for _,letter in ipairs(m.d.parent and {'A','B','Q'} or {'stairs'}) do
          local i=assert(m.at[letter])
          verify(route[i-1] or route[i+1] or route[i-W] or route[i+W],i,'unreachable '..letter)
        end
      end
      R.leave()
      assert(P.m==nil and R.p==nil)
    end""")
    stations=sorted(p.stem[3:] for p in Path('src').glob('st_*.lua'))
    yards=sorted('yard_'+s for s in lua.eval("require('surface').stairs"))
    for name in stations+yards:
        check(name)
    print(len(stations),'plans and',len(yards),'courtyards OK')


if __name__=='__main__':
    test_levels()
