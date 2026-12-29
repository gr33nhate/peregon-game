"""People, beasts, things and weapons: small solid models turned into cut-out pictures for every distance, and portraits.
    python art/actors.py    build/actors*.png to look at"""
import hashlib, math, multiprocessing as mp, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import models as M
import people
from people import CAST
MEN = {**{k: v for k, v in CAST.items() if k != 'hero'}, **{k + '_b': {**CAST[k], 'hold': 'aim'} for k in ('guard', 'raider', 'shram')}, 'hero': CAST['hero']}  # _b: about to shoot
from models import Model, rot, figure, punch
from sprites import scaled, cut, trim, edge
import arms, arsenal, atlas, beasts, icons, press
ROOT = pathlib.Path(__file__).resolve().parent.parent
WM = [201.6, 115.2, 76.9, 54.9, 38.4]; R = .431     # the width of a cell in its middle, at every distance


def skins(m, coat, legs, hair):
    m.skin('skin', .82, .08); m.skin('coat', coat, 0, .004, 26, .5); m.skin('legs', legs, .05, .003, 30); m.skin('hair', hair, .12, .006, 60, .35); m.skin('dark', .14, .1); m.skin('black', .02); m.skin('white', 1.); m.skin('steel', .6, 1.)
    m.skin('wood', .5, .2, .002, 14, 6); m.skin('strap', .3, .1); m.skin('paper', .95); m.skin('lip', .42); m.skin('cloth', .62, 0, .003, 30)


def prop(k):
    m = Model(); skins(m, .45, .3, .2); m.skin('plank', .62, .1, .004, 20, 5); m.skin('iron', .34, .7, .002, 20); m.skin('pale', .8, .3); m.skin('stone', .55, 0, .008, 14); m.skin('green', .4, 0, .02, 16)
    if k == 'crate':
        m.box((0, .28, 0), (.27, .27, .24), 'plank', e=.01)
        for y in (.05, .51): m.box((0, y, .245), (.28, .045, .012), 'pale')
        for s in (-1, 1): m.box((s * .235, .28, .245), (.04, .26, .013), 'pale')
        m.box((0, .28, .243), (.3, .035, .01), 'pale', R=rot(0, 0, 40))
        for y in (.17, .28, .39): m.box((0, y, .241), (.24, .003, .003), 'black')
    if k == 'barrel': m.tube((0, 0, 0), (0, .6, 0), .2, 'iron', e=.02); [m.tube((0, y, 0), (0, y + .025, 0), .212, 'steel', e=.008) for y in (.02, .2, .38, .56)]; m.box((0, .3, .2), (.08, .07, .012), 'white'); m.box((0, .3, .213), (.012, .045, .004), 'black')
    if k == 'column': m.box((0, .5, 0), (.155, .7, .155), 'stone', e=.02); m.box((0, .06, 0), (.185, .06, .185), 'iron', e=.01); m.box((0, .95, 0), (.19, .06, .19), 'pale', e=.01); [m.box((s * .08, .5, .156), (.004, .6, .004), 'black') for s in (-1, 1)]
    if k == 'table': m.box((0, .4, 0), (.4, .025, .2), 'plank'); [m.box((x, .2, z), (.022, .2, .022), 'wood') for x in (-.36, .36) for z in (-.17, .17)]; m.tube((-.2, .425, 0), (-.2, .5, 0), .04, 'white'); m.box((.1, .435, .02), (.09, .012, .06), 'paper', R=rot(0, 20)); m.box((.12, .46, 0), (.07, .014, .05), 'dark', R=rot(0, -12))
    if k == 'bed': m.box((0, .24, 0), (.42, .05, .22), 'pale', e=.03); m.box((.08, .3, 0), (.32, .04, .225), 'cloth', e=.03); m.box((-.33, .31, 0), (.08, .03, .15), 'white', e=.02); [m.box((x, .25, z), (.014, .25, .014), 'steel') for x in (-.42, .42) for z in (-.2, .2)]
    if k == 'genset': m.box((0, .22, 0), (.36, .17, .2), 'iron', e=.02); m.tube((-.36, .5, 0), (.16, .5, 0), .12, 'pale', e=.02); m.box((.27, .5, 0), (.08, .13, .12), 'dark', e=.01); [m.box((-.2 + i * .09, .22, .2), (.012, .13, .008), 'black') for i in range(6)]; m.ball((.27, .54, .125), .02, 'white'); m.path([(-.2, .6, 0), (-.2, .8, 0)], [.022, .022], 'steel')
    if k == 'bench': m.box((0, .26, 0), (.42, .025, .13), 'plank'); m.box((0, .48, -.12), (.42, .07, .015), 'plank'); [m.box((x, .2, 0), (.025, .2, .12), 'iron') for x in (-.34, .34)]
    if k == 'bag': m.ball((0, .1, 0), (.17, .1, .12), 'cloth', .02); m.ball((.04, .16, 0), (.1, .07, .08), 'cloth', .04); m.limb((-.1, .1, .11), (.1, .13, .1), .012, .012, 'dark')
    if k == 'note': m.box((0, .015, 0), (.14, .004, .1), 'paper', R=rot(0, 20)); m.box((.03, .025, .02), (.12, .004, .09), 'paper', R=rot(0, -14)); [m.box((.03, .031, -.03 + i * .025), (.08, .002, .005), 'black', R=rot(0, -14)) for i in range(4)]
    if k == 'medkit': m.box((0, .11, 0), (.16, .1, .09), 'white', e=.02); m.box((0, .11, .092), (.022, .06, .004), 'black'); m.box((0, .11, .092), (.06, .022, .004), 'black'); m.path([(-.05, .21, 0), (-.05, .25, 0), (.05, .25, 0), (.05, .21, 0)], [.012] * 4, 'dark')
    if k == 'car':
        m.box((0, .25, 0), (.42, .13, .3), 'iron', e=.05); m.box((0, .44, -.05), (.33, .1, .2), 'dark', e=.05); m.box((0, .44, .155), (.27, .07, .01), 'black'); m.box((0, .22, .302), (.24, .04, .01), 'black')
        for s in (-1, 1): m.tube((s * .33, .26, .29), (s * .33, .26, .31), .045, 'white'); m.tube((s * .36, .1, .2), (s * .28, .1, .2), .1, 'black')
        m.box((0, .13, .31), (.42, .025, .02), 'pale'); m.path([(-.2, .5, .16), (-.06, .4, .165), (.02, .46, .165)], [.006] * 3, 'white')
    if k == 'tree':
        m.path([(0, 0, 0), (.02, .4, 0), (-.02, .8, 0), (.03, 1.25, 0)], [.05, .04, .03, .01], 'dark'); r = __import__('random').Random(4)
        for i in range(16): y = .4 + i * .05; s = 1 if i % 2 else -1; x = s * r.uniform(.12, .34); m.path([(0, y, 0), (x * .6, y + .1, .03), (x, y + r.uniform(.12, .26), 0)], [.015, .01, .004], 'dark')
    if k == 'trolley':
        m.box((0, .2, 0), (.44, .04, .3), 'plank'); m.box((0, .14, 0), (.4, .03, .26), 'iron'); m.box((-.2, .34, -.05), (.16, .11, .16), 'iron', e=.02); m.box((.22, .3, -.1), (.13, .025, .1), 'plank'); m.tube((-.2, .45, -.05), (-.2, .62, -.05), .02, 'steel')
        for x in (-.3, .3): m.tube((x, .09, .25), (x, .09, .29), .09, 'steel')
        m.tube((.42, .24, .2), (.46, .24, .2), .05, 'white'); m.path([(.05, .24, .1), (.05, .5, .1)], [.012, .012], 'steel'); m.ball((.05, .52, .1), .025, 'dark')
    if k == 'plants':
        m.box((0, .12, 0), (.42, .12, .2), 'plank'); r = __import__('random').Random(8)
        for i in range(26): x, z = r.uniform(-.36, .36), r.uniform(-.14, .14); h = r.uniform(.1, .28); m.path([(x, .22, z), (x + r.uniform(-.05, .05), .24 + h, z)], [.008, .003], 'green'); m.ball((x + r.uniform(-.05, .05), .24 + h, z), (.045, .022, .03), 'green')
    if k == 'lamp': m.tube((0, 0, 0), (0, .02, 0), .12, 'iron'); m.tube((0, .02, 0), (0, .72, 0), .014, 'steel'); m.ball((0, .78, 0), .07, 'glowing') if 'glowing' in m.names else (m.skin('glowing', 1., 0, 0, 1, 1, .8), m.ball((0, .78, 0), .07, 'glowing'))
    if k == 'body': m.limb((-.3, .08, 0), (.05, .09, 0), .08, .1, 'coat', .03); m.ball((.2, .08, .02), .065, 'skin'); m.ball((.22, .1, 0), .06, 'hair'); m.path([(-.3, .08, 0), (-.46, .05, .1)], [.05, .035], 'legs'); m.path([(0, .1, .06), (-.05, .04, .2)], [.035, .025], 'coat')
    return m
PROPS = {'crate': 1, 'barrel': 1, 'column': 1, 'table': 1, 'bed': 1, 'genset': 1, 'bench': 1, 'bag': 1, 'note': 1, 'medkit': 1, 'car': 1.5, 'tree': 1.5, 'trolley': 1.2, 'plants': 1, 'lamp': 1, 'body': 1}


MOODS = {'': None, '_glad': 'glad', '_grim': 'grim', '_fear': 'fear'}
def beast(k):
    n, b = k.partition('_')[0], k.endswith('_b')
    if n != 'listener': return getattr(beasts, n)(b)
    l, a = figure(M.listener(b), 560, 1.02, ss=3, parts=.01, pen=2); return punch(l), a
def thing(k):
    m = prop(k); h = {'car': 1.4, 'tree': 1.4, 'trolley': 1.2}.get(k, 1.); l, a = figure(m, 560, h, dist=3.2 * h, ss=3, parts=.008, pen=2, yaw=0, high=.35)
    return np.clip(np.where(l > 0, np.clip(l, 0, 1.2) ** 1.25 * .92, 0), 0, 1), a
WEAPONS = (*M.GUNS, *arsenal.ITEMS)
JOBS = {**{k: (beast, k) for k in ('dog', 'dog_b', 'listener', 'listener_b', 'rats', 'rats_b')}, **{'man_' + k: ('man', k) for k in MEN}, **{'face_' + k + q: ('face', (k, v)) for k in CAST for q, v in MOODS.items() if not v or k not in ('guard', 'raider')},
        **{'prop_' + k: ('prop', k) for k in PROPS}, **{'hand_' + k: ('hand', k) for k in WEAPONS}, **{'side_' + k: ('side', k) for k in WEAPONS}, **{'tiny_' + k: ('tiny', k) for k in WEAPONS}}
# Extra views have independent keys and never change inventory offsets.
for weapon in (*arms.ACTION, *arsenal.ITEMS):
    JOBS['hand_strike_'+weapon]=('strike',weapon)
EXTRA = {**atlas.PROP_VIEWS, **atlas.POSES}
for kind in atlas.MONSTERS + atlas.MASKS + atlas.SHOOTERS:
    height = {'albino':.56, 'spider':.72, 'beetle':.63, 'mole':.76,
              'bat':.76,'lizard':.78}.get(kind,.86)
    EXTRA[kind] = EXTRA[kind+'_b'] = height
for kind in atlas.SHOOTERS:
    EXTRA[kind+'_low'] = .86
for views in atlas.FALLEN.values():
    for name in views:
        EXTRA[name] = .92
for name in EXTRA:
    JOBS[name] = ('atlas',name)
for name in atlas.PORTRAITS:
    if name.startswith('face_hero_') or name[5:] in atlas.MASKS + atlas.SHOOTERS:
        JOBS[name] = ('face',name)


def _job(n):
    if n in atlas.PORTRAITS: return n, atlas.portrait(n)
    if n in atlas.REGIONS: return n, atlas.sprite(n)
    f, k = JOBS[n]
    if callable(f): return n, f(k)
    if f == 'man': return n, people.figure(**MEN[k])
    if f == 'face': return n, people.Face(**{**CAST[k[0]], **({'mood': k[1]} if k[1] else {})}).draw().ink(people.ground())
    if f == 'prop': return n, thing(k)
    if f == 'strike': return n, arms.held(k,True)
    if f == 'hand': return n, arms.held(k)
    return n, arms.side(k) if f == 'side' else arms.side(k, 78, 26)


KEEP = ROOT / 'build/art/solid'
SRC = {'man': ('people', 'press'), 'face': ('people', 'press'), 'prop': ('models', 'actors'), 'hand': ('arms', 'arsenal', 'people', 'models', 'press'), 'side': ('arms', 'arsenal', 'people', 'models', 'press'), 'tiny': ('arms', 'arsenal', 'people', 'models', 'press'), 'dog': ('beasts', 'people', 'sprites'), 'rats': ('beasts', 'people', 'sprites'), 'listener': ('models', 'actors')}
def _kept(n):
    f = KEEP / f'{n}-{_seal(n)}.npz'
    if f.exists(): z = np.load(f); return n, (z['a'] if 'b' not in z else (z['a'], z['b']))
    n, v = _job(n)
    for old in KEEP.glob(n + '-*.npz'): old.unlink()
    np.savez_compressed(f, a=v) if isinstance(v, np.ndarray) else np.savez_compressed(f, a=np.asarray(v[0], bool if v[0].dtype == bool else 'float32'), b=v[1]); return n, v
_SEAL = {}
_press_hash = hashlib.sha256((ROOT / 'art/press.py').read_bytes()).hexdigest()[:8]
def _seal(n):
    if n in atlas.PORTRAITS: return atlas.fingerprint(atlas.PORTRAITS[n][0]) + _press_hash
    if n in atlas.REGIONS: return atlas.fingerprint(atlas.REGIONS[n][0])
    k = n.partition('_')[0]
    if k not in _SEAL: _SEAL[k] = hashlib.sha256(b''.join((ROOT / 'art' / (s + '.py')).read_bytes() for s in SRC[k])).hexdigest()[:12]
    return _SEAL[k]


def solid():  # every picture is kept until its own sources change
    M.lib(); KEEP.mkdir(parents=True, exist_ok=True)
    if all((KEEP / f'{n}-{_seal(n)}.npz').exists() for n in JOBS): return dict(map(_kept, JOBS))
    with mp.Pool(min(8, max(1, mp.cpu_count() - 2))) as p: return dict(p.imap_unordered(_kept, sorted(JOBS, key=lambda n: n[:4] not in ('hand', 'dog_', 'dog', 'rats')), 1))


def mark(k, i):  # what a shot leaves on a wall; i: the distance
    n = {1: 150, 2: 66, 3: 44}[i]; S = 300; im = Image.new('LA', (S, S), (0, 0)); d = ImageDraw.Draw(im); r = __import__('random').Random(hash(k) % 7 + 3 if 0 else {'hole': 3, 'spread': 5, 'chip': 9, 'scratch': 2, 'crack1': 4, 'crack2': 6, 'fracture': 17}[k]); b = {1: 1, 2: 1.6, 3: 2.1}[i]
    def dot(x, y, q):
        q *= b; d.ellipse((x - q * 1.7, y - q * 1.7, x + q * 1.7, y + q * 1.7), fill=(235, 255)); d.ellipse((x - q, y - q, x + q, y + q), fill=(0, 255))
        for _ in range(4): a = r.uniform(0, 6.3); d.line((x, y, x + math.cos(a) * q * 3, y + math.sin(a) * q * 3), fill=(0, 255), width=int(3 * b))
    if k == 'fracture':
        for branch in range(11):
            a = branch*math.tau/11
            x,y=150,150
            for j in range(r.randint(3,6)):
                a += r.uniform(-.38,.38)
                X,Y=x+math.cos(a)*22,y+math.sin(a)*22
                d.line((x,y,X,Y),fill=(242,255),width=int((8-j)*b))
                d.line((x+2,y+2,X+2,Y+2),fill=(4,255),width=int((5-j*.6)*b))
                x,y=X,Y
        dot(150,150,23)
    elif k == 'hole': dot(150, 150, 11)
    elif k == 'chip': d.polygon([(150 + math.cos(a) * r.uniform(24, 40) * b, 150 + math.sin(a) * r.uniform(24, 40) * b) for a in np.linspace(0, 5.7, 9)], fill=(230, 255), outline=(0, 255)); dot(150, 150, 14)
    elif k == 'spread': [dot(150 + r.gauss(0, 48), 150 + r.gauss(0, 42), r.uniform(5, 9)) for _ in range(9 if i == 1 else 6)]
    elif k == 'scratch': d.line((80, 210, 220, 100), fill=(240, 255), width=int(12 * b)); d.line((84, 212, 224, 104), fill=(0, 255), width=int(5 * b))
    else:
        for q in range(3 if k == 'crack1' else 6):
            x, y, a = 150, 150, q * 6.28 / (3 if k == 'crack1' else 6) + r.uniform(-.4, .4)
            for _ in range(4 if k == 'crack1' else 6): a += r.uniform(-.6, .6); X, Y = x + math.cos(a) * 24, y + math.sin(a) * 24; d.line((x + 3, y + 3, X + 3, Y + 3), fill=(245, 255), width=int(6 * b)); d.line((x, y, X, Y), fill=(0, 255), width=int(6 * b)); x, y = X, Y
    im = im.resize((n, n), Image.LANCZOS); return np.asarray(im.getchannel('L')) < 128, np.asarray(im.getchannel('A')) >= 110


def distance(l, a, f, tall, foot=.955, gain=1.):  # a cut-out for the distance f: ink, mask, x, y
    w = WM[f - 1]
    n = round(w * tall)
    light, solid = scaled(l * gain, a, n)
    if not solid.any():  # A paper edge can be thinner than a far pixel.
        solid = np.asarray(Image.fromarray(a.astype('uint8')*255).resize((n,n),Image.Resampling.BOX)) > 0
    ink, mask = cut(light, solid, 2 if f < 3 else 1, kind='grain', line=True)
    if f <= 3:
        # A sparse contact shadow lets the floor texture show through.
        floor = np.nonzero(solid)[0].max()
        base = np.nonzero(solid[max(0, floor-round(.07*n)):floor+1])[1]
        left, right = base.min(), base.max()
        y,x = np.ogrid[:n,:n]
        radius = max(.085*n, .57*(right-left))
        d = ((x-(left+right)/2)/radius)**2 + ((y-floor)/max(1.3,.021*n))**2
        shadow = (d < 1) & ((d < .42) | ((x+y)%2 == 0)) & ~solid
        ink |= shadow
        mask |= shadow
    i,m,x0,y0 = trim(ink,mask)
    return i,m,round(x0-n/2),round(208+w*R-n*foot+y0)


def spatter(wall, variant, f):
    """Small irregular pools and narrow downward runs in native 1-bit coordinates."""
    from random import Random
    r = Random(80+variant+7*wall)
    canvas = Image.new('L',(340,300))
    d = ImageDraw.Draw(canvas)
    for j in range(90):
        x,y = r.gauss(162,48),r.gauss(140,32)
        radius = r.uniform(8,26) if j<14 else r.uniform(1.5,7)
        if j<14: x = 160+(x-160)*.6
        d.ellipse((x-radius,y-radius,x+radius,y+radius),fill=255)
        if wall and j<10:
            d.line((x,y,x+1,y+r.randrange(42,140)),fill=255,width=r.randrange(3,9))
        if j%5==0:
            d.line((x,y,x+(x-160)*.78,y+(y-140)*.7),fill=255,width=5)
    w = round(WM[f-1]*(.75 if wall else .84))
    h = round(w*(.82 if wall else .235))
    mask = np.asarray(canvas.resize((w,h),Image.Resampling.LANCZOS))>68
    ink = mask.copy()
    ink[::4,1::5] = False
    y = 208+round(WM[f-1]*(.08 if wall else R)) - h//2
    return ink,mask,-w//2,y


def build():
    """name -> (ink, mask, x of the left edge from the middle of the view, y of the top)"""
    art = solid(); out = {}
    def put(name, l, a, f, tall, foot=.955, gain=1.): out[f'{name}{f}'] = distance(l, a, f, tall, foot, gain)
    for f in range(1, 6):
        for variant in (1,2):
            for wall,key in ((False,'pool'),(True,'stain')):
                out[key+str(variant)+'_'+str(f)] = spatter(wall,variant,f)
        g = .87 + f * .065
        for k, t in (('dog', .82), ('listener', .87), ('rats', .66)):
            for q in ('', '_b'): l, a = art[k + q]; put(k + q, l, a, f, t * (1.08 if q and f == 1 else 1), gain=g)
        for k, v in MEN.items():
            if k == 'hero': continue
            l, a = art['man_' + k]; put('man_' + k, l, a, f, .86, gain=g)
        for k, t in PROPS.items(): l, a = art['prop_' + k]; put(k, l, a, f, {'car': 1.35, 'tree': 1.6, 'trolley': 1.2}.get(k, .92), gain=g)
        for name,height in EXTRA.items():
            put(name,*art[name],f,height,gain=g)
            if '_side' in name:
                # Preserve handedness when walking around a fallen object.
                ink,mask,x,y = out[name+str(f)]
                out[name.replace('_side','_left')+str(f)] = (
                    ink[:,::-1],mask[:,::-1],-x-ink.shape[1],y)
    # Only a conversational partner in the centre gets the close perspective.
    for key in ['man_'+k for k in MEN if not k.endswith('_b')] + [k for k in atlas.POSES if k.startswith('man_')]:
        i,m,x,y=distance(*art[key],1,1.31,gain=.935)
        out['near_'+key+'1']=(i,m,x,y+38)
        if '_side' in key:
            out['near_'+key.replace('_side','_left')+'1']=(i[:,::-1],m[:,::-1],-x-i.shape[1],y+38)
    for k in WEAPONS:  # the same weapon dropped on the floor, a little squashed by the angle of the look
        ink = art['side_' + k]; h, w = ink.shape
        q = Image.fromarray(np.pad(ink, 1).astype('uint8') * 255); ImageDraw.floodfill(q, (0, 0), 90)  # what is outside the outline
        body = np.asarray(q)[1:-1, 1:-1] != 90
        l = np.zeros((480, 480)); a = np.zeros((480, 480), bool); y, x = 380, (480 - w) // 2
        l[y:y + h, x:x + w] = np.where(ink, .12, .95); a[y:y + h, x:x + w] = body
        for f in range(1, 6): out[f'gun_{k}{f}'] = distance(l, a, f, 1.02, .94)
    for key in art:
        if key.startswith('hand_'):
            i,m,x0,y0=trim(*art[key]); out[key]=(i,m,x0-240,y0)
    # Nobody meets friends from the side or from behind: they turn to the one who comes. Those pictures are not packed.
    friends = tuple(p + 'man_' + k for k in MEN if k not in ('guard', 'raider', 'shram', 'guard_b', 'raider_b', 'shram_b') for p in ('', 'near_')) + ('near_man_shram',)
    for key in [k for k in out if k.startswith(friends) and any(q in k for q in ('_side', '_left', '_rear')) or k.startswith(('man_hero', 'near_man_hero', 'near_man_guard', 'near_man_raider'))]: del out[key]
    for k in ('hole', 'spread', 'chip', 'scratch', 'crack1', 'crack2', 'fracture'):
        for f in (1, 2, 3): i, m = mark(k, f); n = len(i); i, m, x0, y0 = trim(i, m); out[f'{k}{f}'] = (i, m, x0 - n // 2, 208 - n // 2 + y0)
    for k in CAST:  # people on the picture of the station, the feet at 0, 0
        if k in ('shram', 'raider', 'hero'): continue
        l, a = art['man_' + k]; i, m, x0, y0 = trim(*cut(*scaled(l * 1.3, a, 44 if k == 'tasya' else 58), 1, line=True)); out['p_' + k] = (i, m, x0 - 240 - (22 if k == 'tasya' else 29), y0 - (42 if k == 'tasya' else 55))
    faces = {}
    for k, v in art.items():
        if k[:5] == 'face_': faces[k[5:]] = v
    # one sheet of 512 dots: things (64 and 32), weapons from the side (224 x 56, two in a row), the same small (96 x 28)
    pad = lambda a, w, h: np.pad(a, ((0, h - a.shape[0]), (0, w - a.shape[1]))); G = list(M.GUNS)
    side = np.vstack([np.hstack([pad(art['side_' + G[q]], 256, 56) if q < len(G) else np.zeros((56, 256), bool) for q in (r * 2, r * 2 + 1)]) for r in range(3)])
    sheet = np.vstack([icons.sheet(), side, pad(np.hstack([pad(art['tiny_' + g], 96, 28) for g in G]), 512, 28)])
    E = list(arsenal.ITEMS)  # the rest of the weapons below: small ones five in a row, then two big ones in a row
    tiny = np.vstack([pad(np.hstack([pad(art['tiny_' + g], 96, 28) for g in E[r * 5:r * 5 + 5]]), 512, 28) for r in range(3)])
    big = np.vstack([np.hstack([pad(art['side_' + E[q]], 256, 56) if q < len(E) else np.zeros((56, 256), bool) for q in (r * 2, r * 2 + 1)]) for r in range(8)])
    sheet = np.vstack([sheet, tiny, big])
    return out, faces, sheet


if __name__ == '__main__':
    import time; t = time.time(); out, faces, sheet = build(); print(len(out), 'pictures', round(time.time() - t, 1), 's')
    def show(names, w, h, n, path):
        s = Image.new('L', (n * w, (len(names) + n - 1) // n * h), 90)
        for q, k in enumerate(names):
            i, m = (out[k][:2]) if k in out else (faces[k], np.ones_like(faces[k])); s.paste(Image.fromarray(np.where(i, 0, 255).astype('uint8')), (q % n * w + 4, q // n * h + 4), Image.fromarray((m * 255).astype('uint8')))
        s.save(ROOT / 'build' / path)
    show(list(faces), 200, 214, 10, 'actors_faces.png'); show(['man_' + k + '1' for k in MEN if k != 'hero'] + ['dog1', 'dog_b1', 'rats_b1', 'listener1', 'listener_b1'] + [k + '1' for k in PROPS], 200, 200, 10, 'actors_men.png')
    show(['hand_' + k for k in WEAPONS] + ['hole1', 'spread1', 'chip1', 'crack11', 'crack21', 'spread2', 'hole2'], 300, 270, 6, 'actors_hand.png')
