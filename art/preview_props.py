"""Render the game assets at native scale. No package is produced."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image, ImageDraw
import actors,atlas,blocks

OUT = actors.ROOT/'build'/'objects'
sys.path.insert(0,str(actors.ROOT/'emu'))
import look


def sheet(names, sprites, filename, cell=198):
    page = Image.new('L',(3*cell,len(names)*cell),145)
    for row,keys in enumerate(names):
        for col,key in enumerate(keys):
            ink,mask,dx,dy=sprites[key+'1']
            im=Image.fromarray(~ink).convert('L')
            im.putalpha(Image.fromarray(mask).convert('L'))
            page.paste(im,(round((col+.5)*cell)+dx,(row+1)*cell-im.height-8),im)
    page.save(OUT/(filename+'.png'))


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    sprites,_,_=actors.build()
    for name in atlas.OBJECTS:
        rows=[[name+view+stage for view in atlas.ELEVATIONS] for stage in atlas.STAGES]
        sheet(rows,sprites,name,308 if name in atlas.TREES else 268 if name in atlas.VEHICLES or name=='trolley' else 202)
        for keys in rows:
            for key in keys:
                for distance in range(1,6):
                    ink,mask,dx,dy=sprites[key+str(distance)]
                    assert ink.any() and mask.any() and not (ink & ~mask).any(),(key,distance)
                    if distance <= 3:
                        path=OUT/name
                        path.mkdir(exist_ok=True)
                        im=Image.fromarray(~ink).convert('L')
                        im.putalpha(Image.fromarray(mask).convert('L'))
                        im.save(path/(key+str(distance)+'.png'))
    for num,group in enumerate((('bin','tv','chair','extinguisher','fan'),('crate','bench','barrel','table','bed','genset'),('lamp','car','trolley','column','plants','tree'),('jeep','van','wagon','pine','birch','shrub'),('railguard',))):
        board=Image.new('L',(3*348,((len(group)+2)//3)*348),48)
        for j,name in enumerate(group):
            im=Image.open(OUT/(name+'.png')).resize((342,342),Image.Resampling.LANCZOS)
            board.paste(im,(j%3*348,j//3*348))
        board.save(OUT/('set'+str(num)+'.png'))
    look.show([look.scene('train','rail','vault',[(k+'1',0)],None,sprites,2) for k in
               ('bin_ruin','bin_left_ruin','bin_rear_ruin','bin_side_ruin')],'objects/walk.png',2)
    look.show([look.scene(w,f,c,[(k,0)] if k else [],None,sprites,1) for w,f,c,k in [
        ('train_cab','rail','vault',None),('train_door','rail','vault',None),
        ('train','rail','vault',None),('train_glass','rail','vault',None),
        ('conc+locker','conc','ceil','chair1'),('tile+pipe','check','vault','bin_hit1'),
        ('brick+switch','wood','ceil','fan1'),('plaster+med','grate','ceil','extinguisher1')]],
        'objects/station.png',2)


if __name__=='__main__': main()
