"""One view of a corridor straight from the pieces, without the game: to judge the drawing quickly.
    python emu/look.py wall floor ceiling sprite,... hand"""
import pathlib, sys
import numpy as np
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'art'))
import blocks as K, press


def scene(wall, floor, ceil, things=(), hand=None, spr=None, deep=3):
    out = np.zeros((416, 480), bool); un = lambda b: np.unpackbits(np.frombuffer(b[:208 * 60], 'uint8').reshape(208, -1), axis=1).astype(bool); out[208:] = un(K.make_floor(floor)); out[:208] = un(K.make_ceiling(ceil))
    k, _, th = wall.partition('+'); tx = K.g(K.base(k)); Y, X = np.mgrid[0:416, 0:480]; w = np.abs(X + .5 - 240) / .5; z = K.F / np.maximum(w, 1); ZZ = np.array(K.Z + [9, 9]); f = np.searchsorted(np.array(K.Z[1:]), z); u = (z - ZZ[np.minimum(f, 7)]) / np.maximum(.01, ZZ[np.minimum(f + 1, 7)] - ZZ[np.minimum(f, 7)])
    hh = w * K.R; v = (Y + .5 - 208 + hh) / (2 * hh); m = (v >= 0) & (v < 1) & (z < K.Z[deep])
    for kind, s in (('left', X < 240), ('right', X >= 240)):
        uu = np.where(X < 240, u, 1 - u); l = K.smp(tx, np.clip(uu, 0, .999), np.clip(v, 0, .999)) * K.light(z) * .8; l = np.where((u > .985) | (u < .012), 0, l); i = press.ink(l, kind); out[m & s] = i[m & s]
    if th: tx = K.g(K.thing(K.base(k), th))
    W, H = K.WID[deep], K.HALF[deep]; U, V = np.meshgrid((np.arange(W) + .5) / W, (np.arange(2 * H) + .5) / (2 * H)); l = K.smp(tx, U, V) * K.light(K.Z[deep]); y0, x0 = 208 - H, 240 - W // 2; out[y0:y0 + 2 * H, x0:x0 + W] = press.ink(l, 'front', y0, x0)
    for name, dx in list(things) + ([(hand, 0)] if hand else []):
        i, a, x, y = spr[name]; x = 240 + x + dx
        for r in range(max(0, -y), min(len(i), 416 - y)):
            for c in np.nonzero(a[r])[0]:
                if 0 <= x + c < 480: out[y + r, x + c] = i[r, c]
    return out
def show(l, path, n=4):
    im = Image.new('L', (n * 486, (len(l) + n - 1) // n * 422), 128)
    for q, a in enumerate(l): im.paste(Image.fromarray(np.where(a, 0, 255).astype('uint8')), (q % n * 486, q // n * 422))
    im.save(ROOT / 'build' / path)


if __name__ == '__main__':
    import actors
    spr, _, _ = actors.build()
    show([scene('tile', 'check', 'vault', [('dog_b1', 0)], 'hand_knife', spr), scene('brick+books', 'wood', 'ceil', [('man_mark2', 0), ('table2', -140)], 'hand_pistol', spr), scene('conc+locker', 'conc', 'ceil', [('man_raider2', 30), ('crate2', -130)], 'hand_double', spr), scene('house', 'road', 'sky', [('car2', 100), ('tree3', -60)], 'hand_rifle', spr),
          scene('dark', 'grate', 'ceil', [('listener1', 0)], 'hand_pump', spr), scene('metal+switch', 'slab', 'ceil', [('barrel1', -120), ('man_rita1', 60)], 'hand_knife', spr), scene('plaster+med', 'check', 'vault', [('bed2', 0), ('man_ilina2', 90)], None, spr), scene('brick', 'soil', 'ceil', [('plants1', 0), ('man_matvey2', -110)], None, spr)], 'look.png')
