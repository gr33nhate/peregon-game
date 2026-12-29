"""Source-only check. Run from project root with .venv/bin/python tests/test_ranges.py."""
import sys
sys.path.insert(0,'art')
from lupa.lua55 import LuaRuntime
import actors, atlas, comics


def test_ranges():
    sprites,_,_ = actors.build()
    faces = comics.faces()
    for key in atlas.HEROES:
        for mood in actors.MOODS:
            assert faces[key+mood].shape == (208,480)
    lua = LuaRuntime()
    lua.globals().pictures = lua.table_from({k:True for k in sprites} | {'face_'+k:True for k in faces})
    lua.execute("""
    package.path='src/?.lua'
    assert(loadfile('src/index.lua')); assert(loadfile('src/view.lua'))
    local G,P,R,B = require('game'),require('place'),require('raid'),require('base')
    G.new(5); G.lang=1; B.start()
    local variants = {}
    for _,id in ipairs{'arsenal','uzlovaya','prospekt','kazarma','botanika','rechnaya','zarechnaya','depo'} do
      P.enter(id)
      for _,q in ipairs(P.st.foes) do if q.skin then variants[q.skin]=q.k end end
    end
    local saved = {}
    P.store=function(id,st) saved[id]=st end
    P.fetch=function(id) return saved[id] end
    R.go('sklad')
    local i=P.i(10,9)
    local function clear()
      for x=4,16 do for y=3,15 do
        local n=P.i(x,y); P.m.cell[n]=0; P.m.ent[n]=nil
      end end
    end
    clear()
    local function stand(d,f)
      R.p.x,R.p.y,R.p.d=10-P.DX[d]*f,9-P.DY[d]*f,d
    end
    local function check(key)
      for _,pic in ipairs(R.view().list) do
        if pic[3]==0 and pic[1]==key then assert(pictures[key],key); return end
      end
      error('absent '..key)
    end
    local function spawn(k,skin)
      local q={k=k,skin=skin,i=i,hp=P.hp(k),al=0,c='?'}
      P.st.foes={q}; P.st.drop=nil; P.st.left=nil; stand(1,1)
      return q
    end
    local function cycle(k,skin)
      local q=spawn(k,skin)
      local name=skin or R.FOES[k].pic or k
      if skin and R.FOES[k].man then
        local _,talk=R.act(); local pic=talk().pic
        assert(pic=='face_'..skin and pictures[pic],name)
      end
      for f=1,5 do
        stand(1,f); q.am=nil; check(name..f)
        q.am=true
        local low=f>=3 and (skin=='sniper' or skin=='shield' or skin=='bandit' or skin=='ranger')
        check(name..(low and '_low' or '_b')..f)
      end
      R.die(q,'kill')
      assert(not P.foe(i) and not P.block(i))
      for d,v in ipairs{'front','side','back','side'} do
        for f=1,5 do stand(d,f); check('down_'..(skin or k)..'_'..v..f) end
      end
      stand(1,1); R.play('up'); assert(P.i(R.p.x,R.p.y)==i)
      R.play('up'); assert(R.p.y==8)
    end
    for k in pairs(R.FOES) do cycle(k) end
    local n=0
    for skin,k in pairs(variants) do cycle(k,skin); n=n+1 end
    assert(n==16,n)
    R.die(spawn('raider','hose'),'spare'); check('bag1')
    P.st.foes={}; check('down_raider_side1')
    R.die(spawn('raider','veil'),'kill')
    local _,search=R.act(); search(); assert(not P.st.drop[P.K[i]])
    check('down_veil_front1')
    R.leave(); R.go('sklad'); clear(); stand(3,1); check('down_veil_back1')
    """)


if __name__=='__main__':
    test_ranges()
    print('OK: 22 encounters, 5 distances, 4 directions, passage, loot and revisit')
