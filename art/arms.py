"""First-person weapons and gloves rendered together, then printed in one bit.
    python art/arms.py    build/arms.png to look at"""
import pathlib, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import models as M, press, arsenal
from models import Model, rot
from people import Sheet, P, smooth, oval
ROOT = pathlib.Path(__file__).resolve().parent.parent
W, H = 480, 416


def outline(a, n):
    b = a.copy()
    for _ in range(n): c = b.copy(); c[1:] |= b[:-1]; c[:-1] |= b[1:]; c[:, 1:] |= b[:, :-1]; c[:, :-1] |= b[:, 1:]; b = c
    return b
def printed(l, a):
    # Preserve glints on curved steel, even when the whole surface is dark.
    from PIL import ImageFilter
    lum = np.sqrt(np.clip(l, 0, 1))
    blur = Image.fromarray((lum*255).astype('uint8')).filter(ImageFilter.GaussianBlur(4))
    detail = lum - np.asarray(blur)/255
    tone = lum * .98 + detail * 1.65
    return press.ink(tone, 'grain', k=1.2) & a | (outline(a, 2) & ~a), outline(a, 2)


# Camera at eye level. Positive z points back to the shoulder.
POSE = {
    'knife': ((10,-10,-37), (43,37,-17)),
    'pistol': ((8,-8.4,-33), (1,7,-7)),
    'double': ((11,-12,-44), (1,5,-6)),
    'pump': ((11,-12,-44), (1,5,-6)),
    'rifle': ((11,-13,-46), (1,6,-4)),
}


def sleeve(m, wrist, elbow):
    a, b = np.array(wrist), np.array(elbow)
    axis = (b-a)/np.linalg.norm(b-a)
    def at(t):
        return a + t*axis
    m.limb(a,b,3.5,6.4,'sleeve')
    m.tube(at(-.7),at(2),3.85,'grip',e=.38)
    m.tube(at(1.2),at(1.5),3.9,'stitch',e=.08)
    for t,r in [(2.7,4.4),(4,4.55),(7,4.9),(11,5.4)]:
        offset = np.array([.4,-.22,0])*(-1 if t==4 else 1)
        m.tube(at(t)-offset,at(t+1.8)+offset,r,'sleeve',e=.7)


def cradle(m,z,h):
    # Palm and thenar pad below the wood, fingers wrap up the far side.
    origin = m.t
    m.t = m._p((0,h,z))
    m.ball((-.6,-2.8,.1),(3.9,1.7,4.6),'hide',.45,R=rot(0,0,-12))
    m.limb((-1,-3,1),(-4.5,-5.3,4),2.6,3.05,'hide',1.2)
    for j in range(4):
        d = -3.3 + 2.05*j
        r = 1.02-.05*j
        m.path([(1,-3,d),(3,-2.1,d),(3.2,.2,d-.25),(2.1,1.2,d-.3)],
               [r,r,r*.9,r*.8],'hide',.35)
    m.ball((-3,-1.55,1.3),(1.7,2.5,3.15),'hide',.8,R=rot(14,0,8))
    m.path([(-3.5,-2,2),(-3.4,-.15,.2),(-3.1,.7,-2.4),(-2.7,.8,-4.3)],
           [1.65,1.35,1.12,.98],'hide',.48)
    m.path([(-4.3,-.4,.8),(-4.25,.25,-1.4),(-3.72,.4,-4)],
           [.09,.11,.07],'stitch')
    m.tube((-3.17,.58,-2.4),(-3.12,.63,-2.13),1.14,'grip',e=.1)
    m.ball((-4.32,-2.6,2.45),(.65,1.65,2.4),'grip',.2,R=rot(20,-10,-22))
    sleeve(m,(-4.7,-5.8,4.7),(-14,-20,24))
    m.t = origin


def grip(m,knife):
    # Right hand: the viewer sees the web, thumb and heel of the hand.
    origin, axes = m.t,m.R
    if knife:
        m.t = m._p((0,.7,1.7))
        m.R = axes @ rot(-90)
    else:
        m.t = m._p((0,-4.85,1.45))
        m.R = axes @ rot(-12)
    m.ball((1.75,-.4,1.6),(2.6,4.25,2.75),'hide',.7,R=rot(12,0,10))
    m.ball((.1,.05,3.1),(2.4,3.65,1.8),'hide',.55,R=rot(12,-20,0))
    m.limb((1.1,-1,3.4),(2.7,-3.6,7),2.7,3.15,'hide',1)
    for j in range(4):
        y = 3.05-2.02*j
        r = 1.03-.045*j
        if j==0 and not knife:
            m.path([(2.7,2,1),(2.25,2.7,-3),(1.3,2.4,-5.25),(-.6,2.1,-5.1)],
                   [1,.93,.83,.74],'hide',.28)
            continue
        z = -2 if knife else -2.85
        m.path([(2.5,y,.4),(2,y,z+.6),(.5,y-.18,z),(-1.65,y-.32,z+.32),(-2.17,y-.46,z+1.8),(-1.94,y-.6,z+3.1)],
               [r,r,r,r*.97,r*.9,r*.78],'hide',.24)
    m.path([(.5,.65,3.8),(-1.85,1.75,2.6),(-2.45,2.25,.5),(-2.4,2.35,-2.15)],
           [1.9,1.53,1.2,.98],'hide',.6)
    m.path([(-2.8,2.45,2.35),(-3.35,2.8,.35),(-3.13,2.8,-2.25)],
           [.085,.1,.06],'stitch')
    m.ball((1.7,-1.1,5.5),(2.35,2.3,.6),'grip',.25,R=rot(25,8,-20))
    # Raised welt follows the ball of the thumb.
    m.path([(-2.8,1.4,3.65),(-2,.9,4.5),(-1,-.2,5.03),
            (-.6,-1.25,5.3),(.35,-2.3,5.95),(1.5,-2.9,6.35)],
           [.12,.13,.14,.14,.14,.12],'grip')
    m.tube((-2.43,2.29,-.67),(-2.43,2.29,-.42),1.17,'grip',e=.09)
    sleeve(m,(2.8,-4.6,6.6),(8,-23,14)) if knife else sleeve(m,(2.8,-3.8,7.3),(11,-12,25))
    m.t,m.R = origin,axes


ACTION = {
    'knife': ((4,-5,-41),(18,58,-18)),
    'pistol': ((8,-7,-30),(11,8,-11)),
    'double': ((12,-10,-40),(10,6,-10)),
    'pump': ((12,-10,-41),(9,6,-10)),
    'rifle': ((11,-11,-43),(7,7,-6)),
}


def kick(name):  # a blow falls forward and to the left; a shot throws the barrel up
    (x,y,z),(a,b,c) = arsenal.ITEMS[name][1:3]
    return ((x-6,y+6,z-3),(a-22,b+18,c+6)) if name in arsenal.MELEE else ((x,y+1.6,z+3),(a+8,b+1,c-4))


def flash(name, ink, mask):
    # Project the actual barrel tip. Flames and sparks are behind the weapon.
    if name in arsenal.ITEMS:
        at,angles=kick(name)
        depth,level=-arsenal.ITEMS[name][3][0]+1,1.3
        power={'flare':80,'drum':72,'auto':70,'lever':62,'smg':58,'revolver':52,'snub':46,'silenced':17}[name]
    else:
        at,angles=ACTION[name]
        depth,level,power={'pistol':(16,1.5,48),'double':(52,1.2,79),
                           'pump':(51,1.6,71),'rifle':(62,1.1,56)}[name]
    x,y,z=rot(*angles) @ np.array([0,level,-depth])+at
    x,y=W/2-425*x/z,H/2+425*y/z
    v,u=np.mgrid[:H,:W]
    rng=np.random.default_rng(depth)
    dx,dy=(u-x)/power,(v-y)/power
    angle=np.arctan2(dy,dx)
    radius=np.hypot(dx,dy)
    ray=np.zeros_like(radius)
    for a in (-2.94,-2.47,-2.16,-1.89,-1.37,-.75,-.21,.28,2.55):
        diff=np.arctan2(np.sin(angle-a),np.cos(angle-a))
        ray+=rng.uniform(.42,1.15)*np.exp(-(diff/rng.uniform(.026,.095))**2)
    light=.42+ray-radius+.045*np.sin(angle*13)+rng.normal(0,.035,radius.shape)
    sparks=np.zeros_like(mask)
    for _ in range(36):
        a,l=rng.uniform(-3.4,.35),rng.uniform(.52,1.44)
        t=dx*np.cos(a)+dy*np.sin(a)
        sparks |= (np.abs(t-l)<rng.uniform(.02,.12)) & (np.abs(dx*np.sin(a)-dy*np.cos(a))<.016)
    white=((light>0)|sparks) & ~mask
    border=outline(white,1)&~white&~mask
    return ink|border,mask|white|border


def held(name,action=False):
    m = Model()
    M.gunskins(m)
    m.skin('sleeve',.16,.04,.07,1.2)
    m.skin('hide',.245,.36,.035,2.1)
    m.skin('stitch',.84,.08)
    if name in arsenal.ITEMS:
        at, turn = kick(name) if action else arsenal.ITEMS[name][1:3]
    else:
        at, turn = (ACTION if action else POSE)[name]
    m.R,m.t = rot(*turn),np.array(at,float)
    if name in arsenal.ITEMS:
        arsenal.draw(m,name)
    elif name == 'knife':
        # Taper the two faces into a point and grind a bright bevel.
        m.box((0,.7,2),(1.1,1.45,5.7),'grip',e=.65)
        m.box((0,.7,-3.6),(.75,3.1,.52),'steel',e=.32)
        m.box((0,.7,-12.8),(.24,1.7,8.9),'steel',e=.08)
        m.box((0,3.3,-20),(1,2,5),'hole',R=rot(-31),cut=True)
        m.box((0,-2.7,-21),(1,2,5),'hole',R=rot(17),cut=True)
        m.box((-.24,.96,-10.1),(.04,.22,5.2),'dark',e=.035)
        m.box((-.24,-.62,-10.6),(.05,.36,6.4),'brass',e=.04)
    else:
        getattr(M,name)(m,False)
    if name == 'pump':
        m.box((-2,1.35,8),(.06,.13,5.5),'steel')
        for z in (4,12):
            m.ball((-2,-.6,z),.32,'pale')
    if name == 'double':
        m.ball((-2.4,.25,6),.48,'steel')
        m.box((-2.4,1.45,7),(.04,.08,3),'dark')
    if name == 'pistol':
        m.box((-1.35,1,-7),(.04,.1,4.6),'dark')
        m.box((-1.21,-.65,-2),(.18,.24,1.6),'steel',e=.1)
    if name in arsenal.SUPPORT:
        cradle(m,*arsenal.SUPPORT[name])
    elif name in arsenal.ITEMS:
        grip(m,name in arsenal.MELEE)
    elif name in ('knife','pistol'):
        grip(m,name=='knife')
    else:
        cradle(m,*{'pump':(-20,-1.1),'rifle':(-18,0),'double':(-13,-.7)}[name])
    l,a = m.shoot(W,H,(0,0,0),(0,0,-1),f=425,far=140,size=54,
                  lamp=(-15,24,-16),back=(.65,.8,-.5),ss=3,parts=.01,pen=1)
    i,b = printed(l,a)
    if action and name != "knife" and name not in arsenal.MELEE and name != "crossbow": return flash(name,i,outline(b,1))
    return i,outline(b,1)


def side(name, w=224, h=56):
    """The weapon from the side for the inventory: black lines on white."""
    if name == 'knife':
        s = Sheet(w, h, w / 224); b = P(8, 28, 26, 20, 60, 17, 132, 17, 132, 36, 40, 36, 18, 33); m = s.fill(b, 1.); s.shade(P(8, 28, 132, 27, 132, 38, 18, 35), .5, 1., m); s.line(b + b[:1], 1.8, 1.8, 0.); s.fill(P(66, 20, 124, 20, 124, 23, 72, 23), 0.)
        g = P(132, 11, 139, 9, 142, 14, 142, 42, 136, 45, 131, 41); s.fill(g, .5); s.line(g + g[:1], 1.8, 1.8, 0.); q = smooth(P(142, 18, 170, 16, 206, 18, 214, 24, 212, 36, 204, 39, 172, 36, 142, 38)); m = s.fill(q, .4); s.round(m, 5, .6); s.line(q + q[:1], 1.8, 1.8, 0.)
        for x in (156, 178, 200): s.fill(oval(x, 27, 2.6), 1.); s.line(oval(x, 27, 2.6), 1., 1., 0.)
        l, a, sh, _ = s.done(); l = l * (1 - sh)
    else:
        l, a = (arsenal.profile if name in arsenal.ITEMS else M.aside)(name, w, h); l = np.where(l > 0, np.clip(l * 1.25, 0, 1) ** .62, 0)
    return np.where(a, press.ink(np.clip(l, 0, 1), 'steep', k=1.2), False) | (outline(a, 1) & ~a)


if __name__ == '__main__':
    bg = np.zeros((H, W), bool); y, x = np.mgrid[0:H, 0:W]; bg = press.ink(np.full((H, W), .55), 'front'); im = Image.new('L', (5 * 486, H), 128)
    for q, n in enumerate(('knife', 'pistol', 'double', 'pump', 'rifle')): i, m = held(n); im.paste(Image.fromarray(np.where(np.where(m, i, bg), 0, 255).astype('uint8')), (q * 486, 0))
    im.save(ROOT / 'build/arms.png'); 
    z = Image.new('L', (5 * 290, 330), 128); [z.paste(im.crop((q * 486 + 195, 90, q * 486 + 480, 416)), (q * 290, 0)) for q in range(5)]; z.resize((2175, 495), Image.LANCZOS).save(ROOT / 'build/arms_near.png')
