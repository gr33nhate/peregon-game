"""Original ink sheets. Layout and size in the 560px actor coordinate system.
The last opaque row is aligned to the floor before perspective scaling.
Reserve entries are available to artists but add no cost to the reader.
"""
import hashlib
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent / 'atlas'
REGIONS = {}


def register(sheet, names, widths, heights):
    for row, (top,bottom) in enumerate(zip(heights, heights[1:])):
        edges = widths[row] if isinstance(widths[0],tuple) else widths
        for col,(left,right) in enumerate(zip(edges,edges[1:])):
            key = names[row][col]
            REGIONS[key] = sheet,(left,top,right,bottom)


register('cast', [
    ('man_gleb','man_tasya','man_mark','man_rita','reserve_sych'),
    ('man_anna','man_lev','man_zhuk','man_foma','man_kornev'),
    ('man_ilina','man_matvey','man_vera','reserve_shram','reserve_raider'),
    ('reserve_guard','man_folk','man_folk2','man_hero','conductor')],
    (0,222,448,670,889,1122), (0,349,699,1051,1402))
register('patrol', [
    ('man_shram','man_raider','man_guard','man_sych'),
    ('man_shram_b','man_raider_b','man_guard_b','sych_alert'),
    ('shram_low','raider_low','guard_low','sych_low')],
    [(0,270,534,805,1086),(0,270,513,814,1086),(0,255,516,786,1086)],
    (0,549,1075,1448))
register('beasts', [
    ('dog','rats','listener','boar'),
    ('dog_b','rats_b','listener_b','boar_b'),
    ('mastiff','albino','fungus','spider'),
    ('mastiff_b','albino_b','fungus_b','spider_b')],
    (0,308,628,938,1254),(0,311,628,940,1254))
register('props', [
    ('prop_crate','prop_barrel','prop_column','prop_table'),
    ('prop_bed','prop_genset','prop_bench','prop_bag'),
    ('prop_note','prop_medkit','prop_car','prop_tree'),
    ('prop_trolley','prop_plants','prop_lamp','bedroll')],
    [(0,316,630,932,1261),(0,315,629,953,1261),
     (0,315,613,955,1261),(0,315,630,930,1261)], (0,335,635,923,1247))
register('spares', [
    ('crate_banded','crate_stack','footlocker','crate_food'),
    ('wood_barrel','drums','canister','sacks'),
    ('duffel','medbag','toolbox','diesel'),
    ('stool','armchair','radio_desk','switchboard')],
    (0,318,625,939,1254),(0,314,622,936,1254))

register('loot', [
    ('prop_body','fallen_guard','fallen_raider'),
    ('open_crate','open_locker','broken_crate'),
    ('open_bag','open_medkit','books')],
    (0,420,834,1254), (0,371,831,1254))

# Maximum span, preserving the proportions of the original illustration.
SPAN = dict(prop_body=423, fallen_guard=423, fallen_raider=423,
            open_crate=356, broken_crate=356, open_medkit=200, books=195,
            open_bag=245, duffel=229, medbag=210, toolbox=245, canister=225,
            crate_banded=376, crate_stack=439, crate_food=309, footlocker=359,
            open_locker=359, wood_barrel=366, diesel=406, prop_crate=356, prop_barrel=368, prop_column=526, prop_table=475,
            prop_bed=500, prop_genset=406, prop_bench=471, prop_bag=199,
            prop_note=149, prop_medkit=200, prop_car=450, prop_tree=493,
            prop_trolley=452, prop_plants=461, prop_lamp=466, man_tasya=369,
            man_zhuk=459, rats=432, rats_b=460, dog=453, dog_b=497,
            shram_low=336, raider_low=336, guard_low=336, sych_low=336)


@lru_cache(None)
def fingerprint(sheet):
    return hashlib.sha256((ROOT / (sheet+'.png')).read_bytes() +
                          Path(__file__).read_bytes()).hexdigest()[:12]


@lru_cache(3)
def source(sheet):
    with Image.open(ROOT / (sheet+'.png')) as im:
        return im.convert('LA')


def sprite(name):
    sheet,box = REGIONS[name]
    if len(box)==5:
        row,col,n,m,mirror=box
        box=grid_boxes(sheet,n,m)[row][col]
    else: mirror=False
    tile = source(sheet).crop(box)
    if mirror: tile=tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    # Ignore translucent ink specks around the silhouette when fitting it.
    alpha = tile.getchannel('A').point(lambda x: 255 if x >= 159 else 0)
    # The tip of the next boot intrudes below the guard's rifle.
    if name == 'guard_angle':
        alpha.paste(0, (282,382,301,526))
    tile.putalpha(alpha)
    tile = tile.crop(alpha.getbbox())
    span = SPAN.get(name,500)
    scale = span/max(tile.size)
    w,h = [round(x*scale) for x in tile.size]
    tile = tile.resize((w,h),Image.Resampling.LANCZOS)
    pixels = np.asarray(tile)
    l = np.zeros((560,560),'float32')
    a = np.zeros_like(l,bool)
    region = np.s_[536-h:536,280-w//2:280-w//2+w]
    a[region] = pixels[:,:,1] >= 128
    l[region] = np.where(a[region],(pixels[:,:,0]/255.)**1.33,0)
    return l,a

PORTRAITS = {}
for number, names in enumerate((
    ('gleb','tasya','mark','rita','sych'),
    ('anna','lev','zhuk','foma','kornev'),
    ('ilina','matvey','vera','shram','raider'),
    ('guard','folk','folk2','hero','conductor'),
),1):
    for row, actor in enumerate(names):
        for col, mood in enumerate(('', '_glad', '_grim', '_fear')):
            PORTRAITS['face_'+actor+mood] = ('face'+str(number),row,col)


def portrait(key):
    import press
    from PIL import ImageFilter
    sheet,row,col = PORTRAITS[key]
    im = source(sheet)
    x,y = im.width/4,im.height/(4 if sheet == 'heroes' else 5)
    # Slight inset keeps the neighbouring cell out of the resized portrait.
    box = (round(x*col)+12, round(y*row)+4, round(x*(col+1))-12, round(y*(row+1))-4)
    if sheet == 'masks':
        box = (col*341+9,1,col*341+332,352)
    elif sheet == 'aim':
        cx = (156,417,687,948)[col]
        box = (cx-55,353,cx+55,472)
    cutout = im.crop(box)
    tile = Image.new('L',cutout.size,22)
    tile.paste(cutout.getchannel('L'),mask=cutout.getchannel('A'))
    tile = tile.resize((192,208), Image.Resampling.LANCZOS)
    grey = np.asarray(tile,dtype='float32')/255
    low = np.asarray(tile.filter(ImageFilter.GaussianBlur(3)),dtype='float32')/255
    return press.ink(grey + .62*(grey-low), 'grain', k=.94)


# Combat sheets use explicit gutters: the side elevation needs a wider cell.
MASKS = ('veil','hose','hazmat')
SHOOTERS = ('sniper','shield','ranger','bandit')
BURROW = ('mole','bat','lizard','beetle')
MONSTERS = ('boar','mastiff','albino','fungus','spider') + BURROW
VIEWS = ('front','back','side')
FALLEN = {}


def remains(sheet, kinds, xs, ys):
    rows = []
    for kind in kinds:
        row = tuple('down_'+kind+'_'+v for v in VIEWS)
        FALLEN[kind] = row
        rows.append(row)
    register(sheet, rows, xs, ys)


remains('down_people', ('human','guard','raider','shram'),
        (0,410,778,1536),(0,271,540,802,1024))
remains('down_shooters', SHOOTERS, (0,418,768,1536),(0,280,540,786,1024))
remains('down_masks', MASKS, (0,402,759,1536),(0,352,693,1024))
remains('down_pack', ('dog','rats','listener','spider'),
        (0,451,836,1536),(0,274,491,785,1024))
remains('down_more', ('mastiff','albino','fungus','boar'),
        (0,471,839,1536),(0,263,520,770,1024))

for row,kind in enumerate(BURROW):
    FALLEN[kind] = tuple('down_'+kind+'_'+v for v in VIEWS)
register('burrow', [(k,k+'_b',*FALLEN[k]) for k in BURROW],
         [(0,276,550,821,1091,1402),(0,246,548,821,1091,1402),
          (0,276,545,816,1072,1402),(0,277,538,808,1054,1402)],
         (0,277,559,828,1122))

# Keep the original 3/4 poses for the art library.
for k in ('shram','raider','guard'):
    REGIONS[k+'_angle'] = REGIONS['man_'+k+'_b']
register('aim', [('man_shram_b','man_raider_b','man_guard_b','sentry_b'),
                 SHOOTERS,tuple(k+'_b' for k in SHOOTERS),tuple(k+'_low' for k in SHOOTERS)],
         (0,300,553,814,1122),(0,353,726,1112,1402))
register('masks',[MASKS,tuple(k+'_b' for k in MASKS)],
         (0,341,683,1024),(356,896,1536))

# Front/back are foreshortened. Keep a consistent length across sideways views.
for k,keys in FALLEN.items():
    length = {'rats':245,'albino':246,'beetle':290,'spider':330,'bat':326,
              'dog':354,'mastiff':365,'mole':347,'boar':400}.get(k,438)
    for key,ratio in zip(keys,(.55,.51,1)):
        SPAN[key] = round(length*ratio)
for k in SHOOTERS:
    SPAN[k+'_low'] = 355

HEROES = ('hero_f1','hero_f2','hero_m1','hero_m2')
for row,hero in enumerate(HEROES):
    for col,mood in enumerate(('', '_glad','_grim','_fear')):
        PORTRAITS['face_'+hero+mood] = ('heroes',row,col)
for col,k in enumerate(MASKS):
    PORTRAITS['face_'+k] = ('masks',0,col)
for col,k in enumerate(SHOOTERS):
    PORTRAITS['face_'+k] = ('aim',1,col)

# An object has one fixed local coordinate system even after it collapses.
# Rows are damage, columns are elevations. Left/right use opposite profiles.
OBJECTS = dict(bin=272,tv=248,fan=246,chair=293,extinguisher=242,
               crate=345,barrel=354,bench=476,table=426,bed=482,
               lamp=465,plants=388,car=461,tree=500,column=526,
               genset=395,trolley=448,van=430,wagon=420,jeep=432,
               shrub=325,birch=493,pine=515,railguard=456)
ELEVATIONS = ('','_rear','_side')
STAGES = ('','_hit','_ruin')
PROP_VIEWS = {}


def divisions(profile, n=3):
    # Use gutters near thirds, never the nominal cell edges through the ink.
    cuts = [0]
    length = len(profile)
    for i in range(1,n):
        center = round(length*i/n)
        margin = round(.093*length)
        cuts.append(min(range(center-margin,center+margin),
                        key=lambda x:(profile[x-2:x+3].sum(),abs(x-center))))
    return cuts+[length]


@lru_cache(None)
def grid_boxes(sheet,rows,cols):
    alpha = np.asarray(source(sheet).getchannel('A'))>=159
    ys = divisions(alpha.sum(axis=1),rows)
    cells = []
    for t,b in zip(ys,ys[1:]):
        xs = divisions(alpha[t:b].sum(axis=0),cols)
        if sheet=='props/wagon': xs[2]=659
        if sheet=='props/car': xs[2]=690
        if sheet=='props/table': xs[2]=975
        if sheet=='turn/wild2' and t>=840: xs[4]=1153
        if sheet=='turn/front' and t>=880: xs[3]=981
        if sheet=='turn/ends': xs[2]=815
        cells.append([(x,t,y,b) for x,y in zip(xs,xs[1:])])
    return cells


VEHICLES = ('car','jeep','van','wagon')
TREES = ('tree','pine','birch')
for obj,size in OBJECTS.items():
    for row,stage in enumerate(STAGES):
        for col,view in enumerate(ELEVATIONS):
            key = obj+view+stage
            src = 'prop_'+obj if not stage and not view and 'prop_'+obj in REGIONS else key
            # The side view looks to the left: what stands with its back to a wall on the right.
            turned = obj in ('van','jeep','bench','bed','genset') or obj=='chair' and row<2
            sheet,box = 'props/'+obj,(row,col,3,3,col==2 and turned)
            if row==2 and obj=='bin':
                sheet,box = 'props/openend',(0,col,1,3,False)
            if row==2 and obj in ('extinguisher','lamp'):
                sheet,box = 'turn/ends',(int(obj=='lamp'),col,2,3,False)
            REGIONS[src] = (sheet,box)
            length = size
            if obj in VEHICLES: length = 512 if col==2 else 277
            if obj in ('bench','table','railguard') and col==2: length = round(size*.59)
            if obj=='trolley': length = 487 if col==2 else 285
            if obj=='bed' and col!=2: length = 294
            if row==2:
                if obj=='bin': length = (214,234,365)[col]
                elif obj in TREES+('column',): length = round(size*.62)
                elif obj in ('lamp','extinguisher') and col!=2: length = round(size*.46)
            SPAN[src] = length
            if src==key:
                PROP_VIEWS[key] = 1.35 if obj in VEHICLES else 1.6 if obj in TREES else 1.2 if obj=='trolley' else .92

for row,(obj,size) in enumerate([('bag',199),('medkit',196),('note',138)]):
    for col,view in enumerate(ELEVATIONS):
        key = obj+view if view else 'prop_'+obj
        REGIONS[key] = ('props/pickups',(row,col,3,3,False))
        SPAN[key] = round(size*.78) if col==2 else size
        if view: PROP_VIEWS[key] = .92

PEOPLE = ('gleb','tasya','mark','rita','sych','anna','lev','zhuk','foma','kornev',
          'ilina','matvey','vera','shram','raider','guard','folk','folk2','hero',
          *MASKS,*SHOOTERS)
CREATURES = ('dog','rats','listener',*MONSTERS)
POSES = {}


def actor_name(k):
    return 'man_'+k if k in PEOPLE[:19] else k


for j,k in enumerate(PEOPLE):
    name=actor_name(k)
    for pos,suffix in enumerate(('_side','_rear','_sit_side','_sit','_duck','_duck_side','_duck_rear','_sit_rear')):
        key = name+suffix
        REGIONS[key] = ('turn/pair'+str(j//2),(j%2*2+pos//4,pos%4,4,4,(k,pos) in (('mark',2),('folk2',2),('sniper',2),('shield',2))))
        scale = {'tasya':.74,'zhuk':.92}.get(k,1.)
        SPAN[key] = round(scale*(326 if '_duck' in suffix else 375 if '_sit' in suffix else 500))
        POSES[key] = .86

for j,k in enumerate(CREATURES):
    for col,suffix in enumerate(('_side','_rear','_duck','_duck_side','_duck_rear')):
        key = k+suffix
        REGIONS[key] = ('turn/wild'+str(j//4),(j%4,col,4,5,False))
        size = dict(dog=400,mastiff=431,listener=490,boar=450,rats=271,albino=259,
                    spider=353,mole=336,bat=367,beetle=298,lizard=404).get(k,463)
        if col in (1,2,4) and k not in ('listener','fungus','bat','spider','rats'): size *= .7
        if col>=2 and k in ('listener','fungus'): size *= .65
        SPAN[key] = round(size)
        POSES[key] = .86

# Keep oblique studies as reference only. The walk uses aligned elevations.
for j,k in enumerate((*CREATURES,'ranger','gleb','anna','sniper')):
    name=actor_name(k)
    REGIONS[name]=('turn/front',(j//4,j%4,4,4,False))
    if k in CREATURES:
        SPAN[name]=round(SPAN[k+'_rear']*.86 / {'dog':.82,'rats':.66,'listener':.87,
            'albino':.56,'spider':.72,'beetle':.63,'mole':.76,'bat':.76,'lizard':.78}.get(k,.86))
