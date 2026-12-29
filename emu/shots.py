"""Pictures of the game as the bot walks it -> build/shots/*.png and sheets build/shots_*.png:  .venv/bin/python emu/shots.py
Every room of every station, every speaker, every comic and every screen is taken once."""
import multiprocessing as mp, pathlib, re, shutil, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'emu'), str(ROOT / 'tests')]
from PIL import Image  # noqa: E402
import bot as B  # noqa: E402

BOOKS = [{'id': '1', 'title': 'Мы', 'author': 'Е. Замятин', 'status': 'finished', 'percent': 100}, {'id': '2', 'title': 'Пикник на обочине', 'author': 'А. и Б. Стругацкие', 'status': 'reading', 'percent': 42}, {'id': '3', 'title': 'Солярис', 'author': 'С. Лем', 'status': 'unread', 'percent': 0}]


class Camera(B.Bot):
    shots = None
    def look(self):
        z = super().look(); self.shots = self.shots if self.shots is not None else {}; k = self.name(); key = None
        if k == 'raid':
            r = self.e.do("local R, P = require('raid'), require('place'); local _, n = R.room(); local f = R.status(); return P.m.id .. '_' .. (n or 0), f and P.m.id .. '_foe_' .. f.k")
            for q in r:
                if q and q.decode() not in self.shots: key = q.decode()
        elif k == 'talk': key = 'talk_' + re.sub(r'\W+', '', self.e.do("local V = require('view'); local o = require('ui').hot; return (require('raid').p and require('place').m.id or 'base')").decode() + '_' + '-'.join(sorted(self.options().values()))[:24])
        elif k == 'next': key = 'story_' + str(hash(tuple(o[6] for o in self.e.ops() if o[0] == b'text')) % 99991)
        elif k == 'base': key = f'base_{self.g()[b"day"]}'
        elif k == '?': key = 'screen_' + '-'.join(sorted(z))[:40]
        else: key = 'screen_' + k
        if key and key not in self.shots: self.shots[key] = self.e.shot()
        return z


def album(job):
    plan, seed, kw = job; b = Camera(plan, seed, books=BOOKS, **kw)
    try: b.play()
    except AssertionError as x: print(plan, seed, str(x)[:200])
    if plan == 'home' and 'pack' not in kw:
        b.e.press('title')
    return {f'{plan}{seed}_{k}': im for k, im in b.shots.items()}


if __name__ == '__main__':
    out = ROOT / 'build/shots'; shutil.rmtree(out, ignore_errors=True); out.mkdir()
    with mp.Pool(3) as pool: sets = pool.map(album, [('line', 6, {}), ('home', 7, {}), ('cruel', 1, {'locale': 'en'})], 1)
    for s in sets:
        for k, im in s.items(): im.save(out / f'{k}.png')
    def sheet(name, ims, cols=8):
        for p in range(0, len(ims), cols * 2):
            part = ims[p:p + cols * 2]; w = Image.new('L', (490 * cols, 810 * -(-len(part) // cols)), 128); [w.paste(im, (i % cols * 490, i // cols * 810)) for i, im in enumerate(part)]; w.save(ROOT / f'build/shots_{name}{p // (cols * 2) + 1}.png')
    for f in ROOT.glob('build/shots_*.png'): f.unlink()
    a = sets[0]; g = lambda f: [im for k, im in a.items() if f(k.split('_', 1)[1])]
    sheet('raid', g(lambda k: not k.startswith(('talk', 'story', 'base', 'screen')))); sheet('talk', g(lambda k: k.startswith('talk'))); sheet('story', g(lambda k: k.startswith(('story', 'base', 'screen')))); sheet('en', [im for k, im in sets[2].items() if '_story' in k or '_screen' in k or '_talk' in k])
    print({p.name: Image.open(p).size for p in sorted(ROOT.glob('build/shots_*.png'))})
