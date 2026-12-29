"""Additional viewmodels. Coordinates are local to the grip, muzzle along -Z.
Each entry defines a display name, eye pose and bounds of the side elevation.
"""
import math
from models import rot, Model, gunskins, pistol

# Label, translation, rotation, side bounds (left, right, bottom, top).
ITEMS = {
    'axe': ('Топор', (10,-11,-40), (39,28,-27), (-32,11,-10,5)),
    'machete': ('Мачете', (11,-11,-40), (34,29,-13), (-38,9,-4,5)),
    'hammer': ('Кувалда', (10,-11,-42), (40,30,-22), (-31,12,-7,8)),
    'crowbar': ('Монтировка', (10,-11,-39), (39,27,-23), (-35,16,-6,5)),
    'cleaver': ('Тесак', (10,-10,-37), (45,30,-26), (-23,9,-6,4)),
    'pickaxe': ('Кирка', (11,-11,-43), (40,28,-19), (-31,12,-12,13)),
    'revolver': ('Револьвер', (8,-8.6,-34), (3,12,-7), (-23,7,-11,5)),
    'snub': ('Карманный револьвер', (8,-8,-31), (3,16,-10), (-14,7,-11,5)),
    'flare': ('Ракетница', (8,-9,-35), (3,12,-7), (-19,7,-11,5)),
    'silenced': ('Пистолет с глушителем', (8,-9,-35), (2,9,-6), (-34,7,-11,5)),
    'smg': ('Пистолет-пулемёт', (11,-11,-41), (2,8,-7), (-35,34,-15,7)),
    'drum': ('ПП с диском', (11,-12,-44), (2,7,-5), (-46,40,-13,6)),
    'lever': ('Рычажный карабин', (11,-12,-44), (2,6,-7), (-54,41,-10,6)),
    'auto': ('Автомат', (11,-12,-45), (2,6,-6), (-51,39,-16,7)),
    'crossbow': ('Арбалет', (11,-12,-48), (1,5,-4), (-48,33,-11,7)),
}
MELEE = {'axe','machete','hammer','crowbar','cleaver','pickaxe'}
SUPPORT = {'smg':(-17,-.8), 'drum':(-23,.2), 'lever':(-20,-.6),
           'auto':(-19,-.2), 'crossbow':(-19,-.5)}


def tool(m, name):
    if name == 'crowbar':
        m.path([(0,-3,-29),(0,-1,-31),(0,1,-31),(0,2,-29),
                (0,.7,-21),(0,.7,9),(0,2.5,14)],
               [.4,.8,.95,.95,.9,.9,.55],'steel',.32)
        m.box((0,-3.4,-28),(.99,.39,1.9),'pale',R=rot(20),e=.18)
        m.box((0,-3.8,-26.5),(.21,1,1.2),'hole',cut=True)
        m.tube((0,.7,-4),(0,.7,7),1.1,'grip',e=.2)
        return
    if name in ('machete','cleaver'):
        m.box((0,.7,2),(1.05,1.47,5.8),'grip',e=.65)
        m.box((0,.7,7.6),(1.2,1.7,.55),'steel',e=.28)
        for z in (-2,2,6):
            m.tube((-1.1,.7,z),(1.1,.7,z),.27,'brass')
        if name == 'cleaver':
            m.box((0,-1,-12.5),(.32,4,9.4),'steel',e=.25)
            m.box((0,-4.45,-12.5),(.36,.55,9.3),'brass',e=.1)
            m.tube((-1,1.45,-20),(1,1.45,-20),.8,'hole',cut=True)
            m.box((0,-4,-3),(1,3,1.8),'hole',R=rot(20),cut=True)
        else:
            m.box((0,.7,-3.4),(.8,2.65,.4),'brass',e=.22)
            m.box((0,.4,-19.7),(.27,2.5,16),'steel',e=.17)
            m.box((0,-1.71,-19.7),(.31,.42,16),'brass')
            m.box((0,4,-33),(1,3,7),'hole',R=rot(-42),cut=True)
            m.box((0,-3.8,-35),(1,2,6),'hole',R=rot(12),cut=True)
            for side in (-1,1):
                m.box((side*.27,1.6,-16),(.04,.21,10.5),'dark')
            for j in range(6):
                m.box((0,2.92,-6-j*1.4),(.5,.44,.32),'hole',R=rot(-25),cut=True)
        return
    m.path([(0,.7,10),(0,.7,5),(0,.65,-9),(0,1,-21),(0,.7,-29)],
           [1.62,1.25,1.13,1.42,1.35],'wood',.4)
    for z in (-6,-4,7,9):
        m.tube((0,.7,z),(0,.7,z+.9),1.56,'grip',e=.14)
    m.tube((0,.8,-24),(0,.8,-20),1.62,'dark',e=.25)
    if name == 'hammer':
        m.box((0,.7,-26),(2.45,5.3,2.85),'dark',e=.75)
        for sign in (-1,1):
            m.box((0,.7+sign*5.3,-26),(2.38,.85,2.72),'pale',e=.38)
            m.box((0,.7+sign*3.65,-26),(2.52,.18,2.9),'steel',e=.12)
    elif name == 'pickaxe':
        m.box((0,.7,-26),(1.85,2.5,2.2),'steel',e=.5)
        for sign in (-1,1):
            m.path([(0,.7,-26),(0,.7+sign*6,-25.5),(0,.7+sign*10,-24),
                    (0,.7+sign*12,-22)],[1.84,1.32,.83,.16],'pale',.38)
        m.box((0,11,-23.4),(1.9,1.65,.48),'steel',R=rot(35),e=.28)
    else:
        m.box((0,1.3,-26),(1.8,3.3,2.8),'dark',e=.48)
        m.ball((0,-3.7,-26),(1.15,5.3,4.85),'steel')
        m.box((0,-7.9,-26),(.54,1.1,5.3),'brass',e=.42)
        m.box((0,-3,-20.6),(2,2.6,2.3),'hole',R=rot(-27),cut=True)
        m.box((0,-2.4,-31.8),(2,3,2.6),'hole',R=rot(16),cut=True)
        m.tube((-1.86,.7,-26),(1.86,.7,-26),.54,'pale')


def handgun(m, name):
    if name == 'silenced':
        pistol(m,False)
        m.tube((0,1.5,-15),(0,1.5,-32),1.68,'dark',e=.28)
        for z in (-31,-21,-19,-17):
            m.tube((0,1.5,z),(0,1.5,z+.42),1.76,'steel',e=.1)
        return
    m.box((0,-5,1.6),(1.45,4.8,2.08),'wood',R=rot(-15),e=.9)
    m.ball((0,-8.4,2.65),(1.55,1.7,2.5),'wood')
    m.tube((-1.54,-6,2),(1.54,-6,2),.4,'brass')
    m.path([(0,-1,-5),(0,-3.9,-4.6),(0,-4.4,-2),(0,-3,0)],
           [.36,.34,.34,.4],'steel',.45)
    m.limb((0,-1,-2),(0,-3.4,-3.3),.45,.24,'dark')
    m.box((0,.4,1),(1.45,2.3,2.35),'steel',e=.6)
    m.limb((0,1.6,2.6),(0,3.35,4.4),.68,.37,'dark')
    m.box((0,3.32,4.35),(.72,.21,.65),'pale',e=.16)
    if name == 'flare':
        m.tube((0,1,-.3),(0,1,-17),2.7,'steel',e=.44)
        for z in (-17,-4,-1):
            m.tube((0,1,z),(0,1,z+.75),2.92,'brass',e=.16)
        m.tube((-2.8,-1,-4),(2.8,-1,-4),.76,'dark')
        return
    short = name == 'snub'
    tip = -12 if short else -22
    metal = 'dark' if short else 'pale'
    m.tube((0,.42,-.75),(0,.42,-7.45),2.72,metal,e=.28)
    for j in range(6):
        a = j*math.pi/3
        x,y = 2.88*math.cos(a),.42+2.88*math.sin(a)
        m.tube((x,y,-6.95),(x,y,-2.55),.72,'hole',cut=True)
        m.tube((x*.66,y*.66+.14,-1),(x*.66,y*.66,-.62),.56,'brass')
    m.box((0,3.35,-3.1),(.83,.38,5.25),'steel',e=.2)
    m.box((0,-1.96,-4),(1.2,.38,4.1),'steel',e=.21)
    m.tube((0,2,-7),(0,2,tip),1.18,metal,e=.15)
    m.box((0,3.13,(tip-7)/2),(.53,.24,(-tip-7)/2),metal)
    m.box((0,3.74,tip+1),(.25,.64,.87),'dark',e=.16)
    m.tube((0,.52,-7),(0,.52,tip+1),.66,'dark')
    for x in (-.62,.62):
        m.box((x,3.84,1.6),(.28,.41,.44),'dark',e=.12)


def draw(m,name):
    if name in MELEE:
        tool(m,name)
    elif name in SUPPORT:
        longarm(m,name)
    else:
        handgun(m,name)


def profile(name,w,h):
    m = Model()
    gunskins(m)
    draw(m,name)
    left,right,bottom,top = ITEMS[name][3]
    y,z = (bottom+top)/2,(left+right)/2
    zoom = min((w-5)/(right-left),(h-5)/(top-bottom))
    return m.shoot(w,h,(60,y,z),(0,y,z),zoom=zoom,far=130,size=40,
                   lamp=(-30,60,30),back=(.4,.9,-.3),ss=3,parts=.004)


def longarm(m,name):
    # Stock, trigger guard and sights are shared across the long guns.
    end = {'smg':30,'crossbow':29}.get(name,36)
    m.path([(0,-1,6),(0,-3,16),(0,-4,22),(0,-5,end)],
           [2.15,1.85,2.45,3.9],'wood' if name in ('lever','drum') else 'grip',.65)
    m.box((0,-5,end),(2.8,4.1,.61),'dark',e=.5)
    m.path([(0,-2,2),(0,-5,3),(0,-5,9),(0,-2,10)],[.38]*4,'steel',.5)
    m.limb((0,-2,5),(0,-4,4.4),.45,.25,'pale')
    m.box((0,.1,0),(2,2.3,10),'steel',e=.54)
    for x in (-.86,.86):
        m.box((x,3,6),(.37,.72,1),'dark',e=.16)
    for z in (-8,2,7):
        m.tube((-2.13,.7,z),(2.13,.7,z),.34,'pale')
    if name == 'crossbow':
        m.box((0,0,-24),(1.87,1.6,16),'grip',e=.42)
        for sign in (-1,1):
            m.box((sign*1.1,1.84,-23),(.38,.42,16),'steel',e=.14)
            m.path([(0,0,-37),(sign*10,0,-36),(sign*19,0,-32),(sign*23,0,-26)],
                   [1.65,1.28,.97,.73],'dark',.48)
            m.tube((sign*23,0,-26),(0,2.6,-3),.19,'brass')
            m.tube((sign*23,-1,-26),(sign*23,1,-26),1.66,'steel')
            m.box((sign*.63,2.66,-8),(.17,.82,3),'brass',R=rot(0,0,-sign*41))
        m.tube((0,2.6,-3),(0,2.6,-42),.37,'wood')
        m.limb((0,2.6,-41),(0,2.6,-46),1,.04,'pale')
        return
    tip = {'smg':-33,'drum':-44,'lever':-52,'auto':-49}[name]
    m.tube((0,1,-8),(0,1,tip),1.13,'steel',e=.13)
    m.box((0,2.77,tip+2),(.38,1.16,.78),'dark',e=.14)
    if name == 'lever':
        m.box((0,-.83,-22),(1.78,1.55,13),'wood',e=1)
        m.tube((0,-1.11,-33),(0,-1.11,-50),.9,'steel')
        for z in (-32,-46):
            m.box((0,.03,z),(1.94,2.39,.7),'dark',e=.56)
        m.path([(0,-3,4),(0,-7,7),(0,-8,14),(0,-7,17),(0,-4,15)],
               [.42]*5,'pale',.55)
        m.box((0,.21,0),(2.12,2.25,8),'brass',e=.54)
        m.limb((0,2,8),(0,4,11),.67,.52,'steel')
    elif name == 'drum':
        m.tube((-3.5,-5,-6),(3.5,-5,-6),6.15,'dark',e=.6)
        for x in (-3.6,3.6):
            m.tube((x,-5,-6),(x*1.06,-5,-6),4.83,'steel',e=.12)
            m.ball((x,-5,-6),1.4,'dark')
        m.tube((0,.6,8),(0,.6,-42),2.14,'steel',e=.34)
        for z in range(-39,-12,3):
            m.tube((-3,.91,z),(3,.91,z),.84,'hole',cut=True)
            m.box((0,2.7,z),(.65,.62,.81),'hole',cut=True)
        m.tube((0,.6,-41),(0,.6,-44),2.45,'dark',e=.28)
    elif name == 'auto':
        m.path([(0,-1,-4),(0,-8,-5),(0,-13,-8),(0,-13.6,-10)],
               [2.76,2.62,2.4,2.22],'dark',.65)
        m.tube((0,1,7),(0,1,-10),1.86,'dark',e=.5)
        m.box((0,-.4,-20),(2,1.82,10),'wood',e=.92)
        m.tube((0,2.51,-12),(0,2.51,-34),1.01,'steel')
        for z in (-12,-28,-34):
            m.box((0,1.23,z),(1.85,2.52,.64),'dark',e=.5)
        m.box((0,3.39,-8),(.98,.52,3.32),'steel',R=rot(5),e=.18)
        m.box((0,3,tip+2),(.5,2,.77),'steel')
        m.tube((0,1,tip),(0,1,tip+4),1.5,'dark',e=.28)
    else:
        m.box((0,-7,-5),(1.29,7.1,2),'grip',R=rot(8),e=.34)
        m.box((0,-.54,-17),(2.04,1.8,7.6),'dark',e=.72)
        for z in range(-23,-10,2):
            m.box((0,-.55,z),(2.22,1.91,.4),'steel',e=.32)
        m.box((0,4,0),(.83,.41,6),'dark',e=.23)
        for z in (-6,5):
            m.box((0,3,z),(.82,1.32,.79),'dark',e=.22)
        m.tube((-2,1,-2),(-4.5,1,-2),.48,'steel')
        m.ball((-4.4,1,-2),.85,'dark')
