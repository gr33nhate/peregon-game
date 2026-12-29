"""Exercise station state directly against source Lua without packaging."""
from lupa.lua55 import LuaRuntime


def test_objects():
    LuaRuntime().execute("""
    package.path='src/?.lua'
    assert(loadfile('src/view.lua'))
    local G,P,R,B=require('game'),require('place'),require('raid'),require('base')
    G.new(5); G.lang=1; B.start()
    local seen,count={},0
    local saved={}
    P.store=function(id,st) saved[id]=st end
    P.fetch=function(id) return saved[id] end
    for _,id in ipairs{'intro','sklad','depo','kazarma','prospekt','klinika'} do
      R.go(id)
      local m=P.m
      for i,e in pairs(m.ent) do
        if e.c:match('[?@%^*|<>]') then
          seen[e.d.prop]=true; count=count+1
          -- A new obstacle must have a local detour between all free neighbours.
          local start,adj=nil,{}
          for d=1,4 do
            local j=i+P.DX[d]+P.DY[d]*m.w
            if not P.block(j) then start=j; adj[j]=true end
          end
          assert(start,id..i)
          local far=P.paths(start,true,999)
          for j in pairs(adj) do assert(far[j],id..' blocked at '..i) end
        end
      end
      R.leave()
    end
    assert(seen.bin and seen.tv and seen.extinguisher and seen.chair and seen.fan)
    R.go('sklad')
    P.st.foes={}
    local i=P.i(4,9)
    local function stand(d,f)
      R.p.x,R.p.y,R.p.d=4-P.DX[d]*f,9-P.DY[d]*f,d
    end
    local function check(key)
      for _,pic in ipairs(R.view().list) do
        if pic[1]==key and pic[3]==0 then return end
      end
      error('missing '..key)
    end
    G.give('pistol',6,100); G.S.hero.hand='pistol'
    stand(2,1)
    assert(P.block(i))
    R.play('fire'); assert(P.damage(i)==1 and P.block(i))
    R.play('fire'); assert(P.damage(i)==2 and not P.block(i))
    local function around()
      for d,key in ipairs{'bin_side_ruin','bin_ruin','bin_left_ruin','bin_rear_ruin'} do
        for f=1,3 do stand(d,f); check(key..f) end
      end
    end
    around()
    R.leave(); R.go('sklad'); around()
    stand(2,1); R.play('up'); assert(P.i(R.p.x,R.p.y)==i)
    local m=P.m
    G.give('hammer',1)
    local soft={tree=true,pine=true,birch=true,shrub=true,plants=true,
                crate=true,table=true,chair=true,bench=true}
    for k in pairs(P.SOLID) do
      m.ent[i]={d={prop=k},front=1,c='?'}
      P.st.damage={}; P.st.fall={}; P.st.gone={}; P.st.used={}
      for level,stage in ipairs{'','_hit','_ruin'} do
        for d,angle in ipairs{'','_left','_rear','_side'} do
          for f=1,3 do stand(d,f); check(k..angle..stage..f) end
        end
        if level<3 then
          stand(1,1)
          if not soft[k] then
            assert(R.play('hit').wall=='scratch' and P.damage(i)==level-1,k)
            assert(R.can_hammer())
            R.play('hammer')
          else R.play('hit') end
          assert(P.damage(i)==level,k)
        end
      end
    end
    m.ent[i]={d={prop='barrel'},front=1,c='b'}
    m.ent[i+1]={d={prop='barrel'},front=1,c='b'}
    P.st.damage={}; P.st.gone={}; stand(1,2)
    G.gun('pistol')[3]=4
    assert(not R.play('fire').blast)
    assert(R.play('fire').blast and P.damage(i+1)==2)
    check('barrel_ruin2')
    print(count,'placements, 24 objects, all directions and damage levels, saved fall and chain blast OK')
    """)


if __name__=='__main__': test_objects()
