"""Print native-size views and named cutouts without creating an XTApp."""
from PIL import Image, ImageDraw
import actors, atlas

OUT = actors.ROOT/'build'/'ranges'


def chart(keys, sprites, dest, columns=3):
    w = 446
    h = max(sprites[key+str(f)][0].shape[0] for key in keys for f in (1,2,3))+26
    page = Image.new('L',(w*columns,h*((len(keys)+columns-1)//columns)),150)
    pen = ImageDraw.Draw(page)
    for j,key in enumerate(keys):
        x,y = j%columns*w,j//columns*h
        pen.rectangle((x,y,x+w,y+18),fill=255)
        pen.text((x+6,y+2),key,fill=0)
        for f,cx in enumerate((105,282,395),1):
            i,m,dx,dy = sprites[key+str(f)]
            pen.text((x+cx-4,y+2),str(f),fill=0)
            im = Image.fromarray(~i).convert('L')
            im.putalpha(Image.fromarray(m).convert('L'))
            # Align soles on the sheet. In game the horizon is fixed instead.
            page.paste(im,(x+cx+dx,y+h-im.height-4),im)
    page.save(OUT/(dest+'.png'))


def portraits(keys,faces,dest,columns):
    page = Image.new('1',(194*columns,210*((len(keys)+columns-1)//columns)),1)
    for j,k in enumerate(keys):
        page.paste(Image.fromarray(~faces[k]),(194*(j%columns),210*(j//columns)))
    page.save(OUT/(dest+'.png'))


if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    sprites,faces,_ = actors.build()
    portraits([k+s for k in atlas.HEROES for s in actors.MOODS],faces,'heroes',4)
    portraits(atlas.MASKS,faces,'masks',3)
    lineup = Image.new('L',(946,630),150)
    for j,k in enumerate(atlas.MASKS):
        lineup.paste(Image.fromarray(~faces[k]),(0,210*j))
        for name,cx in zip((k,k+'_b',*atlas.FALLEN[k]),(260,390,530,674,842)):
            i,m,dx,dy = sprites[name+'1']
            lineup.paste(Image.fromarray(~i),(cx+dx,210*j+202-i.shape[0]),Image.fromarray(m))
    lineup.save(OUT/'masked_lineup.png')
    portraits(atlas.SHOOTERS,faces,'shooters',4)
    chart([k+s for k in atlas.MASKS for s in ('','_b')],sprites,'patrol',2)
    chart([k+s for k in atlas.SHOOTERS for s in ('','_b','_low')],sprites,'aim')
    chart([k+s for k in (*atlas.BURROW,'dog','rats','listener','boar','mastiff','albino','fungus','spider')
           for s in ('','_b')],sprites,'monsters',2)
    chart(['man_'+k for k in actors.MEN if k!='hero'],sprites,'people')
    chart([k for k in actors.PROPS if k not in ('tree','car')],sprites,'items')
    for group,keys in [('human',('human','guard','raider','shram',*atlas.MASKS,*atlas.SHOOTERS)),
                       ('beast',('dog','rats','listener',*atlas.MONSTERS))]:
        chart([key for kind in keys for key in atlas.FALLEN[kind]],sprites,'fallen_'+group)
    reserve = atlas.REGIONS.keys()-actors.JOBS.keys()
    for key in reserve | {'man_hero'}:
        art = actors.solid()[key] if key == 'man_hero' else atlas.sprite(key)
        for f in (1,2,3):
            sprites[key+str(f)] = actors.distance(*art,f,.9,gain=.87+f*.065)
    count = 0
    for k,v in sprites.items():
        if k[-1] not in '12345' or k[:-1] not in reserve and k[:-1] not in actors.EXTRA and not k.startswith('man_') and k[:-1] not in actors.PROPS and k[:-1] not in ('rats','dog','listener','dog_b','rats_b','listener_b'): continue
        i,m,x,y = v
        assert i.any() and not (i & ~m).any() and i.shape==m.shape, k
        if k[-1] in '123':
            im = Image.fromarray(~i).convert('L')
            im.putalpha(Image.fromarray(m).convert('L'))
            im.save(OUT/(k+'.png'))
            count += 1
    print(count,'individual 1-3 tile cutouts;',len(faces),'dialogue portraits')
    fallen = [key for group in atlas.FALLEN.values() for key in group]
    from preview_cast import page
    (OUT.parent/'cast').mkdir(exist_ok=True)
    page([k+'1' for k in fallen],sprites,9,'all_fallen.png')
