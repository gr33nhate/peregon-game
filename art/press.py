"""The look of the whole game: an engraving. Light becomes lines, and every plane has lines of its own direction.
Everything that is printed (walls, people, things, weapons, comics, the station) takes its lines from here."""
import numpy as np

GRAIN = np.array([[0]])
for _ in range(3): GRAIN = np.block([[4 * GRAIN, 4 * GRAIN + 2], [4 * GRAIN + 3, 4 * GRAIN + 1]])
GRAIN = (GRAIN + .5) / 64
_y, _x = np.mgrid[0:8, 0:8]
def _lines(t):  # 8 x 8 thresholds: lines first, a little grain to make the steps between them soft; all 64 levels are used once
    v = np.abs((t % 1) * 2 - 1) * 8 + GRAIN * 1.7; return (np.argsort(np.argsort(v.ravel(), kind='stable')).reshape(8, 8) + .5) / 64
# front: walls ahead; left, right: walls at the sides; flat: floors, ceilings, water, sky; thing: people and things, across the lines of the walls
KIND = {'front': _lines((_x + 2 * _y) / 8 + .03), 'left': _lines((_x + 2 * _y) / 8 + .03), 'right': _lines((2 * _y - _x) / 8 + .03), 'flat': _lines(_y / 4 + .03), 'thing': _lines((2 * _y - _x) / 8 + .03), 'steep': _lines((2 * _x + _y) / 8 + .03), 'grain': GRAIN}


def lines(kind, h, w, y0=0, x0=0):
    """Thresholds for a piece of the page: its upper left dot lies at x0, y0."""
    b = KIND[kind]; return b[(np.arange(h) + y0)[:, None] % 8, (np.arange(w) + x0)[None] % 8]
def tone(l, k=1.): """More paper and more black: a print has little grey."""; return np.clip((l - .46) * 1.22 * k + .5, 0, 1)
def ink(l, kind='front', y0=0, x0=0, k=1.): h, w = l.shape; return ~(tone(l, k) > lines(kind, h, w, y0, x0) * .95 + .025)
