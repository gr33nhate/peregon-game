"""What stands out of the walls: niches with sculptures, pipes, cabinets. Real solid shapes (art/sculpt.c), lit once and kept as
a picture and a depth; art/blocks.py looks into them from the place where every piece of a wall is seen from.
    python art/reliefs.py [names]    build/reliefs.png to look at
One unit is the width of a cell; x goes right, y goes up, the wall is 1 x .862 around zero; z = 0 is its face, everything lies behind it."""
import ctypes as C, functools, hashlib, math, pathlib, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from models import Model, Shape, Skin, lib, rot
ROOT = pathlib.Path(__file__).resolve().parent.parent
D = .2   # how deep a niche is
N = 512


def niche(arch=True, x=.40, y0=-.35, y1=.36, d=D):
    m = Model(); m.skin('wall', 1.); m.skin('stone', .93, .15, .0015, 30); m.skin('pale', 1.05, .3); m.skin('dark', .3, .5); m.skin('black', .05, .4); m.skin('iron', .5, .9); m.skin('steel', .8, 1.); m.skin('glow', .2, 0, 0, 1, 1, .9)
    m.box((0, 0, -d - .1), (1, 1, .1), 'wall'); m.box((0, 0, -d / 2), (1, 1, d / 2), 'wall')
    if arch: m.box((0, (y0 + y1 - x) / 2, 0), (x, (y1 - x - y0) / 2, d + .0005), 'wall', cut=True); m.tube((0, y1 - x, -d - .0005), (0, y1 - x, .1), x, 'wall', cut=True); m.box((0, y0 - .3, -d / 2), (1, .3, d / 2), 'wall')
    else: m.box((0, (y0 + y1) / 2, 0), (x, (y1 - y0) / 2, d + .0005), 'wall', cut=True)
    m.frame = len(m.shapes); return m
def ring(m, c, r, t, s, n=28, a0=0, a1=360, k=0.):
    p = [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)), c[2]) for a in np.linspace(a0, a1, n)]
    m.path(p, [t] * n, s, k)
def plinth(m, w=.3): m.box((0, -.325, -.1), (w, .03, .095), 'stone', e=.01)


# ---- sculptures: one for every place that has to be recognised ----
def gasmask():
    m = niche(); m.ball((0, .06, -.13), (.235, .28, .12), 'stone'); m.ball((0, -.07, -.08), (.17, .17, .075), 'stone', .06)
    for s in (-1, 1): m.tube((s * .1, .075, -.08), (s * .108, .075, -.012), .088, 'pale', e=.01); m.ball((s * .106, .075, -.012), (.064, .064, .012), 'black')
    m.tube((0, -.13, -.08), (0, -.15, -.005), .072, 'stone', e=.012); m.tube((0, -.15, -.02), (0, -.152, 0), .046, 'dark')
    m.path([(0, -.17, -.05), (.04, -.25, -.07), (.13, -.31, -.1), (.26, -.33, -.13)], [.05] * 4, 'stone')
    for i in range(9): t = i / 8; q = np.array([.02 + .22 * t, -.22 - .11 * math.sin(t * 1.5), -.065 - .06 * t]); m.ball(q, (.058, .058, .045), 'stone')
    for y in (.17, .24): m.limb((-.21, y - .05, -.09), (0, y + .03, -.02), .014, .014, 'pale'); m.limb((0, y + .03, -.02), (.21, y - .05, -.09), .014, .014, 'pale')
    return m
def train():
    m = niche(False, .43, -.38, .37); m.box((0, .0, -.13), (.33, .31, .08), 'stone', e=.06); m.box((0, .0, -.075), (.29, .27, .05), 'stone', e=.05)
    for s in (-1, 1):
        m.box((s * .135, .09, -.03), (.115, .1, .03), 'pale', e=.02); m.box((s * .135, .09, -.012), (.095, .08, .012), 'black', e=.01)
        m.tube((s * .19, -.12, -.06), (s * .19, -.12, -.004), .052, 'pale', e=.01); m.ball((s * .19, -.12, -.008), (.036, .036, .012), 'glow')
        m.box((s * .33, -.36, -.1), (.02, .05, .1), 'steel')
    m.box((0, .235, -.03), (.13, .025, .02), 'black', e=.008); ring(m, (0, -.1, -.022), .05, .016, 'pale'); m.box((0, -.235, -.04), (.27, .03, .035), 'dark', e=.01); m.tube((0, -.24, -.05), (0, -.24, 0), .04, 'steel', e=.01)
    for y in (-.19, -.02): m.box((0, y, -.026), (.27, .008, .012), 'pale')
    return m
def gear():
    m = niche(); m.tube((0, .02, -.15), (0, .02, -.07), .235, 'stone', e=.01)
    for i in range(12): a = i * 30; m.box((.25 * math.cos(math.radians(a)), .02 + .25 * math.sin(math.radians(a)), -.11), (.045, .034, .04), 'stone', R=rot(z=a), e=.008)
    m.tube((0, .02, -.1), (0, .02, .05), .155, 'stone', cut=True); m.tube((0, .02, -.19), (0, .02, -.12), .16, 'dark')
    m.limb((-.21, -.23, -.05), (.17, .2, -.04), .026, .024, 'pale'); m.box((.17, .2, -.045), (.05, .115, .04), 'pale', R=rot(z=-42), e=.012)         # a hammer
    m.limb((.21, -.23, -.07), (-.15, .18, -.07), .03, .024, 'stone'); ring(m, (-.18, .215, -.065), .058, .03, 'stone', 16, 150, 455)                       # a key
    plinth(m, .24); return m
def helmet():
    m = niche(); m.ball((0, -.36, -.16), (.36, .2, .12), 'stone'); m.limb((0, -.26, -.13), (0, -.08, -.12), .09, .085, 'stone', .04)
    for s in (-1, 1): m.box((s * .09, -.235, -.055), (.085, .03, .03), 'pale', R=rot(z=s * -34), e=.012)
    m.ball((0, .03, -.11), (.125, .17, .095), 'stone', .02); m.ball((0, .0, -.015), (.024, .045, .022), 'stone', .03); m.box((0, -.065, -.022), (.045, .01, .01), 'dark', .02, e=.008); m.ball((0, -.115, -.035), (.055, .035, .025), 'stone', .03)
    for s in (-1, 1): m.ball((s * .052, .04, -.02), (.03, .016, .014), 'dark'); m.box((s * .052, .07, -.018), (.04, .009, .014), 'stone', .02, R=rot(z=s * -8), e=.008)
    m.ball((0, .14, -.11), (.2, .19, .11), 'pale'); m.box((0, .0, 0), (.16, .098, .3), 'pale', cut=True) if 0 else None; m.ball((0, .1, -.09), (.235, .035, .11), 'pale', .03)
    for s in (-1, 1): m.limb((s * .14, .08, -.05), (s * .05, -.14, -.035), .011, .011, 'dark')
    ring(m, (0, .2, -.012), .03, .009, 'stone', 12); return m
def fish():
    m = niche(False, .44, -.3, .3)
    for i in range(3): m.path([(x, -.2 + i * -.03 + .022 * math.sin(x * 26 + i * 2), -.15 + i * .03) for x in np.linspace(-.46, .46, 24)], [.02] * 24, 'stone')
    c = [(.36, .07, -.1), (.24, .06, -.1), (.08, .04, -.11), (-.1, .03, -.11), (-.24, .07, -.11), (-.32, .13, -.11)]
    m.path(c, [.012, .06, .098, .082, .046, .02], 'stone', .05); m.limb((.36, .07, -.1), (.42, .1, -.1), .016, .007, 'stone', .02)
    for a, b in (((-.32, .13, -.1), (-.42, .27, -.1)), ((-.32, .13, -.1), (-.41, .03, -.1))): m.limb(a, b, .03, .008, 'pale')
    for i in range(9): x = .2 - i * .052; y = np.interp(x, [-.32, -.24, -.1, .08, .24], [.13, .07, .03, .04, .075]); r = np.interp(x, [-.32, -.24, -.1, .08, .24], [.02, .046, .082, .098, .06]); m.ball((x, y + r * .62, -.11 + r * .8), (.02, .017, .014), 'pale')
    m.limb((.1, -.04, -.03), (.02, -.14, -.03), .03, .008, 'pale'); m.limb((-.06, .11, -.05), (-.14, .2, -.05), .03, .008, 'pale'); m.ball((.27, .085, -.05), (.014, .014, .012), 'black'); m.limb((.205, .11, -.045), (.19, .02, -.03), .007, .007, 'dark')
    return m
def wheat():
    m = niche()
    for i in range(7):
        a = math.radians((i - 3) * 13); z = -.12 + .03 * (i % 2) + .03 * math.cos(a); X = lambda t: (t * math.sin(a) * 1.05, -.13 + t * math.cos(a), z)
        m.limb((-.06 * math.sin(a), -.31, z), X(.18), .012, .01, 'stone')
        for j in range(6):
            p = np.array(X(.2 + j * .04))
            for s in (-1, 1): q = np.array([math.cos(a) * s, -math.sin(a) * s, 0]); m.ball(p + q * .017 + [0, 0, .012], (.014, .028, .016), 'pale', R=rot(z=-math.degrees(a) - s * 24))
        m.limb(X(.42), X(.49), .009, .002, 'stone')
    m.box((0, -.13, -.075), (.085, .025, .06), 'stone', e=.02); m.limb((.03, -.13, -.02), (.1, -.24, -.03), .016, .012, 'stone'); m.limb((-.03, -.13, -.02), (-.1, -.23, -.03), .016, .012, 'stone'); plinth(m, .24); return m
def book():
    m = niche(); 
    for s in (-1, 1):
        for i in range(4): m.box((s * .135, -.09 - i * .012, -.055 - i * .02), (.135 + i * .006, .012, .1), 'pale' if i < 3 else 'dark', R=rot(z=s * 13, x=32), e=.006)
        for j in range(4): m.box((s * .135, -.075 + (j - 1.5) * -.02, -.03 + (j - 1.5) * .032), (.095, .004, .006), 'dark', R=rot(z=s * 13, x=32))
    m.limb((0, -.1, -.13), (0, .1, -.13), .02, .02, 'stone'); m.ball((0, .11, -.12), (.055, .022, .05), 'stone')
    for x, y, r in ((0, .17, .05), (.012, .215, .034), (-.004, .26, .018), (-.026, .2, .026)): m.ball((x, y, -.11), (r, r * 1.35, r), 'pale', .03)
    for i in range(9): a = math.radians(20 + i * 17.5); m.limb((.13 * math.cos(a), .18 + .13 * math.sin(a), -.18), (.24 * math.cos(a), .17 + .2 * math.sin(a), -.18), .012, .004, 'stone')
    plinth(m, .27); return m
def clock():
    m = niche(False, .4, -.38, .38); m.tube((0, 0, -.2), (0, 0, -.06), .33, 'stone', e=.02); ring(m, (0, 0, -.055), .31, .035, 'pale', 40); m.tube((0, 0, -.07), (0, 0, -.052), .28, 'pale')
    for i in range(12): a = i * 30; q = 3 if i % 3 == 0 else 1; m.box((.23 * math.sin(math.radians(a)), .23 * math.cos(math.radians(a)), -.045), (.008 * q ** .6, .03 if q == 3 else .018, .012), 'black', R=rot(z=-a))
    m.limb((0, 0, -.03), (-.115, .075, -.03), .017, .012, 'black'); m.limb((0, 0, -.022), (.05, .19, -.022), .013, .008, 'black'); m.ball((0, 0, -.02), .025, 'steel'); return m
def owl():
    m = niche(); m.ball((0, -.08, -.11), (.17, .22, .1), 'stone'); m.ball((0, .14, -.1), (.165, .125, .1), 'stone', .05)
    for s in (-1, 1):
        m.limb((s * .1, .22, -.09), (s * .15, .31, -.1), .035, .006, 'stone', .02); m.tube((s * .068, .145, -.05), (s * .072, .145, -.006), .058, 'pale', e=.012); m.ball((s * .072, .145, -.004), (.027, .027, .01), 'black')
        m.ball((s * .155, -.08, -.09), (.055, .19, .075), 'stone', .01, R=rot(z=s * 7))
        for i in range(4): m.limb((s * (.15 + i * .004), .0 - i * .055, -.022), (s * .19, -.05 - i * .055, -.05), .01, .006, 'dark')
        for i in range(3): m.limb((s * .06 + (i - 1) * .025, -.28, -.05), (s * .06 + (i - 1) * .03, -.31, -.012), .014, .01, 'pale')
    m.limb((0, .125, -.012), (0, .075, -.004), .02, .006, 'pale')
    for j in range(4):
        for i in range(-2, 3 - j % 2): m.ball(((i + .5 * (j % 2)) * .045, .01 - j * .055, -.018 - .5 * ((i + .5 * (j % 2)) * .045) ** 2 * 5), (.02, .024, .012), 'pale')
    plinth(m, .26); return m
def person(m, x=0, s=1., lean=0, skirt=False):  # a standing body without arms; s: its height
    q = lambda a, b, c: (x + a * s, -.3 + b * s, c); r = lambda v: v * s
    if skirt: m.path([q(0, .36, -.11), q(0, .2, -.11), q(0, .02, -.11)], [r(.07), r(.1), r(.125)], 'stone', .02)
    else:
        for k in (-1, 1): m.path([q(k * .04, .32, -.11), q(k * .055, .16, -.1), q(k * .06, .02, -.11)], [r(.055), r(.045), r(.034)], 'stone', .015); m.ball(q(k * .065, .012, -.075), (r(.034), r(.02), r(.055)), 'stone')
    m.path([q(0, .34, -.11), q(lean, .5, -.105)], [r(.075), r(.098)], 'stone', .03); m.limb(q(lean, .55, -.11), q(lean, .6, -.1), r(.035), r(.035), 'stone', .01); m.ball(q(lean, .655, -.095), (r(.05), r(.064), r(.055)), 'stone')
    m.ball(q(lean, .65, -.045), (r(.01), r(.018), r(.012)), 'stone', .015); return q, r
def miner():
    m = niche(); q, r = person(m, -.02, .83); m.ball(q(0, .69, -.095), (r(.062), r(.05), r(.066)), 'pale'); m.box(q(0, .675, -.08), (r(.07), r(.008), r(.07)), 'pale', e=.006); m.tube(q(0, .7, -.05), q(0, .7, -.012), r(.022), 'pale')
    m.path([q(.085, .53, -.1), q(.19, .45, -.075), q(.13, .56, -.035)], [r(.036), r(.031), r(.027)], 'stone', .01); m.path([q(-.085, .53, -.1), q(-.175, .41, -.08), q(-.1, .33, -.03)], [r(.036), r(.031), r(.027)], 'stone', .01)
    m.limb(q(-.13, .3, -.025), q(.26, .68, -.03), .015, .015, 'pale'); m.box(q(.265, .685, -.035), (.036, .078, .034), 'pale', R=rot(z=-45), e=.01)
    m.box(q(0, .37, -.05), (r(.08), r(.012), r(.045)), 'dark', e=.006); plinth(m, .26); return m
def mother():
    m = niche(); q, r = person(m, -.07, .86, skirt=True); m.ball(q(0, .67, -.105), (r(.062), r(.07), r(.06)), 'pale', .01); m.ball(q(0, .645, -.055), (r(.036), r(.046), r(.022)), 'stone'); m.ball(q(0, .5, -.05), (r(.05), r(.045), r(.03)), 'stone', .03)
    Q, R = person(m, .15, .54, skirt=True); m.ball(Q(0, .67, -.105), (R(.066), R(.075), R(.064)), 'stone')
    m.path([q(.085, .52, -.09), q(.16, .4, -.06), q(.215, .3, -.045)], [r(.034), r(.028), r(.022)], 'stone', .01); m.path([Q(-.07, .52, -.09), Q(-.05, .7, -.05)], [R(.03), R(.024)], 'stone')
    m.path([q(-.085, .52, -.09), q(-.13, .38, -.06), q(-.05, .34, -.02)], [r(.034), r(.028), r(.022)], 'stone', .01); m.box(q(-.03, .38, -.018), (r(.055), r(.045), r(.014)), 'pale', R=rot(z=12), e=.008); plinth(m, .29); return m
def snake():
    m = niche(); m.limb((0, -.27, -.12), (0, .02, -.12), .024, .02, 'stone'); m.ball((0, -.29, -.12), (.12, .035, .08), 'stone', .03); m.ball((0, .12, -.11), (.17, .11, .09), 'stone'); m.box((0, .24, -.1), (.3, .09, .3), 'stone', cut=True) if 0 else None
    m.tube((0, .175, -.11), (0, .2, -.11), .001, 'stone'); ring(m, (0, .15, -.1), .001, .001, 'stone', 3); m.box((0, .165, -.105), (.18, .014, .085), 'pale', e=.012)
    p = [];
    for t in np.linspace(0, 1, 44): a = t * 4.4 * math.pi; w = .1 - .035 * t; p.append((w * math.sin(a), -.27 + .33 * t, -.115 + (.085 if 1 else 0) * math.cos(a)))
    p += [(.16, .1, -.06), (.2, .18, -.05), (.18, .26, -.05), (.1, .285, -.045), (.045, .25, -.04)]; m.path(p, [.012 + .014 * min(1, i / 12) for i in range(len(p))], 'pale', .004); m.ball((.04, .245, -.036), (.036, .024, .022), 'pale', .01, R=rot(z=35)); m.ball((.03, .255, -.016), .007, 'black')
    return m
def anchor():
    m = niche(); m.limb((0, .2, -.08), (0, -.24, -.08), .026, .034, 'stone'); ring(m, (0, .265, -.08), .055, .018, 'pale', 20); m.limb((-.15, .15, -.07), (.15, .15, -.07), .021, .021, 'stone')
    ring(m, (0, -.03, -.08), .22, .03, 'stone', 22, 200, 340)
    for s in (-1, 1): m.ball((s * .152, .15, -.07), .03, 'stone'); m.limb((s * .205, -.11, -.08), (s * .235, .0, -.07), .045, .006, 'pale')
    for i in range(15): t = i / 14; m.ball((.06 * math.sin(t * 9) + .02, .24 - t * .48, -.035 - .012 * math.cos(t * 9)), (.017, .024, .014), 'pale', R=rot(z=50 * math.cos(t * 9) + (90 if i % 2 else 0)))
    return m
def torch():
    m = niche(); m.path([(-.02, -.36, -.13), (0, -.18, -.1)], [.085, .06], 'stone', .02); m.box((-.012, -.27, -.075), (.085, .02, .07), 'pale', e=.015); m.limb((.0, -.2, -.05), (.0, .1, -.06), .032, .05, 'pale')
    m.ball((0, -.1, -.085), (.075, .07, .06), 'stone', .03)
    for i in range(4): m.path([(-.062, -.06 - i * .034, -.06), (-.03, -.055 - i * .034, -.018), (.035, -.06 - i * .034, -.02)], [.02, .021, .018], 'stone', .004)
    m.limb((.075, -.12, -.07), (.045, -.02, -.022), .023, .018, 'stone', .01); m.box((0, .1, -.06), (.075, .018, .06), 'stone', e=.01)
    for x, y, r in ((0, .16, .062), (.03, .21, .048), (-.032, .22, .042), (.012, .27, .034), (-.01, .315, .018), (.058, .255, .018)): m.ball((x, y, -.07), (r, r * 1.3, r), 'pale', .03)
    return m


# ---- things that serve ----
def pipes(kind=0):
    m = niche(False, 1, -.33, .33, .17)
    for y, r in ((.24, .05), (.08, .035), (-.2, .065)):
        m.tube((-1, y, -.085), (1, y, -.085), r, 'stone')
        for x in (-.36, .3): m.tube((x - .022, y, -.085), (x + .022, y, -.085), r + .017, 'pale', e=.006)
    for x in (-.17, .44): m.box((x, 0, -.16), (.018, .32, .014), 'iron')
    if kind:
        m.limb((0, -.2, -.085), (0, .02, -.06), .04, .035, 'iron'); ring(m, (0, .02, -.022), .15, .021, 'pale', 30); a0 = 45 if kind == 1 else 0
        for a in (0, 90): c, s = math.cos(math.radians(a + a0)) * .15, math.sin(math.radians(a + a0)) * .15; m.limb((-c, .02 - s, -.025), (c, .02 + s, -.025), .013, .013, 'pale')
        m.ball((0, .02, -.022), (.036, .036, .022), 'steel')
    return m
def lockers(empty):
    m = niche(False, .46, -.42, .37, .16)
    for i in range(4):
        x = -.342 + i * .228
        if empty and i != 2: m.box((x, -.02, -.155), (.1, .37, .004), 'black'); m.box((x + .1, -.02, -.07), (.006, .37, .065), 'stone'); m.box((x, .2, -.1), (.1, .006, .05), 'iron'); continue
        m.box((x, -.02, -.085), (.106, .375, .065), 'stone', e=.008)
        for y in (.22, .25, .28): m.box((x, y, -.02), (.055, .006, .008), 'black')
        m.box((x + .075, -.02, -.014), (.009, .045, .012), 'dark', e=.004); m.box((x, .13, -.017), (.035, .016, .004), 'pale')
    return m
def switches(on):
    m = niche(False, .4, -.33, .36, .18); m.box((0, .015, -.13), (.34, .3, .06), 'stone', e=.012); m.box((0, .16, -.072), (.27, .11, .012), 'dark', e=.006)
    for x in (-.17, 0, .17): m.tube((x, .16, -.07), (x, .16, -.035), .056, 'pale', e=.006); m.ball((x, .16, -.035), (.044, .044, .016), 'glow' if on else 'black')
    for x in (-.2, .2): m.box((x, -.13, -.055), (.045, .1, .02), 'dark', e=.006); m.box((x, -.13 + (.05 if on else -.05), -.03), (.028, .036, .026), 'pale', e=.008)
    for s in (-1, 1): m.limb((s * .06, -.12, -.06), (s * .06, -.12 + (.1 if on else -.1), -.018), .013, .013, 'steel')
    m.limb((-.085, -.12 + (.1 if on else -.1), -.018), (.085, -.12 + (.1 if on else -.1), -.018), .021, .021, 'pale'); return m
def firstaid(empty):
    m = niche(False, .36, -.26, .32, .17)
    if empty: m.box((0, .03, -.165), (.3, .24, .004), 'black'); m.box((0, .03, -.11), (.3, .008, .05), 'pale'); m.box((-.3, .03, -.08), (.008, .24, .08), 'pale'); m.box((.3, .03, -.08), (.008, .24, .08), 'pale'); m.box((0, -.2, -.1), (.3, .01, .07), 'pale'); m.tube((.12, .06, -.1), (.12, .1, -.1), .028, 'stone')
    else: m.box((0, .03, -.1), (.3, .24, .07), 'pale', e=.015); m.box((0, .03, -.022), (.045, .15, .016), 'black', e=.004); m.box((0, .03, -.022), (.15, .045, .016), 'black', e=.004); m.box((.27, .03, -.024), (.012, .035, .014), 'dark')
    return m
def shelving(books, empty):
    m = niche(False, .455, -.4, .39, .2); r = __import__('random').Random(5 + books * 7 + empty)
    for i in range(4 if books else 3):
        h = .19 if books else .255; y = .385 - (i + 1) * h; m.box((0, y, -.1), (.455, .011, .095), 'pale'); x = -.43
        while x < .4:
            if books:
                w, q = r.uniform(.014, .032), r.uniform(.055, .08)
                if empty and r.random() < .9: x += .08; continue
                m.box((x + w, y + .011 + q, -.1 - r.uniform(0, .03)), (w - .002, q, .07), r.choice(('stone', 'pale', 'iron', 'dark', 'pale')), e=.004); x += 2 * w
            else:
                w, q = r.uniform(.035, .075), r.uniform(.035, .095)
                if empty and r.random() < .8: x += .15; continue
                z = r.uniform(-.12, -.07)
                if r.random() < .5: m.box((x + w, y + .011 + q, z), (w, q, .05), r.choice(('stone', 'iron', 'pale')), e=.008); m.box((x + w, y + .011 + q, z + .05), (w * .6, q * .3, .003), 'pale')
                else: m.tube((x + w, y + .011, z), (x + w, y + .011 + 2 * q, z), min(w, .055), r.choice(('stone', 'pale', 'iron')), e=.006); m.tube((x + w, y + .011 + 2 * q, z), (x + w, y + .03 + 2 * q, z), min(w, .055) * .6, 'dark')
                x += 2 * w + .015
    return m
def radio():
    m = niche(False, .43, -.33, .3, .19); m.box((0, -.05, -.1), (.36, .23, .08), 'stone', e=.02); m.box((-.16, .05, -.02), (.14, .075, .01), 'pale', e=.006); m.limb((-.26, .0, -.008), (-.12, .09, -.006), .006, .006, 'black')
    for x in (.09, .25): m.tube((x, .06, -.03), (x, .06, 0), .045, 'dark', e=.01); m.limb((x, .06, -.002), (x + .02, .095, -.002), .006, .006, 'pale')
    for i in range(6): m.box((-.02, -.08 - i * .032, -.02), (.29, .008, .008), 'black')
    m.limb((.3, .18, -.1), (.36, .3, -.1), .008, .005, 'steel'); return m
def phone():
    m = niche(True, .3, -.3, .36, .19); m.box((0, -.0, -.13), (.17, .23, .06), 'dark', e=.03); m.tube((.02, .03, -.07), (.02, .03, -.04), .1, 'pale', e=.01); m.tube((.02, .03, -.05), (.02, .03, -.03), .04, 'dark')
    for i in range(9): a = math.radians(40 + i * 32); m.tube((.02 + .072 * math.cos(a), .03 + .072 * math.sin(a), -.042), (.02 + .072 * math.cos(a), .03 + .072 * math.sin(a), -.036), .013, 'black')
    m.limb((-.18, -.13, -.055), (-.18, .16, -.055), .024, .024, 'pale'); 
    for y in (-.14, .17): m.ball((-.17, y, -.045), (.046, .04, .04), 'pale', .01)
    m.path([(-.18, -.17, -.06), (-.13, -.26, -.08), (0, -.25, -.1), (.05, -.2, -.12)], [.009] * 4, 'black'); return m


RELIEF = {'gasmask': gasmask, 'train': train, 'gear': gear, 'helmet': helmet, 'fish': fish, 'wheat': wheat, 'book': book, 'clock': clock, 'owl': owl, 'miner': miner, 'mother': mother, 'snake': snake, 'anchor': anchor, 'torch': torch}
THING = {'pipe': pipes, 'valve': lambda: pipes(1), 'valve1': lambda: pipes(2), 'locker': lambda: lockers(0), 'locker0': lambda: lockers(1), 'switch': lambda: switches(0), 'switch1': lambda: switches(1), 'med': lambda: firstaid(0), 'med0': lambda: firstaid(1),
         'shelf': lambda: shelving(0, 0), 'shelf0': lambda: shelving(0, 1), 'books': lambda: shelving(1, 0), 'books0': lambda: shelving(1, 1), 'radio': radio, 'phone': phone}
MODEL = {**{'rel_' + k: f for k, f in RELIEF.items()}, **THING}


@functools.lru_cache(4)
def carved(name):
    """light, depth behind the face of the wall, where the wall itself is seen: 512 x 512, the first row is the top."""
    m = MODEL[name](); W, H, ss = N, 441, 2; sh = (Shape * len(m.shapes))(*m.shapes); sk = (Skin * len(m.skins))(*m.skins)
    keep = ROOT / 'build/shots3d' / ('relief-' + hashlib.sha256(bytes(sh) + bytes(sk) + (ROOT / 'art/sculpt.c').read_bytes()).hexdigest()[:20] + '.npz'); keep.parent.mkdir(parents=True, exist_ok=True)
    if keep.exists(): q = np.load(keep); return q['l'], q['d'], q['w']
    w, h = W * ss, H * ss; l, d = np.zeros((h, w), 'float32'), np.zeros((h, w), 'float32'); a, i = np.zeros((h, w), 'uint8'), np.zeros((h, w), 'int32')
    v = lambda *q: (C.c_float * 3)(*q); p = lambda a: a.ctypes.data_as(C.c_void_p)
    lib().sculpt(sh, len(sh), sk, v(0, 0, 1), v(1, 0, 0), v(0, 1, 0), v(0, 0, -1), C.c_float(0), C.c_float(W * ss), w, h, C.c_float(3), C.c_float(1), v(-1.3, 1.6, 2.2), v(.5, .5, -.6), p(l), p(a), p(d), p(i))
    dep = np.clip(d - 1, 0, D); e = np.zeros((h, w), bool)
    for ax in (0, 1):
        x, y = (dep[1:], dep[:-1]) if ax == 0 else (dep[:, 1:], dep[:, :-1]); g = np.abs(x - y) > .012
        if ax == 0: e[1:] |= g; e[:-1] |= g
        else: e[:, 1:] |= g; e[:, :-1] |= g
    l = np.where(e & (i >= m.frame), 0, l); f = lambda a: np.asarray(Image.fromarray(a.astype('float32')).resize((N, N), Image.BOX)); q = f(l), f(dep), f(i < m.frame) > .5
    np.savez_compressed(keep, l=q[0], d=q[1], w=q[2]); return q


if __name__ == '__main__':
    names = sys.argv[1:] or list(MODEL); n = 8; __import__('multiprocessing').Pool(8).map(carved, names, 1); s = 230; o = Image.new('L', (n * s, (len(names) + n - 1) // n * s), 128)
    for q, k in enumerate(names): l, d, w = carved(k); o.paste(Image.fromarray((np.clip(l * np.where(w, .7, 1), 0, 1) * 255).astype('uint8')).resize((s - 6, int((s - 6) * .862))), (q % n * s, q // n * s))
    o.save(ROOT / 'build/reliefs.png'); print(o.size)
