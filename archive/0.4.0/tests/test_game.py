"""Checks of the built package (build/pkg) in the emulator:  .venv/bin/python -m unittest discover -s tests"""
import json, multiprocessing as mp, pathlib, random, sys, time, unittest
from collections import deque
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'emu'))
from emu import Emu  # noqa: E402

BUTTON = {'lamp': (412, 32), 'left': (56, 644), 'up': (168, 644), 'right': (280, 644), 'map': (56, 748), 'down': (168, 748), 'notes': (280, 748), 'act': (408, 644), 'arms': (408, 748)}
GO = (240, 650)


def grid(e): return [r.decode() for r in e.H[b'module'](b'world')[b'GRID'].values()]
def pos(p): return p[b'x'], p[b'y'], p[b'd']


class Player:
    """Plays by the buttons of the screen only."""
    def __init__(self, e, watch=None): self.e, self.watch = e, watch; self.grid = grid(e); e.tap(*GO); self.see()
    @property
    def p(self): return self.e.run()
    def see(self): self.e.ops(); self.e.wait(1500); self.watch and self.watch(self.e)
    def do(self, k): self.e.tap(*BUTTON[k]); self.see()
    def close_paper(self):  # a note or the telephone opens a page with a button at the bottom
        self.e.tap(240, 755); self.see()
    @property
    def R(self): return self.e.H[b'module'](b'rules')
    def aim(self): a = self.R[b'aim'](self.p); return a if a else (None, 0)
    def take(self, w):  # through the screen of weapons
        if self.p[b'w'] == w: return
        self.do('arms'); self.e.tap(240, 64 + (w - 1) * 114 + 50); self.see(); assert self.p[b'w'] == w
    def choose(self, foe, far):  # the knife for rats, buckshot at two steps, the rifle for the big ones
        p = self.p; ready = lambda w: p[b'own'][w] and (p[b'mag'][w] or self.R[b'can_load'](p, w)); k = foe[b'k']
        if k == b'rats' and far == 1: return 1
        for w in ((2, 5, 4, 3) if k == b'rats' or far > 2 and k == b'dog' else (5, 2, 4, 3) if far > 2 else (3, 4, 5, 2)):
            if ready(w): return w
        return 1
    def beside(self):  # someone at the side or behind
        p = self.p
        for q in p[b'foes'].values():
            if q[b'hp'] > 0 and abs(q[b'x'] - p[b'x']) + abs(q[b'y'] - p[b'y']) == 1 and not self.R[b'solid'](p, q[b'x'], q[b'y']):
                return 1 + [(0, -1), (1, 0), (0, 1), (-1, 0)].index((q[b'x'] - p[b'x'], q[b'y'] - p[b'y']))
    def turn_to(self, d):
        while self.p[b'd'] != d and self.p[b'hp'] > 0: self.do('right' if (d - self.p[b'd']) % 4 == 1 else 'left'); self.fight()
    def fight(self):
        for _ in range(60):
            if self.p[b'hp'] <= 0: return
            foe, far = self.aim()
            if not foe:
                d = self.beside()
                if not d: return
                self.do('right' if (d - self.p[b'd']) % 4 == 1 else 'left'); continue
            self.take(self.choose(foe, far))
            if self.R[b'action'](self.p) not in (b'fire', b'load', b'hit'): return
            self.do('act')
    def walk(self, x, y):
        W = self.e.H[b'module'](b'world'); DX, DY = (0, 1, 0, -1), (-1, 0, 1, 0)
        for _ in range(200):
            px, py, _d = pos(self.p)
            if (px, py) == (x, y) or self.p[b'done'] or self.p[b'hp'] <= 0: return
            prev, q = {(x, y): None}, deque([(x, y)])
            while q:
                c = q.popleft()
                for k in range(4):
                    n = (c[0] + DX[k], c[1] + DY[k])
                    if n not in prev and self.grid[n[1]][n[0]] not in '#G': prev[n] = c; q.append(n)
            nx, ny = prev[(px, py)]
            self.turn_to(1 + [(px + DX[k], py + DY[k]) for k in range(4)].index((nx, ny)))
            self.fight()
            if self.p[b'd'] != 1 + [(px + DX[k], py + DY[k]) for k in range(4)].index((nx, ny)): continue
            if self.grid[ny][nx] == 'D' and self.e.H[b'module'](b'rules')[b'action'](self.p) == b'open': self.do('act')
            notes = len(self.p[b'notes'])
            self.do('up')
            if len(self.p[b'notes']) > notes: self.close_paper()
        raise AssertionError('no way')


def only(p, k=b'dog', x=10, y=8, hp=None, alert=0):  # one enemy on the whole map
    for i in range(len(p[b'foes']), 1, -1): p[b'foes'][i] = None
    q = p[b'foes'][1]; q[b'k'], q[b'x'], q[b'y'], q[b'alert'] = k, x, y, alert; q[b'hp'] = hp or {b'dog': 4, b'rats': 2, b'listener': 8, b'guard': 6}[k]; q[b'aim'] = q[b'rest'] = None
    return q


class Rules(unittest.TestCase):
    def new(self): e = Emu(); return e, e.H[b'module'](b'rules')
    def test_dark_hides(self):
        e, R = self.new()
        for lamp, dist, seen in ((True, 5, True), (True, 6, False), (False, 2, True), (False, 3, False)):
            p = R[b'new'](); p[b'lamp'] = lamp; d = only(p); p[b'x'], p[b'y'] = 6, 5; d[b'x'], d[b'y'] = 6 - dist if dist < 6 else 7, 5
            if dist == 6: p[b'x'], d[b'x'] = 7, 1
            R[b'play'](p, b'left')
            self.assertEqual(d[b'alert'] > 0, seen, (lamp, dist))
    def test_door_stops_dog(self):
        e, R = self.new(); p = R[b'new'](); d = only(p)
        p[b'x'], p[b'y'], p[b'd'] = 9, 8, 4  # the dog behind the player, a closed door between them would be at 8,8
        p[b'x'] = 7; p[b'd'] = 2; d[b'x'], d[b'y'], d[b'alert'] = 11, 8, 6
        for _ in range(10): R[b'play'](p, b'left')
        self.assertEqual(p[b'hp'], 8); self.assertGreater(d[b'x'], 8)
    def test_medkit_waits(self):
        e, R = self.new(); p = R[b'new'](); p[b'x'], p[b'y'], p[b'd'] = 5, 7, 2
        ev = R[b'play'](p, b'up'); self.assertTrue(ev[b'full']); self.assertIsNone(p[b'got'][b'medkit'])
        p[b'x'] = 5; p[b'hp'] = 1; R[b'play'](p, b'up'); self.assertEqual(p[b'hp'], 5)
    def test_lamp_is_free(self):
        e, R = self.new(); p = R[b'new'](); R[b'play'](p, b'lamp'); self.assertEqual((p[b'n'], p[b'lamp']), (0, False))


    def at(self, k, x, y, me, w=2, **kw):  # the player at `me` with the weapon w, one enemy
        e, R = self.new(); p = R[b'new'](); q = only(p, k, x, y, **kw); p[b'x'], p[b'y'], p[b'd'] = me
        for i in range(1, 6): p[b'own'][i] = True; p[b'mag'][i] = R[b'GUNS'][i][b'mag']
        p[b'w'] = w; return R, p, q
    def test_weapons(self):
        for w, far, dmg in ((1, 1, 2), (2, 1, 2), (2, 5, 2), (3, 1, 8), (3, 3, 3), (3, 5, 1), (4, 1, 5), (4, 3, 2), (5, 1, 6), (5, 5, 6)):
            R, p, q = self.at(b'listener', 1 + far, 5, (1, 5, 2), w, hp=20); mag = p[b'mag'][w]
            R[b'play'](p, b'act'); self.assertEqual(20 - q[b'hp'], dmg, (w, far)); self.assertEqual(p[b'mag'][w], max(0, mag - 1))
    def test_knife_does_not_reach(self):
        R, p, q = self.at(b'dog', 4, 5, (1, 5, 2), 1); ev = R[b'play'](p, b'act'); self.assertEqual((ev[b'act'], q[b'hp'], p[b'n']), (b'far', 4, 0))
    def test_loading(self):
        R, p, q = self.at(b'listener', 5, 5, (1, 5, 2), 3, hp=20); p[b'mag'][3] = 0; p[b'box'][2] = 3
        self.assertEqual(R[b'action'](p), b'load'); R[b'play'](p, b'act'); self.assertEqual((p[b'mag'][3], p[b'box'][2], p[b'n']), (2, 1, 1))
        R[b'play'](p, b'load'); self.assertEqual(p[b'n'], 1)  # full: no turn
        p[b'box'][2] = 0; p[b'mag'][3] = 0; self.assertEqual(R[b'action'](p), b'far'); q[b'x'] = 2; self.assertEqual(R[b'action'](p), b'hit')
        p[b'w'] = 1; R[b'play'](p, 4); self.assertEqual((p[b'w'], p[b'n']), (4, 1)); p[b'own'][5] = False; R[b'play'](p, 5); self.assertEqual(p[b'w'], 4)
    def test_pump_throws_back(self):
        R, p, q = self.at(b'guard', 3, 5, (1, 5, 2), 4); q[b'hp'] = 20; q[b'aim'] = True; R[b'play'](p, b'act'); self.assertEqual((q[b'x'], p[b'hp']), (4, 8)); self.assertTrue(q[b'aim'])
    def test_rifle_goes_through(self):
        R, p, q = self.at(b'dog', 3, 5, (1, 5, 2), 5); o = R[b'new']()[b'foes'][1]; o[b'k'], o[b'x'], o[b'y'], o[b'hp'] = b'dog', 5, 5, 4; p[b'foes'][2] = o
        R[b'play'](p, b'act'); self.assertEqual((q[b'hp'], o[b'hp'], p[b'kills']), (0, 0, 2))
    def test_rats_pass_doors(self):
        R, p, q = self.at(b'rats', 9, 8, (6, 8, 4), alert=6); n = 0  # the door at 8,8 is shut
        while p[b'hp'] == 8 and n < 6: R[b'play'](p, b'left'); n += 1; self.assertNotEqual((q[b'x'], q[b'y']), (8, 8))
        self.assertLess(p[b'hp'], 8)
    def test_listener_hears_steps_only(self):
        R, p, q = self.at(b'listener', 4, 5, (1, 5, 2)); [R[b'play'](p, b'left') for _ in range(8)]; self.assertEqual((q[b'x'], q[b'alert']), (4, 0))
        R[b'play'](p, b'up') if p[b'd'] == 2 else None; self.assertGreater(q[b'alert'], 0)
    def test_guard_aims_then_shoots(self):
        R, p, q = self.at(b'guard', 6, 5, (1, 5, 2)); ev = R[b'play'](p, b'left'); self.assertTrue(ev[b'aim']); self.assertEqual(p[b'hp'], 8)
        ev = R[b'play'](p, b'left'); self.assertTrue(ev[b'shot']); self.assertEqual(p[b'hp'], 6)
        R, p, q = self.at(b'guard', 11, 8, (7, 8, 4), alert=20)  # and opens doors
        for _ in range(8): R[b'play'](p, b'left')
        self.assertTrue(p[b'door_b'])


class Game(unittest.TestCase):
    def clean(self, e): self.assertEqual(e.problems(), [])
    def play_through(self, e, watch=None):
        a = Player(e, watch)
        for c in ((2, 1), (3, 1), (1, 3), (4, 9), (1, 9), (1, 7), (8, 1), (13, 1), (12, 1), (13, 3), (11, 9), (12, 9)): a.walk(*c)
        a.turn_to(3); a.do('act'); self.assertTrue(a.p[b'power'])
        a.walk(13, 9); a.walk(13, 6); a.turn_to(1); a.do('act'); self.assertTrue(a.p[b'call']); a.close_paper()
        a.walk(1, 5)
        return a
    def test_win(self):
        e = Emu(); a = self.play_through(e)
        self.assertTrue(a.p[b'done'], pos(a.p)); self.assertGreater(a.p[b'hp'], 0)
        self.assertEqual(e.H[b'ctx'][b'state'][b'best'], a.p[b'n']); self.clean(e)
        print(f"\nwin: {a.p[b'n']} turns, health {a.p[b'hp']}, blows {a.p[b'bites']}, kills {a.p[b'kills']}, notes {len(a.p[b'notes'])}; the dearest input {max(e.costs)}, frame {max(e.draw_costs)} Lua steps, {e.commands} commands, {e.H[b'font_n']} fonts, save {len(e.saved)} bytes")
        self.assertLess(max(e.costs), 120000); self.assertLess(max(e.draw_costs), 60000)   # 0.2.0 took 3.4 million for a step
        e.tap(*GO); self.assertEqual(e.run()[b'n'], 0)  # once more
    def test_death_and_again(self):
        e = Emu(); a = Player(e); p = a.p; only(p, x=2, y=5); p[b'hp'] = 1; p[b'x'], p[b'y'] = 3, 5
        a.do('right'); self.assertEqual(p[b'hp'], 0)
        e.shot(); e.tap(*GO); self.assertEqual(e.run()[b'hp'], 8); self.clean(e)
    def test_every_view(self):  # each place, side, door and light has a picture of its own
        e = Emu(); F, R = e.H[b'module'](b'frames'), e.H[b'module'](b'rules'); n = 0
        for y, r in enumerate(grid(e)):
            for x, c in enumerate(r):
                if c in '#G': continue
                for d in range(1, 5):
                    for s in range(16):
                        p = R[b'new'](); p[b'x'], p[b'y'], p[b'd'] = x, y, d
                        p[b'door_a'], p[b'door_b'], p[b'power'], p[b'lamp'] = (bool(s & 1 << i) for i in range(4))
                        if c == 'D': p[b'door_a' if x == 4 else b'door_b'] = True
                        self.assertIsNotNone(F[b'name'](p), (x, y, d, s)); F[b'show'](p); n += 1
        self.assertGreater(n, 3000); self.clean(e)
    def test_quick_second_tap(self):
        for g in ('tap', 'double_tap', 'long'):
            e = Emu(); e.tap(*GO); x = e.run()[b'x']; e.tap(240, 250, g); self.assertEqual(e.run()[b'x'], x + 1, g)
    def test_swipes_and_keys(self):
        e = Emu(); e.tap(*GO)
        e.swipe(240, 300, 240, 120, 'swipe_up'); self.assertEqual(e.run()[b'x'], 2)
        e.swipe(300, 300, 100, 300, 'swipe_left'); self.assertEqual(e.run()[b'd'], 1)
        e.key('down'); self.assertEqual(e.run()[b'd'], 2); e.key('up'); self.assertEqual(e.run()[b'd'], 1)
        e.tap(56, 644, 'tap'); e.swipe(56, 644, 280, 644, 'swipe_right'); self.assertEqual(e.run()[b'd'], 4)  # from button to button: nothing
        e.key('back'); self.assertFalse(e.left); e.key('back'); self.assertTrue(e.left)
        e = Emu(keys=['left', 'right', 'ok']); e.tap(*GO); e.key('up'); self.assertEqual(e.run()[b'x'], 2); e.key('ok'); self.clean(e)
    def test_save(self):
        e = Emu(); a = Player(e); a.walk(4, 5); a.do('lamp'); e.saved = None
        e.H[b'ctx'][b'save_state'](e.H[b'ctx']); f = Emu(e.saved); f.tap(*GO)
        self.assertEqual(pos(f.run()), pos(a.p)); self.assertFalse(f.run()[b'lamp']); f.shot(); self.clean(f)
        for old in ('{"run":{"x":1}}', '{"run":5}', '{"screen":"play","px":3}', '{"run":{"v":2,"x":1,"y":5,"seen":[]}}', '{"run":{"v":3,"x":1,"y":5,"seen":[],"foes":[]}}'):
            f = Emu(old); f.tap(*GO); f.shot(); self.assertEqual(f.run()[b'n'], 0); self.clean(f)
    def test_every_picture(self):  # every enemy at every distance, every weapon, the screen of weapons
        for k in (b'dog', b'rats', b'listener', b'guard'):
            for far in range(1, 6):
                for w in range(1, 6):
                    e = Emu(); a = Player(e); p = a.p; only(p, k, 1 + far, 5, alert=6); p[b'own'][w] = True; a.do('arms'); e.tap(240, 64 + (w - 1) * 114 + 50)
                    for s in (None, True): p[b'foes'][1][b'aim'] = s if k == b'guard' else None; a.do('arms'); a.do('lamp') if s and far > 3 else e.tap(360, 755); a.see()
                    self.assertEqual(p[b'w'], w); self.clean(e)
    def test_random_a(self): self.random_player(range(0, 4))
    def test_random_b(self): self.random_player(range(4, 8))
    def test_random_c(self): self.random_player(range(8, 12))
    def random_player(self, seeds):
        for seed in seeds:
            r = random.Random(seed); e = Emu(wide=1.08, size=((480, 800), (480, 800), (528, 792), (688, 1144))[seed % 4]); k = min(e.size[0] / 480, e.size[1] / 800)
            for w in range(1, 6) if seed % 2 else (): e.run()[b'own'][w] = True; e.run()[b'mag'][w] = 1; e.run()[b'box'][1 + w % 3] = 9
            for i in range(250):
                q = r.random()
                if q < .75: e.tap(int(r.random() * 480 * k), int((r.random() * 736 + 64) * k), r.choice(('tap', 'tap', 'double_tap', 'long')))
                elif q < .85: e.key(r.choice(('up', 'down')))
                elif q < .9: e.swipe(200, 300, 260, 200, r.choice(('swipe_up', 'swipe_left', 'swipe_down', 'swipe_right')))
                else: e.tap(*[int(v * k) for v in r.choice(((240, 650), BUTTON['act'], BUTTON['up']))])
                e.ops()
                if r.random() < .5: e.wait(r.choice((50, 200, 1000)))
            self.assertEqual(e.problems()[:3], [], f'seed {seed}')


class Package(unittest.TestCase):
    def test_limits(self):
        man = json.loads((ROOT / 'build/pkg/manifest.json').read_text()); data = ROOT / 'build/pkg/data'
        self.assertEqual({d['name'] for d in man['data_files']}, {p.name for p in data.iterdir()}); self.assertLessEqual(len(man['data_files']), 128)
        for d in man['data_files']: self.assertLessEqual((data / d['name']).stat().st_size, d['max_bytes'])
    def test_container(self):  # the package read back
        sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tools/vendor')]
        import xtapp
        man = json.loads((ROOT / 'build/pkg/manifest.json').read_text()); b = (ROOT / f'Depot17-{man["version"]}.xtapp').read_bytes()
        s = xtapp.licorice_sections(b); self.assertGreater(s['data'][1], 1e6); self.assertGreater(s['code'][1], 1e4)


def names(s): return [n for t in s for n in (names(t) if isinstance(t, unittest.TestSuite) else [t.id().split('.', 1)[1]])]
def one(n): r = unittest.TestResult(); t = time.time(); unittest.defaultTestLoader.loadTestsFromName(n, sys.modules[__name__]).run(r); return n, time.time() - t, [x[1] for x in r.failures + r.errors]
if __name__ == '__main__':  # all of them side by side: python tests/test_game.py
    todo = sys.argv[1:] or names(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__])); bad = 0
    with mp.Pool(6) as pool:
        for n, t, why in pool.imap_unordered(one, todo): bad += bool(why); print('FAIL' if why else 'ok  ', f'{t:5.1f} s', n, *why, flush=True)
    print(len(todo), 'tests,', bad, 'failed'); sys.exit(bool(bad))
