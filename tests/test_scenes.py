"""Exercise the actual Lua viewer in memory, without writing a package."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from lupa.lua55 import LuaRuntime
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import build


def test_scenes():
    pics=build.pictures()
    files,index=build.data(pics)
    print(len(pics),'graphics;',len(files),'data segments;',len(index),'index bytes')
    runtime=LuaRuntime(encoding=None)
    runtime.globals().picture=lambda k:pics[k.decode()][0]
    runtime.globals().catalog=runtime.execute(index.encode())
    runtime.execute(b"""
    package.path='src/?.lua'
    package.loaded.pics=catalog
    G=require('game'); G.new(5); G.lang=1; require('base').start()
    P=require('place'); R=require('raid'); V=require('view')
    V.load=picture
    V.open({gc={collect=function() end,count=function() return 0 end},layers={create=function()
      return {set_bits=function(_,bits,y) assert(#bits==960); screen[y//16+1]=bits; return true end}
    end}})
    function capture(x,y,d)
      R.p.x,R.p.y,R.p.d=x,y,d
      screen={}
      local scene=R.view()
      scene.hand=nil
      V.show(scene)
      return table.concat(screen)
    end
    for _,id in ipairs{'intro','sklad','rechnaya','kazarma','klinika','botanika','arsenal','uzlovaya','zarechnaya','prospekt','depo','konechnaya','dom'} do
      R.go(id)
      for d=1,4 do capture(R.p.x,R.p.y,d) end
      for i,q in pairs(P.m.ent) do
        if P.destructible(q.d.prop) then
          local x,y=P.xy(i)
          for d=1,4 do
            local u,v=x-P.DX[d],y-P.DY[d]
            if P.inside(u,v) and not P.block(P.i(u,v)) then capture(u,v,d) end
          end
        end
      end
      R.leave()
    end
    R.go('sklad'); P.st.foes={}
    G.give('pistol',6,100); G.S.hero.hand='pistol'
    capture(3,9,2); R.play('fire'); R.play('fire')
    """)
    def shot(x,y,d):
        data=runtime.globals().capture(x,y,d)
        return Image.fromarray(~np.unpackbits(np.frombuffer(data,np.uint8).reshape(416,60),axis=1).astype(bool))
    def sheet(name,items):
        out=Image.new('L',(968,424*((len(items)+1)//2)),128)
        for j,im in enumerate(items): out.paste(im,(484*(j%2),424*(j//2)))
        path=ROOT/'build'/'objects'
        path.mkdir(exist_ok=True,parents=True)
        out.save(path/(name+'.png'))
    sheet('around',[shot(3,9,2),shot(4,10,1),shot(5,9,4),shot(4,8,3)])
    runtime.execute(b"""
    G.luck=function() return true end
    local i=P.i(10,6)
    P.m.cell[i]=0; P.m.cell[P.i(10,5)]=1; P.m.face[P.i(10,5)]='tile'
    P.st.foes={{k='raider',i=i,al=0,hp=1,c='?'}}
    capture(10,7,1); R.play('fire')
    assert(P.st.blood and P.st.blood[1][1]==i)
    local view=R.view()
    assert(#view.marks>0 and view.marks[1][1]:match('stain'))
    """)
    images=[shot(10,7,1)]
    runtime.execute(b"""
    -- The other end of the corridor sees the stain on its side wall.
    for x=8,10 do P.m.cell[P.i(x,6)]=0 end
    """)
    images.append(shot(9,6,2))
    runtime.execute(b"R.leave();R.go('depo')")
    images.extend([shot(2,7,2),shot(5,8,1)])
    sheet('impact',images)
    runtime.execute(b"R.leave();R.go('prospekt');P.st.foes={}")
    sheet('outside',[shot(4,8,1),shot(16,6,2),shot(21,10,1),shot(11,8,1)])


if __name__=='__main__': test_scenes()
