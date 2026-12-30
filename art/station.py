"""The home station, one solid model for three looks: the whole of it from above, one room near, a thing before your eyes.
    python art/station.py    build/station.png to look at"""
import math, multiprocessing as mp, pathlib, random, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import press
from models import Model, figure, punch, rot
from sprites import cut, scaled, trim
ROOT = pathlib.Path(__file__).resolve().parent.parent
# the plan: a room and its cell; the middle is the hall, the front corner is the gate; beyond it the track
ROOMS = {'radio': (0, 0), 'library': (1, 0), 'clinic': (2, 0), 'power': (0, 1), 'shop': (2, 1), 'water': (0, 2), 'kitchen': (1, 2)}
STEP = 2.1
SPOTS = [((-.48, -.6), 0), ((.5, -.6), 0), ((-.6, .42), 90)]     # where the three things of a room stand and how they are turned
def cell(q): return (q[0] - 1) * STEP, (q[1] - 1) * STEP


def skins(m):
    s = m.skin; s('floor', .62, 0, .003, 20); s('bare', .3, 0, .01, 9); s('tile', .74, .1, .002, 20); s('plank', .56, .1, .004, 16, 6); s('plate', .5, .3, .002, 20); s('wall', .8, 0, .003, 16); s('wall2', .6, 0, .003, 16); s('wood', .52, .2, .002, 14, 6); s('dark', .13, .2); s('steel', .66, .9); s('white', .98); s('iron', .34, .6)
    s('book', .85); s('book2', .3); s('green', .42, 0, .02, 20); s('light', 1., 0, 0, 1, 1, .9); s('cloth', .66, 0, .003, 30); s('black', .02); s('rock', .2, 0, .02, 5); s('soil', .16, 0, .012, 24); s('paper', .96)
    return m


def item(m, k, i, at=(0, 0), turn=0):
    """The thing number i (1..3) of the room k, about .9 wide, its face to +z."""
    R0, t0 = m.R, m.t; m.R, m.t = rot(0, turn), np.array([at[0], 0., at[1]]); b, t, p, o = m.box, m.tube, m.path, m.ball; r = random.Random(sum(map(ord, k)) * 7 + int(str(i)[0])); n = k + str(i)
    def table(w=.42, d=.24, h=.42, x=0., z=0.): b((x, h, z), (w, .028, d), 'wood', e=.008); [b((x + a * (w - .04), h / 2, z + c * (d - .04)), (.026, h / 2, .026), 'dark') for a in (-1, 1) for c in (-1, 1)]
    def lamp(x, z, h=.8): t((x, 0, z), (x, .025, z), .1, 'iron'); t((x, 0, z), (x, h, z), .017, 'steel'); m.limb((x, h - .04, z), (x, h + .08, z), .13, .05, 'light')
    if n == 'water1':
        t((-.12, .06, 0), (-.12, .8, 0), .25, 'steel', e=.05); [t((-.12, y, 0), (-.12, y + .035, 0), .262, 'iron') for y in (.18, .44, .68)]; t((-.12, .8, 0), (-.12, .9, 0), .09, 'iron'); [t((-.12 + a * .17, 0, c * .17), (-.12 + a * .17, .1, c * .17), .03, 'dark') for a in (-1, 1) for c in (-1, 1)]
        p([(-.12, .88, 0), (.26, .88, 0), (.26, .2, 0), (.26, .2, .2)], [.034] * 4, 'iron'); t((.26, .55, 0), (.26, .55, .1), .02, 'steel'); t((.26, .55, .1), (.26, .55, .125), .075, 'white'); t((-.02, .5, .23), (-.02, .5, .262), .07, 'white'); b((-.02, .52, .264), (.006, .03, .003), 'black'); t((.26, 0, .24), (.26, .13, .24), .1, 'steel', e=.01)
    if n == 'water2':
        t((-.42, .5, 0), (.42, .5, 0), .27, 'white', e=.05); [t((x, .5, 0), (x + .04, .5, 0), .283, 'iron') for x in (-.3, .02, .27)]; [b((x, .13, 0), (.045, .13, .24), 'dark') for x in (-.26, .28)]; t((0, .75, 0), (0, .83, 0), .09, 'iron'); p([(.12, .3, .25), (.12, .3, .33), (.12, .2, .33)], [.024] * 3, 'steel')
    if n == 'water3':
        b((0, .03, 0), (.4, .03, .3), 'white', e=.01); b((-.4, .48, 0), (.02, .48, .3), 'white'); b((0, .48, -.3), (.4, .48, .02), 'tile'); p([(.3, .1, -.26), (.3, .92, -.26), (.05, .92, -.1)], [.018] * 3, 'steel'); m.limb((.05, .92, -.1), (.05, .86, -.08), .03, .075, 'steel')
        t((-.4, .92, .3), (.4, .92, .3), .012, 'steel'); [t((-.36 + j * .06, .16, .3 + .02 * (j % 2)), (-.36 + j * .06, .92, .3 + .02 * (j % 2)), .034, 'cloth') for j in range(6)]; [b((-.1 + j * .16, .5, -.277), (.003, .44, .002), 'black') for j in range(3)]
    if n == 'kitchen1':
        b((-.05, .27, 0), (.36, .25, .26), 'iron', e=.02); b((-.05, .54, 0), (.4, .025, .29), 'dark', e=.01); b((-.18, .26, .262), (.13, .11, .012), 'dark'); b((-.18, .26, .272), (.09, .06, .006), 'light'); b((.14, .26, .262), (.09, .11, .012), 'steel'); t((.2, .56, -.14), (.2, 1.15, -.14), .06, 'steel')
        t((-.2, .56, .02), (-.2, .74, .02), .14, 'steel', e=.01); t((-.2, .74, .02), (-.2, .765, .02), .15, 'iron'); o((-.2, .79, .02), .025, 'black'); t((.08, .56, .08), (.08, .62, .08), .1, 'dark'); m.limb((.17, .61, .12), (.34, .63, .22), .016, .016, 'dark')
    if n in ('kitchen2', 'library1'):
        w, d, h, q = .43, .16, .98, 3 if n == 'kitchen2' else 4; b((0, h / 2, -d + .01), (w, h / 2, .015), 'wood'); [b((a * w, h / 2, 0), (.02, h / 2, d), 'wood') for a in (-1, 1)]
        for j in range(q + 1): b((0, .02 + j * (h - .03) / q, 0), (w, .016, d), 'wood')
        for j in range(q):
            y, x = .036 + j * (h - .03) / q, -w + .05
            while x < w - .07:
                if n == 'library1': e = r.uniform(.022, .04); g = r.uniform(.15, .2); b((x + e, y + g / 2, .03), (e * .88, g / 2, .1), r.choice(('book', 'book', 'book2', 'iron')), R=rot(0, 0, 9) if r.random() < .12 else None); x += e * 2 + .004
                elif j == 0: b((x + .11, y + .1, .02), (.1, .1, .12), 'cloth', e=.04); x += .26
                else: t((x + .05, y, .04), (x + .05, y + .14 + .05 * (j % 2), .04), .048, r.choice(('white', 'steel', 'iron')), e=.006); x += .115
    if n == 'kitchen3':
        for j in range(3):
            z, y = .2 - j * .19, .1 + j * .24; b((0, y, z), (.43, .07, .11), 'wood'); b((0, y + .06, z), (.4, .02, .085), 'soil')
            for q in range(8): x = -.36 + q * .1 + r.uniform(-.02, .02); h = r.uniform(.05, .1); e = r.uniform(.036, .058); t((x, y + .07, z), (x, y + .07 + h, z), .014, 'white'); o((x, y + .08 + h, z), (e, e * .62, e), 'white')
        [b((a * .43, .32, -.1), (.02, .32, .02), 'dark') for a in (-1, 1)]
    if n == 'power1':
        b((0, .05, 0), (.44, .05, .24), 'dark'); b((-.12, .3, 0), (.26, .2, .19), 'iron', e=.03); t((.14, .33, 0), (.42, .33, 0), .18, 'steel', e=.03); [t((.2 + j * .07, .33, 0), (.215 + j * .07, .33, 0), .187, 'dark') for j in range(3)]; b((-.12, .53, 0), (.18, .05, .1), 'steel', e=.015)
        [t((-.26 + j * .14, .55, 0), (-.26 + j * .14, .64, 0), .045, 'dark') for j in range(3)]; t((-.38, .32, 0), (-.44, .32, 0), .17, 'steel'); p([(-.3, .56, -.13), (-.3, .88, -.13), (-.3, .94, -.2)], [.04] * 3, 'steel'); [b((-.28 + j * .08, .3, .19), (.012, .12, .008), 'black') for j in range(5)]; t((.27, .5, 0), (.27, .56, 0), .04, 'white')
    if n == 'power2':
        for j in range(2):
            y = .06 + j * .4; b((0, y, 0), (.44, .02, .2), 'steel')
            for q in range(4): x = -.33 + q * .22; b((x, y + .14, .02), (.095, .12, .15), 'white' if (q + j) % 3 else 'iron', e=.01); b((x, y + .1, .172), (.06, .035, .004), 'black'); [t((x + a * .045, y + .26, .05), (x + a * .045, y + .3, .05), .018, 'dark') for a in (-1, 1)]
            p([(-.33, y + .3, .05), (-.11, y + .33, .05), (.11, y + .3, .05), (.33, y + .33, .05)], [.01] * 4, 'black')
        [b((a * .44, .46, c * .18), (.018, .46, .018), 'steel') for a in (-1, 1) for c in (-1, 1)]
    if n == 'power3':
        b((-.12, .5, -.05), (.3, .46, .09), 'iron', e=.012); b((-.12, .5, .045), (.27, .43, .008), 'plate')
        for j in range(3):
            for q in range(3): x, y = -.3 + q * .18, .24 + j * .24; t((x, y, .05), (x, y, .07), .055, 'white'); b((x + .012, y + .012, .072), (.006, .03, .003), 'black', R=rot(0, 0, -40 + 30 * q))
        for q in range(3): m.limb((-.3 + q * .18, .83, .06), (-.3 + q * .18, .88, .13), .02, .013, 'dark')
        lamp(.34, .06, .86)
    if n == 'clinic1':
        b((0, .26, 0), (.44, .06, .2), 'white', e=.03); b((.1, .325, 0), (.33, .03, .205), 'cloth', e=.02); b((-.33, .345, 0), (.085, .035, .14), 'white', e=.03); [t((x, 0, z), (x, .52 if x < 0 else .4, z), .016, 'steel') for x in (-.44, .44) for z in (-.19, .19)]; t((-.44, .52, -.19), (-.44, .52, .19), .016, 'steel'); t((.44, .4, -.19), (.44, .4, .19), .016, 'steel')
        t((-.36, 0, -.27), (-.36, 1.0, -.27), .013, 'steel'); b((-.36, .92, -.27), (.05, .08, .025), 'white', e=.02)
    if n == 'clinic2':
        b((0, .48, 0), (.34, .48, .16), 'white', e=.012); b((-.003, .5, .163), (.004, .44, .003), 'black'); b((-.17, .66, .162), (.12, .2, .004), 'dark'); b((.17, .66, .162), (.12, .2, .004), 'dark'); [t((a * .17 + x, .56 + .16 * j, .17), (a * .17 + x, .65 + .16 * j, .17), .025, 'white') for a in (-1, 1) for x in (-.06, .02, .085) for j in (0, 1)]
        b((.17, .28, .165), (.022, .08, .004), 'black'); b((.17, .28, .165), (.08, .022, .004), 'black'); b((-.03, .4, .17), (.01, .04, .01), 'steel'); b((.03, .4, .17), (.01, .04, .01), 'steel')
    if n == 'clinic3':
        t((0, 0, 0), (0, .4, 0), .07, 'steel'); b((0, .02, 0), (.2, .02, .16), 'iron', e=.01); b((0, .43, 0), (.43, .035, .17), 'white', e=.02); b((-.32, .48, 0), (.09, .025, .11), 'cloth', e=.02); p([(.3, 0, -.27), (.3, 1.05, -.27), (.02, 1.12, -.06)], [.02, .02, .016], 'steel'); m.limb((.02, 1.1, -.06), (.02, 1.0, -.04), .07, .2, 'white'); t((.02, .97, -.035), (.02, .955, -.03), .16, 'light')
    if n == 'shop1':
        table(.44, .22, .45); b((0, .8, -.22), (.42, .2, .012), 'plate'); [b((-.34 + j * .11, .82, -.2), (.014, .06 + .05 * (j % 3), .01), 'dark') for j in range(7)]; [b((-.34 + j * .22, .92, -.2), (.034, .022, .012), 'steel') for j in range(4)]; b((-.26, .53, .06), (.075, .055, .06), 'iron', e=.01); t((-.26, .53, .12), (-.26, .53, .2), .015, 'steel'); b((-.26, .6, .04), (.075, .02, .02), 'steel')
        b((.12, .49, .06), (.16, .013, .02), 'steel', R=rot(0, 24)); b((.3, .52, -.05), (.07, .045, .06), 'wood', e=.005); b((0, .16, 0), (.36, .015, .18), 'wood'); b((.15, .25, 0), (.12, .07, .1), 'iron')
    if n == 'shop2':
        b((0, .2, 0), (.42, .2, .18), 'iron', e=.02); b((0, .42, 0), (.44, .03, .2), 'steel', e=.01); b((-.3, .58, 0), (.13, .14, .15), 'plate', e=.03); t((-.17, .58, 0), (-.06, .58, 0), .1, 'steel'); t((-.06, .58, 0), (.2, .58, 0), .03, 'white'); b((.3, .54, 0), (.09, .1, .1), 'plate', e=.02); t((.2, .58, 0), (.22, .58, 0), .04, 'dark')
        b((.05, .49, .1), (.07, .04, .07), 'dark'); t((.05, .47, .2), (.05, .47, .25), .06, 'steel'); t((-.3, .62, .15), (-.3, .62, .18), .045, 'white'); t((.39, .54, 0), (.43, .54, 0), .07, 'steel'); lamp(-.4, -.24, .95)
    if n == 'shop3':
        table(.42, .22, .4); b((-.18, .45, 0), (.12, .03, .11), 'iron'); [t((-.18 + a * .08, .46, 0), (-.18 + a * .08, .84, 0), .017, 'steel') for a in (-1, 1)]; b((-.18, .85, 0), (.12, .04, .06), 'iron', e=.01); t((-.18, .62, 0), (-.18, .82, 0), .034, 'steel'); m.limb((-.1, .87, .02), (.16, 1.03, .1), .018, .014, 'dark'); o((.17, 1.04, .1), .035, 'black')
        for j in range(5): t((.06 + j * .07, .43, .1), (.06 + j * .07, .51, .1), .022, 'white'); m.limb((.06 + j * .07, .51, .1), (.06 + j * .07, .555, .1), .021, .005, 'iron')
        b((.22, .5, -.07), (.13, .08, .08), 'wood', e=.005); b((.22, .5, .012), (.08, .03, .003), 'white')
    if n == 'library2':
        table(.42, .24, .42); b((-.1, .455, .04), (.12, .008, .085), 'paper', R=rot(0, 12, 4)); b((.13, .455, .0), (.12, .008, .085), 'paper', R=rot(0, 12, -4)); [b((.29, .47 + j * .036, -.1), (.08, .016, .06), 'book' if j % 2 else 'book2', R=rot(0, 14 * j)) for j in range(4)]
        t((-.3, .45, -.12), (-.3, .47, -.12), .06, 'dark'); t((-.3, .46, -.12), (-.3, .68, -.12), .012, 'steel'); m.limb((-.3, .66, -.12), (-.3, .75, -.12), .12, .05, 'light'); b((0, .24, .36), (.13, .018, .11), 'wood'); [t((a * .1, 0, .36 + c * .08), (a * .1, .24, .36 + c * .08), .015, 'dark') for a in (-1, 1) for c in (-1, 1)]
    if n == 'library3':
        b((-.08, .2, 0), (.26, .13, .24), 'cloth', e=.06); b((-.08, .36, .03), (.2, .05, .2), 'white', e=.04); b((-.08, .5, -.22), (.25, .28, .07), 'cloth', e=.06); [b((-.08 + a * .27, .32, .02), (.06, .14, .23), 'cloth', e=.05) for a in (-1, 1)]; b((-.04, .425, .06), (.09, .012, .07), 'book2', R=rot(0, 20)); lamp(.36, -.1, .98)
    if n == 'radio1':
        table(.43, .23, .4); b((-.06, .6, -.04), (.32, .17, .14), 'dark', e=.02); b((-.06, .6, .103), (.29, .145, .004), 'plate'); t((-.23, .63, .1), (-.23, .63, .12), .085, 'black'); [t((-.23, .63, .12), (-.23, .63, .124), .07 - j * .028, 'steel' if j % 2 else 'dark') for j in range(2)]; b((.05, .67, .11), (.11, .04, .004), 'light'); b((.05, .67, .116), (.004, .035, .002), 'black')
        [t((-.04 + j * .09, .53, .1), (-.04 + j * .09, .53, .13), .03, 'white') for j in range(3)]; p([(.18, .76, -.08), (.3, 1.12, -.1)], [.009, .005], 'steel'); t((.33, .43, .08), (.33, .46, .08), .05, 'black'); p([(.33, .45, .08), (.33, .56, .1), (.33, .6, .14)], [.01] * 3, 'steel'); o((.33, .61, .15), .035, 'dark')
    if n == 'radio2':
        b((-.08, .5, 0), (.28, .5, .17), 'iron', e=.012)
        for j in range(4): y = .16 + j * .23; b((-.08, y, .172), (.25, .095, .006), 'plate' if j % 2 else 'dark'); [t((-.25 + q * .11, y, .17), (-.25 + q * .11, y, .195), .035 if j % 2 else .02, 'white' if (q + j) % 3 else 'light') for q in range(4)]
        t((.33, 0, -.05), (.33, 1.2, -.05), .013, 'steel'); [t((.33 - .12 + j * .03, .8 + j * .12, -.05), (.33 + .12 - j * .03, .8 + j * .12, -.05), .008, 'steel') for j in range(4)]; p([(.33, .7, -.05), (.24, .5, .05), (.2, .4, 0)], [.01] * 3, 'black')
    if n == 'radio3':
        b((0, .64, -.04), (.42, .32, .015), 'wood', R=rot(-8)); b((0, .64, -.02), (.385, .285, .008), 'paper', R=rot(-8)); [m.limb((a * .3, 0, .1), (a * .22, .9, -.08), .016, .014, 'dark') for a in (-1, 1)]; m.limb((0, 0, -.3), (0, .8, -.08), .014, .014, 'dark')
        q = lambda x, y: (x, .64 + y, -.004 - y * .14); L = [[(-.3, -.2), (-.08, -.02), (.12, .02), (.32, .2)], [(-.08, -.02), (-.24, .18)], [(.12, .02), (.26, -.18)], [(-.08, -.02), (0, .22)]]; [p([q(*c) for c in l], [.012] * len(l), 'black') for l in L]; [o(q(*c), .026, 'dark') for l in L for c in l]
    # what comes together with a thing and stands beside it
    if n == 'water1b':
        for x, z, h in ((-.2, -.08, .56), (.17, -.12, .56), (.02, .17, .4)): t((x, 0, z), (x, h, z), .165, 'steel' if h > .5 else 'white', e=.03); [t((x, y * h, z), (x, y * h + .02, z), .173, 'iron') for y in (.25, .7)]
        p([(.17, .56, -.12), (.17, .74, -.12), (-.2, .74, -.08), (-.2, .56, -.08)], [.022] * 4, 'black')
    if n == 'water2b':
        b((0, .05, 0), (.36, .05, .2), 'dark'); t((-.26, .26, 0), (.06, .26, 0), .15, 'iron', e=.03); [t((-.2 + j * .07, .26, 0), (-.185 + j * .07, .26, 0), .16, 'steel') for j in range(3)]; t((.1, .26, 0), (.26, .26, 0), .2, 'steel', e=.03)
        p([(.18, .4, 0), (.18, .86, 0), (.18, .86, -.3)], [.05] * 3, 'steel'); t((.18, .62, .02), (.18, .62, .1), .02, 'dark'); t((.18, .62, .1), (.18, .62, .125), .09, 'white'); b((-.22, .47, 0), (.09, .06, .07), 'white', e=.01)
    if n == 'water3b':
        b((0, .42, -.05), (.3, .05, .19), 'white', e=.03); t((0, 0, -.08), (0, .4, -.08), .05, 'white'); b((0, .9, -.22), (.21, .25, .015), 'dark', e=.01); b((0, .9, -.203), (.18, .22, .004), 'light'); p([(0, .47, -.2), (0, .62, -.2), (0, .62, -.06)], [.018] * 3, 'steel'); b((.34, .56, -.12), (.055, .2, .03), 'cloth', e=.02)
    if n == 'kitchen1b':
        table(.4, .22, .42); t((-.2, .45, 0), (-.2, .62, 0), .12, 'steel', e=.01); t((.06, .45, .05), (.06, .53, .05), .1, 'dark'); [t((.28, .45 + j * .03, 0), (.28, .465 + j * .03, 0), .09, 'white') for j in range(4)]
        b((0, .98, -.2), (.4, .015, .02), 'steel'); [(t((x, .76, -.17), (x, .8, -.17), .07, 'iron'), m.limb((x, .8, -.17), (x, .97, -.18), .008, .008, 'steel')) for x in (-.28, -.05, .18)]; [b((a * .39, .72, -.2), (.012, .27, .012), 'steel') for a in (-1, 1)]
    if n == 'kitchen2b':
        for x, y, z, a in ((-.21, .13, -.02, 6), (.17, .13, -.06, -8), (-.03, .37, -.05, 4)): R = rot(0, a, a / 3); b((x, y, z), (.18, .12, .15), 'cloth', R=R, e=.075); m.limb((x + .17, y + .02, z), (x + .24, y + .04, z), .03, .055, 'cloth'); b((x - .02, y, z + .148), (.07, .045, .006), 'dark', R=R)
        b((.28, .1, .22), (.13, .1, .1), 'wood', e=.005); [o((.2 + j * .055, .21, .2 + .03 * (j % 2)), .04, 'white') for j in range(4)]
    if n == 'kitchen3b':
        b((-.17, .2, -.05), (.17, .2, .14), 'cloth', e=.07); b((-.17, .4, -.05), (.14, .03, .11), 'soil', e=.025); t((.2, 0, .05), (.2, .24, .05), .12, 'steel', e=.01); m.limb((.29, .1, .05), (.44, .3, .1), .02, .03, 'steel'); p([(.1, .22, .05), (.14, .36, .05), (.28, .34, .05)], [.013] * 3, 'steel'); m.limb((.02, 0, -.2), (.06, 1.0, -.22), .016, .016, 'wood'); b((.02, .12, -.19), (.08, .12, .012), 'iron', e=.01)
    if n == 'power1b':
        for x, z, y in ((-.21, 0, 0), (.21, -.03, 0)): t((x, y, z), (x, y + .6, z), .195, 'iron', e=.02); [t((x, y + h, z), (x, y + h + .025, z), .205, 'steel') for h in (.02, .2, .4, .57)]
        b((-.21, .32, .19), (.09, .07, .012), 'white'); t((.05, 0, .27), (.05, .2, .27), .08, 'steel', e=.01); m.limb((.05, .2, .27), (.05, .27, .27), .08, .02, 'steel')
    if n == 'power2b':
        for x in (-.17, .17): t((x, .36, 0), (x + .035, .36, 0), .35, 'wood', e=.005); t((x + (.036 if x > 0 else -.003), .36, 0), (x + (.04 if x > 0 else 0), .36, 0), .1, 'dark')
        t((-.14, .36, 0), (.17, .36, 0), .25, 'black'); [t((-.12 + j * .055, .36, 0), (-.1 + j * .055, .36, 0), .262, 'iron') for j in range(5)]; p([(.02, .13, .22), (.1, .02, .34), (.34, .02, .3)], [.02] * 3, 'black')
    if n == 'power3b':
        b((0, .36, 0), (.26, .32, .18), 'iron', e=.02); [b((-.21 + j * .07, .34, .185), (.013, .25, .02), 'steel') for j in range(7)]; [(t((x, .68, 0), (x, .86, 0), .04, 'white'), t((x, .74, 0), (x, .755, 0), .062, 'white'), t((x, .8, 0), (x, .815, 0), .062, 'white')) for x in (-.16, 0, .16)]; p([(-.16, .87, 0), (0, .95, 0), (.16, .87, 0)], [.012] * 3, 'black')
    if n == 'clinic1b':
        b((.08, .25, 0), (.2, .25, .17), 'white', e=.01); [b((.08, .14 + j * .2, .172), (.17, .085, .005), 'tile') for j in range(2)]; [b((.08, .15 + j * .2, .182), (.05, .01, .008), 'dark') for j in range(2)]; t((.0, .5, 0), (.0, .62, 0), .035, 'steel'); t((.12, .5, .04), (.12, .56, .04), .045, 'white'); b((.18, .53, -.06), (.06, .03, .04), 'dark')
        t((-.28, 0, 0), (-.28, 1.1, 0), .014, 'steel'); b((-.28, .02, 0), (.12, .015, .1), 'iron'); b((-.28, .95, .02), (.065, .11, .025), 'white', e=.02); p([(-.28, .84, .02), (-.24, .6, .06), (-.1, .5, .1)], [.008] * 3, 'steel')
    if n == 'clinic2b':
        for x, a in ((-.29, 25), (0, -25), (.29, 25)): R = rot(0, a); b((x, .56, 0), (.14, .42, .008), 'white', R=R); [b((x + c * .15 * math.cos(math.radians(a)), .5, -c * .15 * math.sin(math.radians(a))), (.012, .5, .012), 'steel') for c in (-1, 1)]; [b((x, y, 0), (.15, .012, .012), 'steel', R=R) for y in (.13, .99)]
    if n == 'clinic3b':
        [b((0, y, 0), (.27, .012, .17), 'steel', e=.005) for y in (.2, .52)]; [t((a * .26, .05, c * .16), (a * .26, .56, c * .16), .013, 'steel') for a in (-1, 1) for c in (-1, 1)]; [o((a * .26, .035, c * .16), .035, 'black') for a in (-1, 1) for c in (-1, 1)]
        b((-.08, .54, .02), (.15, .008, .1), 'cloth'); [b((-.18 + j * .05, .553, .03), (.008, .006, .06), 'black') for j in range(5)]; t((.17, .53, 0), (.17, .66, 0), .04, 'white'); b((0, .27, 0), (.15, .06, .11), 'white', e=.01)
    if n == 'shop1b':
        b((0, .34, 0), (.28, .32, .18), 'iron', e=.012); [(b((0, .12 + j * .14, .182), (.25, .06, .005), 'plate'), b((0, .13 + j * .14, .195), (.09, .011, .01), 'white')) for j in range(4)]; b((-.08, .72, 0), (.13, .06, .08), 'dark', e=.01); t((-.17, .81, 0), (.01, .81, 0), .012, 'steel'); m.limb((.12, .68, .02), (.24, .69, .1), .02, .012, 'steel')
    if n == 'shop2b':
        [b((x, .4, -.12), (.018, .4, .018), 'dark') for x in (-.36, .36)]; [b((0, y, -.1), (.38, .018, .05), 'dark') for y in (.12, .72)]; [t((-.3 + j * .085, .03, .1 - .02 * (j % 2)), (-.3 + j * .085, .95 + .07 * (j * 5 % 3), -.09), .024, ('steel', 'iron', 'white')[j % 3]) for j in range(8)]; b((.1, .05, .24), (.24, .05, .08), 'steel', R=rot(0, 8))
    if n == 'shop3b':
        for x, y, z, a in ((-.17, .12, 0, 4), (.2, .12, -.03, -5), (0, .36, -.02, 9)): R = rot(0, a); b((x, y, z), (.17, .115, .14), 'wood', R=R, e=.005); b((x, y + .08, z), (.175, .012, .145), 'dark', R=R); b((x, y - .02, z + .143), (.08, .035, .004), 'white', R=R)
        [t((.1 + j * .06, 0, .25), (.1 + j * .06, .12, .25), .022, 'white') for j in range(3)]
    if n == 'library1b':
        [(m.limb((x, 0, .16), (x * .8, 1.02, -.2), .02, .017, 'wood')) for x in (-.02, .34)]; [b((.16, .16 + j * .17, .105 - j * .06), (.16, .014, .03), 'wood') for j in range(5)]
        [b((-.24 + .02 * (j % 2), .03 + j * .056, .05), (.13, .026, .1), ('book', 'book2', 'iron')[j % 3], R=rot(0, (j * 23) % 26 - 13)) for j in range(9)]
    if n == 'library2b':
        t((0, 0, 0), (0, .03, 0), .19, 'dark'); t((0, 0, 0), (0, .42, 0), .03, 'wood'); o((0, .7, 0), .26, 'white'); [o(q, e, 'iron') for q, e in (((-.1, .8, .15), (.12, .09, .1)), ((.1, .62, .18), (.09, .13, .08)), ((-.13, .58, .17), (.06, .06, .06)))]; p([(.05 + .3 * math.sin(math.radians(a)), .7 - .3 * math.cos(math.radians(a)), 0) for a in range(-20, 201, 20)], [.014] * 12, 'steel')
    if n == 'library3b':
        m.limb((-.25, 0, -.08), (-.25, .24, -.08), .1, .14, 'white'); [p([(-.25, .24, -.08), (-.25 + .16 * math.cos(j * 1.05), .62 + .05 * (j % 3), -.08 + .12 * math.sin(j * 1.05)), (-.25 + .27 * math.cos(j * 1.05), .5 + .16 * (j % 3), -.08 + .2 * math.sin(j * 1.05))], [.02, .05, .008], 'green') for j in range(6)]; t((.14, .38, .04), (.14, .41, .04), .22, 'wood'); t((.14, 0, .04), (.14, .38, .04), .03, 'dark'); t((.14, 0, .04), (.14, .02, .04), .14, 'dark')
        t((.06, .41, .08), (.06, .49, .08), .045, 'white'); b((.22, .43, 0), (.09, .02, .07), 'book2', R=rot(0, 20)); b((.22, .465, 0), (.08, .014, .065), 'book', R=rot(0, -8))
    if n == 'radio1b':
        b((0, .3, 0), (.24, .3, .2), 'wood', e=.01); b((0, .3, .2), (.2, .25, .006), 'dark'); b((0, .67, 0), (.23, .07, .17), 'plate', e=.01); [(t((x, .74, .02), (x, .765, .02), .1, 'white'), t((x, .765, .02), (x, .77, .02), .035, 'black')) for x in (-.115, .115)]; [t((-.12 + j * .08, .66, .17), (-.12 + j * .08, .66, .19), .02, 'white') for j in range(4)]
    if n == 'radio2b':
        for j in range(3): b((0, .1 + j * .3, 0), (.3, .02, .17), 'steel'); [b((-.19 + q * .19, .2 + j * .3, 0), (.08, .085, .13), 'iron' if (q + j) % 2 else 'white', e=.01) for q in range(3)]; [t((-.19 + q * .19, .2 + j * .3, .13), (-.19 + q * .19, .2 + j * .3, .145), .035, 'light' if (q + j) % 2 else 'dark') for q in range(3)]
        [b((a * .3, .5, c * .16), (.014, .5, .014), 'dark') for a in (-1, 1) for c in (-1, 1)]; p([(.2, .72, .12), (.32, .5, .24), (.22, .22, .16)], [.013] * 3, 'black')
    if n == 'radio3b':
        b((0, .2, 0), (.27, .2, .19), 'wood', e=.005); [b((0, y, .192), (.27, .018, .006), 'dark') for y in (.08, .32)]; [t((-.2 + j * .08, .22, -.06 + .05 * (j % 3)), (-.23 + j * .09, .84 + .05 * (j * 7 % 3), -.1 + .06 * (j % 3)), .035, 'paper') for j in range(6)]; b((.02, .41, .1), (.13, .006, .07), 'paper', R=rot(0, 14))
    if i == 0:   # an empty place: a line of chalk on the bare floor
        [b((0, .004, z), (.4, .004, .022), 'white') for z in (-.56, 0)]; [b((x, .004, -.28), (.022, .004, .28), 'white') for x in (-.4, .4)]; [b((0, .004, -.28), (.09, .004, .02), 'white', R=rot(0, a)) for a in (0, 90)]
    m.R, m.t = R0, t0; return m


FLOOR = {'water': 'tile', 'kitchen': 'tile', 'clinic': 'tile', 'power': 'plate', 'shop': 'plate', 'library': 'plank', 'radio': 'plank'}
def shell(m, k, high=.95):  # one room: a floor and two walls behind it
    f = FLOOR.get(k, 'bare'); m.box((0, -.06, 0), (1.0, .06, 1.0), f); m.box((0, high / 2, -1.02), (1.06, high / 2, .05), 'wall'); m.box((-1.02, high / 2, 0), (.05, high / 2, 1.06), 'wall2')
    n = {'tile': 5, 'plate': 3, 'plank': 7, 'bare': 1}[f]
    for j in range(1, n):
        c = -1 + 2 * j / n; m.box((0, .001, c), (1., .0015, .006), 'black')
        if f != 'plank': m.box((c, .001, 0), (.006, .0015, 1.), 'black')
    m.box((0, .05, -.965), (1., .05, .012), 'dark'); m.box((-.965, .05, 0), (.012, .05, 1.), 'dark'); m.tube((-1., high - .12, -.93), (1., high - .12, -.93), .025, 'steel')
    return m
def finish(m, k):  # the floor that comes with the first thing of a room
    x, z = cell(ROOMS[k]); f = FLOOR[k]; m.box((x, -.05, z), (1.0, .056, 1.0), f); n = {'tile': 5, 'plate': 3, 'plank': 7}[f]
    for j in range(1, n):
        c = -1 + 2 * j / n; m.box((x, .007, z + c), (1., .002, .008), 'black')
        if f != 'plank': m.box((x + c, .007, z), (.008, .002, 1.), 'black')
def whole():
    m = skins(Model()); low = .28; b, t = m.box, m.tube
    b((.55, -.42, 0), (3.75, .3, 3.2), 'rock', e=.03)
    for k, q in ROOMS.items():
        x, z = cell(q); b((x, -.06, z), (1.02, .06, 1.02), 'bare')
    b((0, -.06, 0), (1.05, .06, 1.05), 'floor'); b((2.1, -.06, 2.1), (1.05, .06, 1.05), 'floor')
    hi = 1.0; b((0, hi / 2, -3.2), (3.24, hi / 2, .06), 'wall'); b((-3.2, hi / 2, 0), (.06, hi / 2, 3.24), 'wall2'); b((0, hi + .02, -3.2), (3.28, .03, .09), 'dark'); b((-3.2, hi + .02, 0), (.09, .03, 3.28), 'dark')
    # low walls: a line, from, to, with a gap for a door in the middle
    def wall(ax, c, a, z, gap=True):
        for u, v in (((a, (a + z) / 2 - .32), ((a + z) / 2 + .32, z)) if gap else ((a, z),)):
            q, h = (u + v) / 2, (v - u) / 2; b((q, low / 2, c) if ax else (c, low / 2, q), (h, low / 2, .045) if ax else (.045, low / 2, h), 'wall' if ax else 'wall2'); b((q, low, c) if ax else (c, low, q), (h, .012, .055) if ax else (.055, .012, h), 'dark')
    for c in (-1.05, 1.05):
        for j in range(3):
            a = -3.15 + j * 2.1; e = a + 2.1
            if not (c > 0 and j == 2): wall(1, c, a, e, True)                                                    # between the rows
            if not (c > 0 and j == 2): wall(0, c, a, e, True)
    for x in (-.86, .86):
        for z in (-.86, .86): b((x, .3, z), (.1, .3, .1), 'white', e=.01); b((x, .61, z), (.14, .025, .14), 'dark')      # the pillars of the hall
    b((0, .16, .1), (.3, .02, .16), 'wood'); [b((a * .26, .08, .1), (.02, .08, .14), 'dark') for a in (-1, 1)]; b((0, .27, -.25), (.3, .02, .05), 'wood')
    # the track along the platform, with a trolley; the gate at its end
    b((3.72, -.2, 0), (.56, .06, 3.2), 'rock'); b((3.14, -.02, 0), (.035, .03, 3.2), 'white')
    [b((3.72, -.12, -3 + j * .43), (.46, .03, .08), 'dark') for j in range(15)]; [b((3.72 + a * .27, -.06, 0), (.03, .04, 3.2), 'steel') for a in (-1, 1)]
    b((3.72, .12, 1.9), (.36, .05, .52), 'wood', e=.01); b((3.72, .32, 1.62), (.2, .15, .16), 'iron', e=.02); [t((3.72 + a * .3, .0, 1.9 + c * .34), (3.72 + a * .36, .0, 1.9 + c * .34), .1, 'steel') for a in (-1, 1) for c in (-1, 1)]; t((3.72, .15, 2.1), (3.72, .5, 2.1), .02, 'steel')
    b((3.7, .5, -3.16), (.62, .56, .09), 'iron', e=.02); t((3.7, .42, -3.09), (3.7, .42, -3.03), .36, 'steel'); t((3.7, .42, -3.03), (3.7, .42, -3.0), .1, 'dark'); [b((3.7, .42, -3.02), (.32, .02, .015), 'dark', R=rot(0, 0, a)) for a in (0, 60, 120)]
    b((2.75, .16, 2.75), (.17, .16, .17), 'wood', e=.01); b((2.42, .12, 2.82), (.12, .12, .12), 'wood', e=.01)
    return m


EL, AZ = math.radians(46), math.radians(45); VIEW = np.array([math.cos(EL) * math.sin(AZ), math.sin(EL), math.cos(EL) * math.cos(AZ)])
RT = np.array([math.cos(AZ), 0, -math.sin(AZ)]); UP = np.cross(VIEW, RT)
def spot(p, zoom, mid): p = np.asarray(p, float); return mid[0] + float(p @ RT) * zoom, mid[1] - float(p @ UP) * zoom     # a point -> dots
def _ball(s):  # the middle and the size of a shape
    c = np.array(s.c)
    if s.type == 1: q = np.array(s.s); return (c + q) / 2, np.linalg.norm(q - c) / 2 + max(s.e, s.r[0])
    return c, float(np.linalg.norm(s.s))
def _tile(j):
    shapes, skin, names, box, zoom, mid, n0 = j; x0, y0, w, h = box; m = Model(); m.names, m.skins = names, [type_(*q) for q in skin]
    keep = [i for i, q in enumerate(shapes)]; m.shapes = [shape_(*q) for q in shapes]; hit = []
    for i in keep:
        c, r = _ball(m.shapes[i]); u, v = spot(c, zoom, mid); r = r * zoom + 26
        if u + r > x0 and u - r < x0 + w and v + r > y0 and v - r < y0 + h: hit.append(i)
    only = len([i for i in hit if i < n0]) if n0 else 0; m.shapes = [m.shapes[i] for i in hit]
    if not hit or n0 and only == len(hit): return np.zeros((h, w), 'float32'), np.zeros((h, w), bool)
    at = RT * ((x0 + w / 2 - mid[0]) / zoom) - UP * ((y0 + h / 2 - mid[1]) / zoom)
    return m.shoot(w, h, tuple(at + VIEW * 12), tuple(at), zoom=zoom, far=40, size=2.4, lamp=(-2.6, 4., 6.), back=(.8, .5, -.4), ss=3, parts=.006, only=only)
from models import Shape, Skin
import ctypes as C
def shape_(t, op, mat, k, c, r, s, e): return Shape(t, op, mat, k, (C.c_float * 3)(*c), (C.c_float * 9)(*r), (C.c_float * 3)(*s), e)
def type_(*q): return Skin(*q)
def plain(m): return [(s.type, s.op, s.mat, s.k, tuple(s.c), tuple(s.r), tuple(s.s), s.e) for s in m.shapes], [(k.albedo, k.gloss, k.amp, k.freq, k.stretch, k.glow) for k in m.skins], m.names


W, H, ZOOM, MID = 480, 480, 47.5, (219, 240)          # the whole station
RW, RH, RZ, RMID = 480, 368, 130., (240, 214)       # one room
def jobs():
    J = {}; q = plain(whole())
    for y in range(0, H, 120):
        for x in range(0, W, 120): J['base', x, y] = (*q, (x, y, 120, 120), ZOOM, MID, 0)
    n = len(q[0])
    for k, c in ROOMS.items():
        X, Z = cell(c); m = whole(); finish(m, k); u, v = spot((X, 0, Z), ZOOM, MID); J['s_' + k + '0', int(u) - 76, int(v) - 56] = (*plain(m), (int(u) - 76, int(v) - 56, 152, 112), ZOOM, MID, n); q = plain(shell(skins(Model()), k))
        for y in range(0, RH, 92):
            for x in range(0, RW, 120): J['room_' + k, x, y] = (*q, (x, y, 120, 92), RZ, RMID, 0)
        for i, (at, turn) in enumerate(SPOTS, 1):
            m = whole(); item(m, k, i, (at[0] + X, at[1] + Z), turn); u, v = spot((at[0] + X, .5, at[1] + Z), ZOOM, MID); J['s_' + k + str(i), int(u) - 36, int(v) - 40] = (*plain(m), (int(u) - 36, int(v) - 40, 72, 80), ZOOM, MID, n)
            m = shell(skins(Model()), k); n1 = len(m.shapes); item(m, k, i, at, turn); u, v = spot((at[0], .5, at[1]), RZ, RMID); J['b_' + k + str(i), int(u) - 100, int(v) - 112] = (*plain(m), (int(u) - 100, int(v) - 112, 200, 224), RZ, RMID, n1)
    q = plain(shell(skins(Model()), 'bare'))
    for y in range(0, RH, 92):
        for x in range(0, RW, 120): J['room_bare', x, y] = (*q, (x, y, 120, 92), RZ, RMID, 0)
    for i, (at, turn) in enumerate(SPOTS, 1):   # an empty place, the same in every room
        m = shell(skins(Model()), 'bare'); n1 = len(m.shapes); item(m, 'none', 0, at, turn); u, v = spot((at[0], .2, at[1]), RZ, RMID); J['b_none' + str(i), int(u) - 100, int(v) - 80] = (*plain(m), (int(u) - 100, int(v) - 80, 200, 160), RZ, RMID, n1)
    return J
def _run(j): return j[0], _tile(j[1])
def near(k, i, yaw=0):  # a thing as one sees it standing before it
    m = item(skins(Model()), k, i); l, a = figure(m, 560, 1.12, dist=3.4, ss=3, parts=.008, pen=2, yaw=yaw, high=.16); return np.clip(np.where(l > 0, np.clip(l, 0, 1.2) ** 1.2 * .95, 0), 0, 1), a
def _near(j):
    k,i,suffix,yaw = j
    name = 'it_'+k+str(i) if i else 'it_none'
    return name+suffix, near(k,i,yaw)


def bright(l): return np.clip(np.clip(l * 1.42, 0, 1.6) ** 1.15, 0, 1)
def print_(l, a, dark=.0): return press.ink(np.where(a, bright(l), dark), 'front')
def build():
    """pictures 480 wide: base0, room_*; cut-outs: s_* (on the station), b_* (in the room near) -> ink, mask, x, y; and the things before the eyes: light, mask"""
    J = jobs(); pics, cuts = {}, {}
    views = [('',0),('_side',-90),('_rear',180),('_left',90)]  # the side view looks to the left, as in atlas.py
    angles = [(k,i,key,yaw) for k in ROOMS for i in (1,2,3,'1b','2b','3b') for key,yaw in views]
    with mp.Pool(min(8,max(1,mp.cpu_count()-2))) as pool:
        out = dict(pool.imap_unordered(_run,J.items(),1))
        props = dict(pool.imap_unordered(_near,angles+[('none',0,'',0)],1))
    for name, w, h in [('base0', W, H)] + [('room_' + k, RW, RH) for k in (*ROOMS, 'bare')]:
        l, a = np.zeros((h, w), 'float32'), np.zeros((h, w), bool)
        for (n, x, y), (q, m) in out.items():
            if n == name or n == 'base' and name == 'base0': l[y:y + q.shape[0], x:x + q.shape[1]] = q; a[y:y + q.shape[0], x:x + q.shape[1]] = m
        pics[name] = print_(l, a)
    for (n, x, y), (l, a) in out.items():
        if n[:2] == 's_' and n[-1] == '0': i, m, x0, y0 = trim(press.ink(bright(l), 'front', y, x), a); cuts[n] = (i, m, x + x0, y + y0)
        elif n[:2] in ('s_', 'b_'): g = 1 if n[0] == 's' else 2; q = np.zeros((max(l.shape),) * 2, 'float32'); m = np.zeros(q.shape, bool); q[:l.shape[0], :l.shape[1]] = bright(l) * 1.04; m[:l.shape[0], :l.shape[1]] = a; i, m, x0, y0 = trim(*cut(q, m, g, line=True)); cuts[n] = (i, m, x + x0, y + y0)
    return pics, cuts, props

def kept():
    import hashlib, pickle
    f = ROOT / 'build/art' / ('station-' + hashlib.sha256(b''.join((ROOT / 'art' / n).read_bytes() for n in ('station.py', 'models.py', 'press.py', 'sprites.py', 'sculpt.c'))).hexdigest()[:12] + '.pkl')
    if not f.exists():
        for old in f.parent.glob('station-*.pkl'): old.unlink()
        f.write_bytes(pickle.dumps(build()))
    return pickle.loads(f.read_bytes())


if __name__ == '__main__':
    import time; t = time.time(); pics, cuts, props = kept(); print(round(time.time() - t, 1), 's')
    def lay(im, n): i, m, x, y = cuts[n]; h, w = m.shape; y0, x0 = max(0, -y), max(0, -x); q = im[y + y0:y + h, x + x0:x + w]; i, m = i[y0:y0 + q.shape[0], x0:x0 + q.shape[1]], m[y0:y0 + q.shape[0], x0:x0 + q.shape[1]]; q[m] = i[m]
    full = pics['base0'].copy(); [lay(full, f's_{k}{i}') for i in (0, 1, 2, 3) for k in ROOMS]; S = Image.new('L', (490 * 2, 480), 128)
    for j, a in enumerate((pics['base0'], full)): S.paste(Image.fromarray(np.where(a, 0, 255).astype('uint8')), (j * 490, 0))
    S.save(ROOT / 'build/station.png'); S = Image.new('L', (490 * 4, 376 * 2), 128)
    for j, k in enumerate(ROOMS): a = pics['room_' + k].copy(); [lay(a, f'b_{k}{i}') for i in (1, 2, 3)]; S.paste(Image.fromarray(np.where(a, 0, 255).astype('uint8')), (j % 4 * 490, j // 4 * 376))
    S.save(ROOT / 'build/rooms.png'); S = Image.new('L', (210 * 11, 210 * 4), 200)
    for j, (n, (l, a)) in enumerate(sorted(props.items())): i, m = cut(*scaled(l, a, 200), 2, line=True); S.paste(Image.fromarray(np.where(i, 0, 255).astype('uint8')), (j % 11 * 210, j // 11 * 210), Image.fromarray((m * 255).astype('uint8')))
    S.save(ROOT / 'build/station_props.png')
