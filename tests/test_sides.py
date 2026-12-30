"""The side view of a thing looks to the left: its back is on the right (raid.lua: angle).  .venv/bin/python tests/test_sides.py"""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'art'))
import atlas, station  # noqa: E402


def back(a):  # where the top quarter of the picture is, from -1 (left) to 1 (right)
    y, x = np.nonzero(a); top = x[y < y.min() + (y.max() - y.min()) / 4]
    return (top.mean() - (x.min() + x.max()) / 2) / ((x.max() - x.min()) / 2)


if __name__ == '__main__':
    for k in ('bench', 'bed', 'chair'):  # the back of a seat is its highest part
        for s in ('', '_hit', '_ruin'): v = back(atlas.sprite(k + '_side' + s)[1]); assert v > .2, (k + s, v)
    props = station.kept()[2]
    for side, sign in (('_side', 1), ('_left', -1)): v = back(props['it_library3' + side][1] & (props['it_library3' + side][0] > 0)); print('armchair', side, round(float(v), 2))
    a = props['it_kitchen3_side'][1]; b = props['it_kitchen3_left'][1]; assert back(a) > .2 and back(b) < -.2, (back(a), back(b))  # shelves go down to the front
    print('sides ok')
