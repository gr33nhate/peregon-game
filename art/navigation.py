"""The ink under the map of the line and the signs of the map of a station."""
from PIL import Image, ImageDraw
import numpy as np
from math import radians, cos, sin

def city():
    """The city over the line, seen from above at night: blocks, the river between Uzlovaya and Zarechnaya, the garden, the yards of the depot."""
    H=464; rng=np.random.default_rng(17); im=Image.new('L',(480,H),0); d=ImageDraw.Draw(im)
    turn=radians(-14)
    def at(u,v): return 240+u*cos(turn)-v*sin(turn),232+u*sin(turn)+v*cos(turn)
    def quad(u,v,w,h,c): d.polygon([at(u,v),at(u+w,v),at(u+w,v+h),at(u,v+h)],fill=c)
    v=-330
    while v<330:
        h=int(rng.integers(34,58)); u=-380+int(rng.integers(0,30))
        while u<380:
            w=int(rng.integers(38,84)); x=0
            while x<w-8: # houses of one block, courts between them
                a=int(rng.integers(9,20))
                if x+a>w-6: a=w-6-x
                y=0
                while y<h-10:
                    b=int(rng.integers(9,22)); b=min(b,h-6-y)
                    if rng.random()>.2: quad(u+x,v+y,a-3,b-3,int(rng.integers(34,78)))
                    y+=b
                x+=a
            u+=w+7
        v+=h+(16 if rng.random()<.25 else 7)
    y,x=np.mgrid[:H,:480].astype(float); g=np.asarray(im).astype(float)
    river=y-250-26*np.sin(x/71+.6)+(x-240)*.16
    g=np.where(abs(river)<27,0,g); g=np.where((abs(river)<25)&(abs((river+3*np.sin(x/9))%10-5)<1),92,g); g=np.where((abs(river)>=27)&(abs(river)<30),150,g)
    garden=((x-34)/66)**2+((y-178)/52)**2
    trees=(((x+7*((y//13)%2))%14-7)**2+(y%13-6)**2)<17
    g=np.where(garden<1,np.where(trees,84,0),g); g=np.where((garden>=1)&(garden<1.09),110,g)
    yard=(abs(x-300)<62)&(abs(y-96)<20); g=np.where(yard,np.where(abs((y-76)%8-4)<1,110,0),g)
    fort=(abs(x-446)<36)&(abs(y-56)<52); edge=(abs(x-446)>32)|(abs(y-56)>48)
    g=np.where(fort,np.where(edge,130,np.where((x+y)%16<2,70,0)),g)
    g*=np.clip(np.minimum(y,H-1-y)/26,0,1)
    B=np.array([[0,32,8,40,2,34,10,42],[48,16,56,24,50,18,58,26],[12,44,4,36,14,46,6,38],[60,28,52,20,62,30,54,22],[3,35,11,43,1,33,9,41],[51,19,59,27,49,17,57,25],[15,47,7,39,13,45,5,37],[63,31,55,23,61,29,53,21]])
    return g/255<=(B[(y%8).astype(int),(x%8).astype(int)]+.5)/64

def pictures():
    return {'districts':city(),'grid':local_map()}

def local_map():
    # Two bottom rows hold 40-pixel overhead stamps used at walking scale.
    im=Image.new('1',(480,480),1)
    rng=np.random.default_rng(811)
    for i in range(24):
        tile=Image.new('1',(40,40),0)
        d=ImageDraw.Draw(tile)
        for _ in range(15):
            d.point(tuple(rng.integers(1,39,2)),1)
        rect=d.rectangle
        if i==0:
            for a in (1,37):
                for b in (1,37): rect((a,b,a+1,b+1),1)
            d.line((0,0,7,0),1);d.line((0,0,0,7),1)
        elif i==1:
            for j in range(3,40,8): d.line((j,0,j,39),1)
            for x,y in ((3,13),(11,29),(19,6),(27,22),(35,17)): d.line((x,y,x+8,y),1)
        elif i==2:
            for j in range(4,40,10):
                d.line((0,j,8,j+2,20,j,28,j-2,39,j),1,2)
        elif i in (3,4,5):
            for _ in range(25):
                x,y=rng.integers(0,40,2)
                d.line((x,y,x+2,y-2),1)
        elif i==6:
            d.ellipse((3,3,36,36),1);d.ellipse((7,6,32,31),0);d.ellipse((9,8,30,29),1)
        elif i==7:
            rect((4,4,35,35),1);rect((7,7,32,32),0);rect((9,9,30,30),1)
            d.line((10,10,29,29),0,3);d.line((10,29,29,10),0,3)
        elif i in (8,9,10,11):
            rect((2,6,37,33),1)
            for y in (10,15,20,25,30):rect((5,y,34,y+1),0)
            rect((8,5,10,34),1);rect((29,5,31,34),1)
            tile=tile.rotate(90*(i-8))
        elif i in (12,13,14,15):
            d.rounded_rectangle((8,1,31,38),5,1)
            for x in (6,31):
                for y in (6,28):rect((x,y,x+2,y+6),1)
            d.polygon([(10,9),(29,9),(26,16),(13,16)],0)
            rect((12,28,27,31),0)
            for x in (10,28):rect((x,16,x+1,26),0)
            tile=tile.rotate(90*(i-12))
        elif i==16:
            for a in range(0,360,30):
                d.ellipse((12+9*cos(radians(a)),12+9*sin(radians(a)),27+9*cos(radians(a)),27+9*sin(radians(a))),1)
            for a in range(0,360,60): d.line((20,20,20+12*cos(radians(a)),20+12*sin(radians(a))),0,2)
        elif i in (17,18):
            rect((3,16,36,24),1)
            for x in range(3,37,10): rect((x,13,x+3,27),1)
            tile=tile.rotate(90*(i-17))
        elif i==19:
            d.ellipse((6,6,34,34),1);d.ellipse((9,9,31,31),0);d.ellipse((11,11,29,29),1)
            rect((14,18,26,21),0)
        elif i==20:
            d.rounded_rectangle((3,6,36,33),4,1)
            rect((7,11,32,28),0)
        elif i==21:
            rect((0,0,39,39),1)
            for y in (3,31):rect((0,y,39,y+5),0)
            for x in (4,23):rect((x,1,x+11,38),1);rect((x,14,x+11,24),0)
        elif i==22:
            for x in (4,24):rect((x,8,x+10,31),1)
            for y in (11,26):rect((0,y,39,y+3),1)
        elif i==23:
            rect((0,0,39,39),1)
            for y in (12,27):rect((0,y,39,y+2),0)
            for x in (5,18,31):rect((x,8,x+2,33),0)
        im.paste(tile,(i%12*40,400+i//12*40))
    return np.array(im)
