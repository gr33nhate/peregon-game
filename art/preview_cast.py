"""Render the production sprites and the optional library, without packaging."""
from PIL import Image, ImageDraw
import numpy as np
import actors, atlas

OUT = actors.ROOT / 'build' / 'cast'


def page(names, sprites, cols, filename):
    w = max(204, max(sprites[n][0].shape[1] for n in names)+8)
    h = max(215, max(sprites[n][0].shape[0] for n in names)+32)
    sheet = Image.new('L',(cols*w,((len(names)+cols-1)//cols)*h),142)
    draw = ImageDraw.Draw(sheet)
    for j,name in enumerate(names):
        x,y = j%cols*w,j//cols*h
        i,m = sprites[name][:2]
        draw.rectangle((x,y+h-19,x+w,y+h),fill=255)
        draw.text((x+6,y+h-16),name,fill=0)
        sheet.paste(Image.fromarray(~i),(x+(w-i.shape[1])//2,y+h-23-i.shape[0]),Image.fromarray(m))
    sheet.save(OUT/filename)


if __name__ == '__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    sprites,faces,_ = actors.build()
    names = ['man_'+n for n in actors.MEN if n!='hero']
    names += ['dog','dog_b','rats','rats_b','listener','listener_b'] + list(actors.PROPS)
    for k in names:
        for f in range(1,6):
            i,m,x,y = sprites[k+str(f)]
            assert m.any() and i.any() and i.shape==m.shape and not (i & ~m).any(),(k,f)
    page([k+'1' for k in names[:21]],sprites,7,'people.png')
    page([k+'1' for k in names[21:27]],sprites,6,'beasts.png')
    page([k+'1' for k in names[27:]],sprites,4,'station.png')
    import sys
    sys.path.insert(0,str(actors.ROOT/'emu'))
    import look
    scenes = [
        ('tile','check','vault',[('dog_b1',-15)],'hand_knife'),
        ('brick+books','wood','ceil',[('man_mark1',0)],'hand_pistol'),
        ('conc+locker','conc','ceil',[('man_raider_b1',24),('crate1',-87)],'hand_double'),
        ('dark','grate','ceil',[('listener1',0)],'hand_pump'),
    ]
    look.show([look.scene(*scene,sprites) for scene in scenes],'cast/encounters.png',2)
    for number in range(1,5):
        sheet = Image.new('1',(4*194,5*210),1)
        for key,(group,row,col) in atlas.PORTRAITS.items():
            if group != 'face'+str(number): continue
            ink = atlas.portrait(key)
            if key in actors.JOBS:
                assert np.array_equal(ink,faces[key[5:]])
            sheet.paste(Image.fromarray(~ink),(col*194,row*210))
        sheet.save(OUT / ('portraits'+str(number)+'.png'))
    reserve = {}
    for key in atlas.REGIONS.keys()-actors.JOBS.keys():
        l,a = atlas.sprite(key)
        for f in range(1,6):
            i,m,x,y = actors.distance(l,a,f,.9,gain=.87+f*.065)
            assert i.any() and m.any() and not (i & ~m).any(), (key,f)
            if f==1: reserve[key]=(i,m)
            im = Image.fromarray(~i).convert('L')
            im.putalpha(Image.fromarray(m).convert('L'))
            im.save(OUT/(key+str(f)+'.png'))
    page([k for k in atlas.REGIONS if k in reserve],reserve,6,'reserve.png')
    print(len(names)*5,'active;',len(reserve)*5,'reserve;',len(faces),'portraits')
