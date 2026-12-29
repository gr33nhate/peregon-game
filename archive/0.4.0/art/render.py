"""Pre-renders what the player sees from every cell in every direction.
    python art/render.py --probe 1,5,2 7,8,1 ...    a few views to look at (build/probe.png)
    python art/render.py                            every view, build/views.npz (a few minutes)
    python art/render.py --changed 9,2 10,2 ...     only the views that see these cells
Three pictures of each view: by torch light, with the torch off, and with the power on."""
import ctypes as C, math, multiprocessing as mp, pathlib, re, subprocess, sys
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'art'))
import textures
W, H, WALL, BACK, FOCAL = 480, 416, .862, .25, 246.
GRID = re.findall(r'"([#.DG]{15})"', (ROOT / 'src/world.lua').read_text())
GW, GH = len(GRID[0]), len(GRID)
DIRS = {1: (0, -1), 2: (1, 0), 3: (0, 1), 4: (-1, 0)}


class Prim(C.Structure): _fields_ = [('type', C.c_int), ('mat', C.c_int), ('a', C.c_float * 7)]
class Mat(C.Structure): _fields_ = [('tex', C.c_int), ('albedo', C.c_float), ('emit', C.c_float), ('gloss', C.c_float)]
class Light(C.Structure): _fields_ = [(k, C.c_float) for k in ('x', 'y', 'z', 'power', 'range', 'near', 'fade')]
class Scene(C.Structure):
    _fields_ = [('p', C.c_void_p), ('np', C.c_int), ('m', C.c_void_p), ('tex', C.c_void_p), ('ts', C.c_int),
                ('grid', C.c_char_p), ('gw', C.c_int), ('gh', C.c_int), ('floor', C.c_void_p), ('ceil', C.c_void_p), ('H', C.c_float)]


def cell(x, y): return GRID[y][x] if 0 <= x < GW and 0 <= y < GH else '#'
def is_free(x, y): return cell(x, y) in '.D'
def area(x, y):  # the same rule as in src/world.lua
    if y == 5 and x <= 2: return 1
    if x <= 3 and y <= 3: return 3
    if x <= 2 and y >= 7: return 9
    if x >= 10 and y <= 3: return 8
    if 7 <= x <= 9 and y <= 4: return 4
    if 5 <= x <= 7 and y >= 7: return 5
    if x >= 11 and y >= 7: return 6
    if (x >= 9 and y == 5) or (x == 13 and y == 6): return 7
    return 2


CELLS = [(x, y) for y in range(GH) for x in range(GW) if is_free(x, y)]
DOORS = [(x, y) for y in range(GH) for x in range(GW) if cell(x, y) == 'D']
# signs and drawings that hang on one particular wall: (cell, side) -> material
SIGNS = {
    ((1, 5), 1): 'st_name', ((2, 5), 1): 'st_poster', ((1, 5), 3): 'st_days', ((2, 5), 3): 'tile1', ((1, 5), 4): 'st_name',
    ((3, 5), 1): 'b_south', ((6, 5), 3): 'b_pump', ((5, 5), 1): 'b_cable', ((7, 5), 2): 'b_dog', ((3, 7), 2): 'b_pump', ((3, 9), 3): 'b_dog',
    ((5, 2), 1): 'b_duty', ((6, 2), 3): 'b_cable', ((1, 1), 1): 'locker', ((2, 1), 1): 'plas1', ((3, 1), 1): 'locker', ((1, 2), 4): 'plas1', ((2, 3), 3): 'locker',
    ((8, 1), 1): 'c_kv', ((9, 1), 2): 'c_arms', ((9, 3), 2): 'c_arms', ((3, 7), 4): 'b_store', ((9, 4), 2): 'c_gate', ((7, 1), 4): 'conc1', ((8, 2), 3): 'c_num', ((9, 5), 3): 'c_gate',
    ((6, 7), 1): 'p_name', ((5, 8), 4): 'pump1', ((7, 8), 3): 'p_name', ((12, 9), 3): 'board', ((11, 9), 3): 'cab0', ((13, 9), 3): 'cab1',
    ((11, 7), 1): 'cab1', ((12, 7), 1): 'cab0', ((13, 8), 2): 'cab0', ((13, 7), 2): 'cab1', ((11, 7), 4): 'shield0', ((11, 9), 4): 'cab0',
    ((10, 5), 1): 'p_stop', ((12, 5), 3): 'post1', ((13, 6), 2): 'post1', ((13, 6), 4): 'post1'}
PLAIN = {1: ('tile0', 'tile1'), 2: ('brick0', 'brick1', 'brick2'), 3: ('plas0', 'plas0'), 4: ('conc0', 'conc1'), 5: ('pump0', 'pump1'), 6: ('shield0',), 7: ('post0',), 8: ('rack', 'shield0'), 9: ('shelf0', 'shelf1')}
FLOOR = {1: 'fl_station', 2: 'fl_slab', 3: 'fl_slab', 4: 'fl_slab', 5: 'fl_wet', 6: 'fl_grate', 7: 'fl_slab', 8: 'fl_grate', 9: 'fl_slab'}
LAMPS = [(1, 5), (3, 5), (5, 5), (7, 5), (3, 8), (4, 9), (2, 2), (5, 2), (7, 2), (9, 2), (8, 1), (7, 4), (9, 4), (6, 7), (6, 8), (9, 8), (11, 8), (13, 8), (12, 7), (12, 9), (10, 5), (12, 5), (13, 6), (12, 2), (1, 8)]
BATTERY = [(1, 5, .5, .1), (10, 8, .95, .5), (13, 6, .5, .1), (12, 9, .5, .9)]  # emergency lamps that burn without power


class World:
    def __init__(self, power, open_doors):
        self.T = textures.build(); self.names = list(self.T); self.mats, self.prims, self.lights, self.battery = [], [], [], []; self.where, self.at = [], (0, 0)
        self.tex = np.stack([self.T[k] for k in self.names]); self.cache = {}
        m, box, cyl = self.mat, self.box, self.cyl
        dark, steel, pale = m(None, .16, gloss=.5), m(None, .55, gloss=.9), m(None, .82, gloss=.2)
        iron = m(None, .36, gloss=.8)
        for x, y in CELLS:
            a = area(x, y)
            self.at = (x, y)
            for side, (dx, dy) in DIRS.items():
                c = cell(x + dx, y + dy)
                if c in '.D': continue
                name = 'gate' if c == 'G' else SIGNS.get(((x, y), side)) or PLAIN[a][(x * 7 + y * 5 + side * 3) % len(PLAIN[a])]
                if name == 'board': name = 'board_on' if power else 'board_off'
                ax = 0 if dx else 1
                plane = (x + (dx > 0)) if dx else (y + (dy > 0))
                self.add(0, m(name, gloss=.35 if a in (1, 6, 7) else .05), [ax, plane, y if dx else x, -(dx or dy)])
                self.dress(x, y, a, side, dx, dy, name, dark, steel, pale, iron, power)
        for x, y in DOORS:
            self.at = (x, y)
            along = is_free(x - 1, y)  # the passage runs west to east
            assert along
            if (x, y) in open_doors:   # the leaf stands against the north wall
                box((x + .02, y + .02, 0), (x + .92, y + .09, WALL * .96), m('door_duty' if x < 6 else 'door_shield', gloss=.5))
            else:
                box((x + .44, y, 0), (x + .56, y + 1, WALL), m('door_duty' if x < 6 else 'door_shield', gloss=.5))
            for yy in (0, .94): box((x + .38, y + yy, 0), (x + .62, y + yy + .06, WALL), dark)
            box((x + .38, y, WALL - .05), (x + .62, y + 1, WALL), dark)
        for x, y in LAMPS:
            self.at = (x, y)
            long_x = is_free(x + 1, y) or is_free(x - 1, y); a, b = (.3, .05) if long_x else (.05, .3)
            box((x + .5 - a - .03, y + .5 - b - .03, WALL - .035), (x + .5 + a + .03, y + .5 + b + .03, WALL), dark)
            box((x + .5 - a, y + .5 - b, WALL - .055), (x + .5 + a, y + .5 + b, WALL - .034), m(None, 1., emit=1.6 if power else .0))
            if power: self.lights.append((x + .5, y + .5, WALL - .09, .62, 3.6, .3, 1.))
        for x, y, fx, fy in BATTERY:
            self.at = (x, y)
            z = .74
            box((x + fx - .05, y + fy - .05, z), (x + fx + .05, y + fy + .05, z + .06), m(None, 1., emit=1.3))
            self.battery.append((x + .5 + (fx - .5) * .5, y + .5 + (fy - .5) * .5, z - .05, .05, 2.6, .25, 1.))

    def mat(self, tex, albedo=1., emit=0., gloss=0.):
        k = (tex, albedo, emit, gloss)
        if k not in self.cache: self.cache[k] = len(self.mats); self.mats.append(Mat(self.names.index(tex) if tex else -1, albedo, emit, gloss))
        return self.cache[k]

    def add(self, t, mat, a):
        self.where.append(self.at); self.prims.append(Prim(t, mat, (C.c_float * 7)(*(list(a) + [0] * (7 - len(a))))))
    def box(self, a, b, mat): self.add(1, mat, [*a, *b])
    def cyl(self, axis, c, r, lo, hi, mat): self.add(2, mat, [c[(axis + 1) % 3], c[(axis + 2) % 3], r, lo, hi, axis])

    def dress(self, x, y, a, side, dx, dy, name, dark, steel, pale, iron, power):
        """Things that stand out of the wall: pipes, cable trays, wheels, benches."""
        ax = 1 if dx else 0                                   # the wall runs along this axis
        base = y if dx else x
        def at(off, z):                                        # a point off the wall, for a run along it
            p = [x + .5, y + .5, z]
            if dx: p[0] = x + (1 - off if dx > 0 else off)
            else: p[1] = y + (1 - off if dy > 0 else off)
            return p
        def slab(u0, u1, z0, z1, depth, mat, off=0.):
            p, q = [0, 0, z0], [0, 0, z1]; w = 0 if dx else 1; s = dx or dy; e = (x if dx else y) + (1 if s > 0 else 0)
            p[1 - w], q[1 - w] = base + u0, base + u1
            lo, hi = sorted((e - s * off, e - s * (off + depth))); p[w], q[w] = lo, hi
            self.box(p, q, mat)
        def run(off, z, r, mat, clamps=True):
            self.cyl(ax, at(off, z), r, base, base + 1, mat)
            if clamps:
                for u in (.12, .62): self.cyl(ax, at(off, z), r * 1.32, base + u, base + u + .05, dark)
        plain = name in PLAIN[a]
        if a == 1:
            slab(0, 1, 0, .035, .05, dark); slab(0, 1, WALL - .07, WALL - .045, .06, steel)
            if name == 'st_days': slab(.12, .9, .17, .2, .17, pale); slab(.2, .26, 0, .17, .14, iron); slab(.76, .82, 0, .17, .14, iron)
        elif a == 2:
            run(.075, WALL - .085, .045, steel)
            if side in (1, 4): run(.05, WALL - .19, .026, iron)
            if plain and (x + y) % 3 == 0: slab(.55, .8, .32, .52, .06, steel); slab(.6, .75, .4, .44, .062, dark); self.cyl(2, at(.03, 0), .012, .52, WALL, dark)
        elif a == 3:
            slab(0, 1, 0, .05, .02, dark)
            if name == 'locker': slab(.02, .98, 0, .02, .1, dark)
            if (x, y, side) == (1, 3, 4) or (x, y, side) == (1, 2, 4): slab(.02, .98, .2, .23, .22, pale); slab(.04, .09, 0, .2, .2, dark); slab(.9, .95, 0, .2, .2, dark)
            if (x, y, side) == (3, 1, 2): slab(.1, .9, .24, .27, .2, steel); slab(.3, .62, .27, .42, .12, dark); slab(.34, .58, .3, .4, .121, pale)
        elif a == 4:
            for i, z in enumerate((.70, .60, .50)):
                if name in ('c_kv', 'c_num', 'c_gate') and i: break
                slab(0, 1, z, z + .012, .1, steel)
                for k in range(3): self.cyl(ax, at(.025 + k * .03, z + .026), .014, base, base + 1, dark if k % 2 else iron)
                slab(.47, .53, z - .06, z + .05, .012, steel)
        elif a == 5:
            run(.09, WALL - .11, .07, pale)
            if name in ('pump0', 'pump1'):
                c = at(0, .33); w = 0 if dx else 1; s = dx or dy; e = (x if dx else y) + (1 if s > 0 else 0)
                def disc(r, d0, d1, mat): lo, hi = sorted((e - s * d0, e - s * d1)); self.cyl(w, c, r, lo, hi, mat)
                disc(.25, 0, .07, iron); disc(.21, .07, .09, steel); disc(.17, .09, .1, dark); disc(.055, .1, .16, pale)
                for k in range(3):  # the spokes of the wheel
                    if k == 0: slab(.29, .71, .31, .35, .02, pale, .1)
                    elif k == 1: slab(.48, .52, .12, .54, .02, pale, .1)
                self.cyl(2, at(.1, 0), .045, .5, WALL, steel); slab(.2, .8, 0, .09, .16, dark)
            else: slab(.1, .4, .1, .4, .15, iron); slab(.14, .36, .14, .36, .152, steel)
        elif a == 6:
            if name in ('cab0', 'cab1'): slab(.01, .99, 0, .8, .12, self.mat(name, gloss=.4))
            if name.startswith('board'): slab(.0, 1, 0, .84, .08, self.mat(name, gloss=.3)); slab(0, 1, 0, .07, .16, dark)
            if name == 'shield0':
                for k in range(5): self.cyl(2, at(.03, 0), .016, 0, WALL, dark) if k == 0 else slab(.1 + k * .16, .13 + k * .16, 0, WALL, .035, iron if k % 2 else dark)
        elif a == 8:
            slab(0, 1, 0, .05, .04, dark); slab(0, 1, WALL - .06, WALL - .03, .05, steel)
            if name == 'shield0': slab(.12, .88, 0, .24, .2, steel); slab(.14, .86, .1, .13, .202, dark); slab(.2, .7, .24, .4, .16, iron); slab(.38, .52, .29, .34, .162, pale)
        elif a == 9:
            for z in (.0, .2, .5): slab(0, 1, z + .055, z + .075, .1, pale)
        elif a == 7:
            run(.06, WALL - .08, .035, steel, name != 'gate')
            if name == 'post0': slab(.05, .13, 0, WALL, .05, iron); slab(.87, .95, 0, WALL, .05, iron)

    def scene(self):
        g = ''.join(''.join('#' if c in '#G' else '.' for c in r) for r in GRID).encode()
        self.pa = (Prim * len(self.prims))(*self.prims)
        fl = np.zeros(GW * GH, 'uint8'); ce = np.zeros(GW * GH, 'uint8')
        for x, y in CELLS: fl[y * GW + x] = self.mat(FLOOR[area(x, y)], gloss=1.2 if area(x, y) == 5 else .15); ce[y * GW + x] = self.mat('ceil', .8)
        self.ma = (Mat * len(self.mats))(*self.mats); self.fl, self.ce = fl, ce
        assert len(self.mats) < 256
        return Scene(C.cast(self.pa, C.c_void_p), len(self.prims), C.cast(self.ma, C.c_void_p), self.tex.ctypes.data, self.tex.shape[1], g, GW, GH, fl.ctypes.data, ce.ctypes.data, WALL)


BAYER = np.array([[0]])
for _ in range(3): BAYER = np.block([[4 * BAYER, 4 * BAYER + 2], [4 * BAYER + 3, 4 * BAYER + 1]])
BAYER = np.tile((BAYER + .5) / 64, (H // 8 + 1, W // 8 + 1))[:H, :W]


def edges(depth, ids):
    """Outlines where one thing ends and another begins."""
    e = np.zeros((H, W), bool)
    for ax in (0, 1):
        d = np.abs(np.diff(ids, axis=ax)) > 0
        z = np.abs(np.diff(depth, axis=ax)) > .015 * np.minimum(depth[1:] if ax == 0 else depth[:, 1:], 4)
        k = d & (z | (np.minimum(*((depth[1:], depth[:-1]) if ax == 0 else (depth[:, 1:], depth[:, :-1]))) < 2.6))
        if ax == 0: e[1:] |= k
        else: e[:, 1:] |= k
    return e


def blur(a, r):
    for _ in range(2):
        for ax in (0, 1):
            c = np.cumsum(np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in (0, 1)], mode='edge'), axis=ax, dtype='float64')
            n = a.shape[ax]; a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), ax) - np.take(c, range(n), ax)) / (2 * r + 1)
    return a


def tone(v, gain, gamma, crisp=1.1):
    """Brightness, local contrast (joints and rivets must survive two colours), then an S-curve."""
    g = np.clip(v * gain, 0, 1.3) ** gamma
    g = np.clip(g + crisp * (g - blur(g, 7)) + .5 * (g - blur(g, 2)), 0, 1)
    return g * g * (3 - 2 * g) * .75 + g * .25


_LIB = None
def lib():
    global _LIB
    if _LIB is None:
        out = ROOT / 'build/trace.dylib'; src = ROOT / 'art/trace.c'
        if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
            subprocess.check_call(['clang', '-O3', '-ffast-math', '-march=native', '-shared', '-fPIC', '-o', str(out), str(src), '-lm'])
        _LIB = C.CDLL(str(out))
    return _LIB


_W = {}
def world(power, doors):
    k = (power, frozenset(doors))
    if k not in _W:
        w = World(power, set(doors)); w.sc = w.scene(); _W[k] = w
    return _W[k]


def in_sight(x, y, d, doors):
    """Cells the view can show, and their neighbours for the shadows: the rest is not traced."""
    dx, dy = DIRS[d]; cx, cy = x + .5 - dx * BACK, y + .5 - dy * BACK; seen = {(x, y)}
    for i in range(-2, W + 3, 4):
        s = (i + .5 - W / 2) / FOCAL; vx, vy = dx - dy * s, dy + dx * s; t = .02
        while t < 14:
            c = (int(cx + vx * t), int(cy + vy * t))
            if cell(*c) in '#G': break
            seen.add(c)
            if c in DOORS and c not in doors and c != (x, y): break
            t += .04
    return {(a + i, b + j) for a, b in seen for i in (-1, 0, 1) for j in (-1, 0, 1)}


def shoot(x, y, d, doors, power, ss=2):
    w = world(power, doors); dx, dy = DIRS[d]; near = in_sight(x, y, d, doors)
    keep = [q for q, c in zip(w.prims, w.where) if c in near]; pa = (Prim * len(keep))(*keep)
    sc = Scene.from_buffer_copy(w.sc); sc.p, sc.np = C.cast(pa, C.c_void_p), len(keep)
    cam = (C.c_float * 3)(x + .5 - dx * BACK, y + .5 - dy * BACK, WALL / 2); fwd = (C.c_float * 3)(dx, dy, 0); right = (C.c_float * 3)(-dy, dx, 0)
    torch = Light(cam[0] - dy * .13, cam[1] + dx * .13, WALL / 2 - .1, 1.3, 14., 1., .22)
    ls = [l for l in (w.lights if power else w.battery) if (int(l[0]), int(l[1])) in near]
    la = (Light * max(1, len(ls)))(*[Light(*l) for l in ls])
    lit, room, dep = (np.zeros((H, W), 'float32') for _ in range(3)); ids = np.zeros((H, W), 'int32')
    p = lambda a: a.ctypes.data_as(C.c_void_p)
    lib().render(C.byref(sc), cam, fwd, right, C.c_float(FOCAL), W, H, ss, C.byref(torch), la, len(ls), C.c_float(.10 if power else .004), p(lit), p(room), p(dep), p(ids))
    return lit, room, dep, ids


def door_seen(x, y, d, doors):
    """Closed doors in sight: their leaf decides whether the view needs another picture."""
    seen = set(); dx, dy = DIRS[d]
    cx, cy = x + .5 - dx * BACK, y + .5 - dy * BACK
    for i in range(0, W, 2):
        s = (i + .5 - W / 2) / FOCAL; vx, vy = dx - dy * s, dy + dx * s; t = .02
        while t < 14:
            px, py = cx + vx * t, cy + vy * t; c = (int(px), int(py))
            if cell(*c) in '#G': break
            if c in DOORS and c != (x, y) and c not in doors:
                if .4 < px - c[0] < .6: seen.add(c); break
            elif c in DOORS: seen.add(c)
            t += .02
    return seen


def views():
    """Every (cell, direction, set of open doors) that looks different. A name keeps only the doors that matter."""
    out = {}
    for x, y in CELLS:
        for d in DIRS:
            must = {(x, y)} & set(DOORS); todo = [frozenset(must)]; done = set()
            while todo:
                op = todo.pop()
                if op in done: continue
                done.add(op)
                for c in door_seen(x, y, d, op): todo.append(op | {c})
            out[(x, y, d)] = done
    return out


def finish(kind, v, dep, ids):
    e = edges(dep, ids)
    if kind == 'torch': g = tone(v, 1.5, .8)
    elif kind == 'power': g = tone(v, 1.3, .8)
    else: g = tone(v, 2.6, .8, .4)
    if kind == 'dark':
        g[e & (dep < 2.4)] = np.maximum(g, .62 - dep * .2)[e & (dep < 2.4)]
        bits = g > BAYER * .98 + .015
    else:
        g = np.where(e, np.where(blur(g, 3) > .26, 0, np.minimum(1, g + .28)), g)
        bits = g > BAYER * .96 + .02
    return ~bits  # True is ink


def job(a):
    x, y, d, doors, ss = a; out = {}
    lit, room, dep, ids = shoot(x, y, d, doors, False, ss)
    out['t'] = finish('torch', lit + room * .35, dep, ids); out['d'] = finish('dark', room, dep, ids)
    lit, room, dep, ids = shoot(x, y, d, doors, True, ss)
    out['p'] = finish('power', room + lit * .18, dep, ids)
    return (x, y, d, tuple(sorted(doors))), {k: np.packbits(v, axis=1) for k, v in out.items()}


def main():
    if '--probe' in sys.argv:
        ask = [tuple(map(int, s.split(','))) for s in sys.argv[sys.argv.index('--probe') + 1:]]
        jobs = [(*a[:3], frozenset(DOORS if len(a) > 3 else {a[:2]} & set(DOORS)), 2) for a in ask]
        with mp.Pool(min(8, len(jobs))) as p: res = p.map(job, jobs)
        sheet = Image.new('1', (len(res) * (W + 8), 3 * (H + 8)), 1)
        for i, (_, r) in enumerate(res):
            for j, k in enumerate('tdp'): sheet.paste(Image.fromarray(~np.unpackbits(r[k], axis=1).astype(bool)), (i * (W + 8), j * (H + 8)))
        sheet.save(ROOT / 'build/probe.png'); return
    jobs = [(*k, op, 2) for k, s in views().items() for op in s]
    out = {}
    if '--changed' in sys.argv:  # only the views that can see these cells; the rest stays as it was
        spots = {tuple(map(int, s.split(','))) for s in sys.argv[sys.argv.index('--changed') + 1:]}; old = np.load(ROOT / 'build/views.npz')
        for x, y, d, op, _ in list(jobs):
            tag = ''.join('a' if c == DOORS[0] else 'b' for c in sorted(op)); names = [f'{x}_{y}_{d}_{tag}_{m}' for m in 'tdp']
            if not in_sight(x, y, d, op) & spots and all(n in old for n in names): out.update({n: old[n] for n in names}); jobs.remove((x, y, d, op, 2))
    print(len(jobs), 'views x 3', flush=True)
    with mp.Pool() as p:
        for i, (k, r) in enumerate(p.imap_unordered(job, jobs, chunksize=4)):
            x, y, d, doors = k; tag = ''.join('a' if c == DOORS[0] else 'b' for c in doors)
            for m, v in r.items(): out[f'{x}_{y}_{d}_{tag}_{m}'] = v
            if i % 40 == 0: print(i, flush=True)
    np.savez_compressed(ROOT / 'build/views.npz', **out); print('saved', len(out))


if __name__ == '__main__': main()
