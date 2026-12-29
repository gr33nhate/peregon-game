"""Contact sheets for all alternate poses from the game's sprite renderer."""
import actors,atlas
from PIL import Image,ImageDraw
from pathlib import Path
import numpy as np

OUT=actors.ROOT/'build'/'turn'


def page(keys,filename,w=94,h=105):
    rows=[]
    for k in keys:
        name=atlas.actor_name(k)
        poses=['','_sit','_duck'] if k in atlas.PEOPLE else ['','_duck']
        row=[]
        for pose in poses:
            for view in ('','_side','_rear'):
                key=name+pose+view
                if key not in atlas.REGIONS or not (atlas.ROOT/(atlas.REGIONS[key][0]+'.png')).exists():
                    row.append(None); continue
                l,a=atlas.sprite(key)
                i,m,dx,dy=actors.distance(l,a,1,.86,gain=.935)
                im=Image.fromarray(~i).convert('L')
                im.putalpha(Image.fromarray(m).convert('L'))
                im.thumbnail((w-3,h-14),Image.Resampling.LANCZOS)
                row.append(im)
        rows.append(row)
    board=Image.new('L',(len(rows[0])*w,len(keys)*h),145)
    d=ImageDraw.Draw(board)
    for j,row in enumerate(rows):
        for col,im in enumerate(row):
            if col%3==0: d.rectangle((col*w,j*h,(col+3)*w,j*h+12),fill=240)
            if im: board.paste(im,(col*w+(w-im.width)//2,(j+1)*h-im.height-1),im)
        d.text((3,j*h-1),keys[j],fill=0)
    board.save(OUT/filename)


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    for i,start in enumerate((0,9,18)):
        page(atlas.PEOPLE[start:start+9],'people'+str(i)+'.png')
    page(atlas.CREATURES,'creatures.png')
