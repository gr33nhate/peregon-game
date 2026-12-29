"""The look-around mode in pictures: every weapon, the inventory, the store, the base -> build/tour.png
    .venv/bin/python emu/tour.py [station ...]"""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path[:0] = [str(ROOT / 'emu'), str(ROOT / 'tests')]
from PIL import Image  # noqa: E402
import bot as B  # noqa: E402


def start(**kw):
    b = B.Bot('home', 5, **kw); b.look(); b.said = {}; b.press('settings'); b.press('dev'); return b, b.e
def sheet(ims, path, cols=6, k=1.):
    w = Image.new('L', (490 * cols, 810 * -(-len(ims) // cols)), 128); [w.paste(im, (i % cols * 490, i // cols * 810)) for i, im in enumerate(ims)]; w = w if k == 1 else w.resize((int(w.width * k), int(w.height * k)), Image.LANCZOS); w.save(ROOT / 'build' / path); return w.size


if __name__ == '__main__':
    b, e = start(); L = [e.shot()]; go = lambda *k: (e.press(*k), L.append(e.shot()))
    go('pack'); go('bag'); go('slot', 5); e.press('back'); e.press('back'); go('menu'); go('dev'); e.press('back'); e.press('back')
    for s, guns in zip(sys.argv[1:] or ['sklad', 'botanika', 'kazarma', 'prospekt'], (('pistol', 'knife'), ('double',), ('rifle',), ('pump',))):
        e.press('line'); e.press('sel', s); L.append(e.shot()) if s == 'sklad' else None; e.press('depart')
        while any(z[0] == 'skip' for z in e.zones()): e.press('skip')
        for g in guns: e.do(f"require('game').S.hero.hand = '{g}'"); e.press('right'); e.press('left'); L.append(e.shot())
        e.press('menu'); e.press('dev'); e.press('day'); L.append(e.shot()) if s == 'sklad' else None; e.press('next')
        while any(z[0] == 'pick' for z in e.zones()): e.press('pick', max(z[1] for z in e.zones() if z[0] == 'pick'))
    print(sheet(L, 'tour.png', 7, .55))
