"""Pictures of the main screens -> build/shots/*.png and build/shots.png:  .venv/bin/python emu/shots.py"""
import multiprocessing as mp, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'emu'), str(ROOT / 'tests')]
from PIL import Image  # noqa: E402
from emu import Emu  # noqa: E402
from test_game import BUTTON, GO, only  # noqa: E402


def scene(x, y, d, then=(), dog=None, foe=b'dog', alert=0, aim=None, gun=None, wait=1500, **kw):
    e = Emu(); e.tap(*GO); p = e.run(); p[b'x'], p[b'y'], p[b'd'] = x, y, d
    q = only(p, foe, *(dog or (1, 1)), alert=alert); q[b'aim'] = aim
    if not dog: q[b'hp'] = 0
    if gun:
        for i in range(1, gun + 1): p[b'own'][i] = True; p[b'mag'][i] = (0, 4, 2, 5, 3)[i - 1]
        p[b'w'] = gun; p[b'box'][1], p[b'box'][2], p[b'box'][3] = 6, 4, 3
    for k, v in kw.items(): p[k.encode()] = v
    e.tap(*BUTTON['map']); e.tap(240, 660)  # through another screen, so that the view is made anew
    for k in then: e.tap(*(BUTTON[k] if isinstance(k, str) else k))
    if wait: e.wait(wait)
    return e.shot()


def full_map():
    e = Emu(); e.tap(*GO); p = e.run()
    for i in range(1, 15 * 11 + 1): p[b'seen'][i] = 2
    p[b'x'], p[b'y'], p[b'd'] = 9, 8, 2; p[b'door_b'] = True; e.tap(*BUTTON['map']); return e.shot()


def ending(won):
    e = Emu(); e.tap(*GO); p = e.run()
    if won: p[b'x'], p[b'y'], p[b'd'], p[b'power'], p[b'call'], p[b'n'] = 2, 5, 4, True, True, 118; e.tap(*BUTTON['up'])
    else: p[b'hp'] = 1; only(p, x=2, y=5, alert=6); e.tap(*BUTTON['right'])
    return e.shot()


SCENES = {
    'title': lambda: Emu().shot(), 'start': lambda: scene(1, 5, 2), 'dog-far': lambda: scene(9, 8, 2, dog=(12, 8)),
    'dog-near': lambda: scene(9, 8, 2, dog=(11, 8), alert=6, hp=3), 'dog-bites': lambda: scene(9, 8, 2, dog=(10, 8), alert=6, hp=4), 'bite': lambda: scene(9, 8, 2, ('lamp', 'left', 'right'), dog=(10, 8), alert=6, wait=0),
    'fire': lambda: scene(9, 8, 2, ('act',), dog=(12, 8), wait=0), 'eyes': lambda: scene(9, 8, 2, dog=(12, 8), lamp=False), 'door': lambda: scene(7, 8, 2), 'door-open': lambda: scene(7, 8, 2, ('act',)),
    'medkit': lambda: scene(5, 7, 2, hp=2), 'note-floor': lambda: scene(8, 2, 1), 'board': lambda: scene(12, 9, 3), 'power': lambda: scene(12, 9, 3, ('act',)), 'gate': lambda: scene(13, 6, 1, power=True),
    'radio': lambda: scene(13, 6, 1, ('act',), power=True), 'corridor-power': lambda: scene(5, 5, 2, power=True, call=True), 'duty': lambda: scene(3, 2, 4), 'pump': lambda: scene(7, 8, 4), 'note': lambda: scene(8, 2, 1, ('up',)),
    'rats': lambda: scene(5, 5, 2, dog=(7, 5), foe=b'rats', gun=1), 'rats-near': lambda: scene(5, 5, 2, dog=(6, 5), foe=b'rats', alert=6, gun=1), 'rats-bite': lambda: scene(5, 5, 2, ('lamp', 'left', 'right'), dog=(6, 5), foe=b'rats', alert=6, gun=1, wait=0),
    'listener': lambda: scene(10, 2, 2, dog=(12, 2), foe=b'listener', gun=5), 'listener-near': lambda: scene(11, 2, 2, dog=(12, 2), foe=b'listener', alert=6, gun=4), 'guard-far': lambda: scene(3, 5, 2, dog=(6, 5), foe=b'guard', gun=3),
    'guard-aims': lambda: scene(3, 5, 2, dog=(5, 5), foe=b'guard', aim=True, alert=6, gun=5), 'guard-near': lambda: scene(3, 5, 2, dog=(4, 5), foe=b'guard', aim=True, alert=6, gun=1), 'guard-shot': lambda: scene(3, 5, 2, ('left',), dog=(6, 5), foe=b'guard', aim=True, alert=6, gun=3, wait=0),
    'shot-double': lambda: scene(3, 5, 2, ('act',), dog=(5, 5), gun=3, wait=0), 'shot-rifle': lambda: scene(3, 5, 2, ('act',), dog=(7, 5), gun=5, wait=0), 'slash': lambda: scene(3, 5, 2, ('act',), dog=(4, 5), foe=b'listener', gun=1, wait=0),
    'eyes-guard': lambda: scene(3, 5, 2, dog=(5, 5), foe=b'guard', gun=2, lamp=False), 'arms': lambda: scene(3, 5, 2, ('arms',), gun=3), 'arms-all': lambda: scene(3, 5, 2, ('arms',), gun=5), 'floor-pump': lambda: scene(1, 8, 3, gun=2), 'floor-rifle': lambda: scene(12, 2, 1, gun=2), 'armoury': lambda: scene(10, 2, 2, gun=4),
    'map': full_map, 'help': lambda: scene(1, 5, 2, ('notes',)), 'end': lambda: ending(True), 'dead': lambda: ending(False),
}
def make(n): return SCENES[n]()


if __name__ == '__main__':
    out = ROOT / 'build/shots'; out.mkdir(exist_ok=True); ims = []
    
    with mp.Pool(6) as pool: done = pool.map(make, SCENES)
    for n, im in zip(SCENES, done): im.save(out / f'{n}.png'); ims.append(im)
    rows = -(-len(ims) // 6); rows += rows % 2; w = Image.new('L', (490 * 6, 810 * rows), 128)
    for i, im in enumerate(ims): w.paste(im, (i % 6 * 490, i // 6 * 810))
    for r in range(rows // 2): w.crop((0, r * 1620, 2940, r * 1620 + 1620)).save(ROOT / f'build/shots{r + 1}.png')
    print(len(ims), 'pictures')
