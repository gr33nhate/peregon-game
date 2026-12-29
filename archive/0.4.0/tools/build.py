"""Builds the game: src/ + rendered pictures -> build/pkg/ (the app folder), Depot17-<version>.xtapp and build/Depot17-studio.zip.

  .venv/bin/python tools/build.py            (run art/render.py first when the map or the art has changed)
"""
import base64, hashlib, io, json, pathlib, shutil, struct, sys, zipfile, zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'art'), str(ROOT / 'tools')]
import sprites, xtpack  # noqa: E402

W, H, PKG = 480, 416, ROOT / 'build/pkg'
FONT = '/System/Library/Fonts/Supplemental/Arial Black.ttf'


def frame(bits):  # 1 = black, rows of 60 bytes -> one line of text
    raw = np.ascontiguousarray(bits).tobytes()
    assert len(raw) == W * H // 8
    return base64.b64encode(zlib.compress(raw, 9))


def lettering(size, text, px, y, spread=0):  # a mask of a centred line of text
    im = Image.new('L', size); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, px)
    d.text((size[0] / 2, y), text, 255, font=f, anchor='mm', stroke_width=spread)
    return np.asarray(im) > 127


def cover(views, pics):
    ink = np.unpackbits(views['4_5_2__t'] if '4_5_2__t' in views else views['1_5_2__t'], axis=1)[:, :W].astype(bool).copy()
    a, m = (x.astype(bool) for x in pics['cover_dog'])
    x, y = (W - a.shape[1]) // 2, H - a.shape[0] + 40
    h = H - y; box = ink[y:, x:x + a.shape[1]]
    box[m[:h]] = a[:h][m[:h]]
    for text, px, cy in (('ПЕРЕГОН', 78, 58), ('ДЕПО 17', 34, 114)):
        ink[lettering((W, H), text, px, cy, 6)] = True   # a black edge, white letters
        ink[lettering((W, H), text, px, cy)] = False
    return np.packbits(ink, axis=1)


def icon(w, h):  # a lit round tunnel with rails, a dog's head in it: drawn anew, the big picture is unreadable at this size
    k = 8; im = Image.new('L', (w * k, h * k), 0); d = ImageDraw.Draw(im)
    at = lambda *t: [((w - 88) / 2 + x) * k if n % 2 == 0 else x * k for n, x in enumerate(t)]
    d.ellipse(at(6, 6, 82, 82), fill=255); d.ellipse(at(10, 10, 78, 78), outline=0, width=2 * k)
    head = [(17, 14), (31, 27), (44, 25), (57, 27), (71, 14), (72, 42), (66, 58), (56, 74), (44, 79), (32, 74), (22, 58), (16, 42)]
    d.polygon(at(*sum(head, ())), fill=0)
    for f in (lambda x: x, lambda x: 88 - x):  # eyes, inner ears, fangs
        for t in ([(24, 38), (39, 46), (36, 50), (28, 48)], [(21, 22), (29, 30), (23, 35)], [(34, 60), (40, 60), (37, 69)]):
            d.polygon(at(*sum(((f(x), y) for x, y in t), ())), fill=255)
    d.polygon(at(39, 53, 49, 53, 44, 58), fill=255)
    return im.resize((w, h), Image.LANCZOS).point(lambda v: 255 if v > 127 else 0)


def xic(im):  # the picture format of Studio and of the package, 1 bit
    return xtpack.build_xic_1bpp(im)


def data(views, pics, spr):
    cells, index = defaultdict(list), defaultdict(list)
    with ThreadPoolExecutor() as ex: lines = dict(zip(views, ex.map(lambda k: frame(views[k]), views)))
    for key in sorted(views):
        x, y, d, tag, mode = key.split('_'); cells[(int(x), int(y))].append((d + tag, mode, key))
    files = {}
    for (x, y), items in sorted(cells.items()):
        body, at = b'', {}
        for tag, mode, key in items:
            s = lines[key]
            if s not in at: at[s] = len(body); body += s + b'\n'
            index[f'{x}_{y}'].append(f'{tag}{mode}:{at[s]}')
        files[f'v_{x}_{y}.txt'] = body
    files['arms.txt'] = base64.b64encode(zlib.compress(np.packbits(pics['arms'], axis=1).tobytes(), 9)) + b'\n'
    files['cover.txt'] = frame(cover(views, pics)) + b'\n'
    body, place = b'', {}
    for name, v in spr.items():
        if not v: continue
        a = np.asarray(Image.open(io.BytesIO(v[0])).convert('RGBA')); _, w, h, dx, dy = v
        pad = (W // 2 + dx) % 8                                      # whole bytes when it stands in the middle
        m = np.pad(a[..., 3] >= 128, ((0, 0), (pad, -(pad + w) % 8))); ink = np.pad(a[..., 0] < 128, ((0, 0), (pad, -(pad + w) % 8))) & m
        rows = b''                                                   # for each row: where the picture starts, its solid run, where it ends
        for q in np.packbits(m, axis=1):
            on = np.nonzero(q)[0]; lo, hi = (int(on[0]), int(on[-1]) + 1) if len(on) else (0, 0); best = (hi, hi); i = lo
            while i < hi:
                j = i
                while j < hi and q[j] == 255: j += 1
                if j - i > best[1] - best[0]: best = (i, j)
                i = max(j, i + 1)
            rows += bytes((lo, *best, hi))
        place[name] = (len(body), m.shape[1] // 8, h, (W // 2 + dx - pad) // 8, dy)
        body += base64.b64encode(zlib.compress(rows + np.packbits(m, axis=1).tobytes() + np.packbits(ink, axis=1).tobytes(), 9)) + b'\n'
    files['sprites.txt'] = body
    lua = '-- Made by tools/build.py: where every picture starts in its file.\nreturn { views = {\n'
    lua += ''.join(f'  ["{c}"] = " {" ".join(t)}",\n' for c, t in sorted(index.items())) + '}, sprites = {\n'
    lua += ''.join(f'  ["{n}"] = {{ {", ".join(map(str, p))} }},\n' for n, p in place.items()) + '} }\n'
    for name, blob in files.items():
        assert len(blob) <= 256 * 1024, f'{name}: {len(blob)} bytes'
        assert max(map(len, blob.split(b'\n'))) < 65536, name
    return files, lua


def studio_zip(man, code, files, icons):
    pub = dict(man); refs, assets, blobs = {}, [], {}
    for key, im in icons.items():
        b = xic(im); sha = hashlib.sha256(b).hexdigest(); w, h = im.size
        refs[key] = {'key': key, 'width': w, 'height': h, 'bpp': 1, 'contentHash': sha, 'origin': 'user'}
        assets.append({'key': key, 'width': w, 'height': h, 'bpp': 1, 'contentHash': sha, 'process': {}, 'xicPath': f'assets/xic/{key}.xic',
                       'rawPath': None, 'rawType': '', 'xicType': 'application/x-xic'})
        blobs[f'assets/xic/{key}.xic'] = b
    source = {'manifest.json': json.dumps(pub, ensure_ascii=False, indent=2).encode(), **code, **{f'data/{n}': b for n, b in files.items()}}
    project = {'format': 'xtapp-studio-project-archive', 'version': 1,
               'project': {'sourceProjectId': 'depot17-local', 'name': 'Depot 17', 'device': 'x4_pro', 'manifest': pub, 'assetRefs': refs, 'folders': [], 'presentation': {'storeCover': None}},
               'sourceFiles': sorted(source), 'assets': assets, 'exportedAt': '2026-12-29T00:00:00.000Z'}
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr('xtapp-studio/project.json', json.dumps(project, ensure_ascii=False, indent=2))
        z.writestr('README.md', '# Depot 17\n\nXTApp Studio project archive made by tools/build.py.\n')
        for n in sorted(source): z.writestr('project-files/' + n, source[n])
        for n, b in blobs.items(): z.writestr(n, b)
    return out.getvalue()


def main():
    views = dict(np.load(ROOT / 'build/views.npz')); spr, pics = sprites.build()
    files, index = data(views, pics, spr)
    man = json.loads((ROOT / 'src/manifest.json').read_text())
    man['data_files'] = xtpack.list_data_files(sorted(files.items()))
    code = {p.name: p.read_bytes() for p in sorted((ROOT / 'src').glob('*.lua'))}
    code['frames_index.lua'] = index.encode()
    if PKG.exists(): shutil.rmtree(PKG)
    (PKG / 'data').mkdir(parents=True); (PKG / 'assets').mkdir()
    (PKG / 'manifest.json').write_text(json.dumps(man, ensure_ascii=False, indent=2))
    for n, b in code.items(): (PKG / n).write_bytes(b)
    for n, b in files.items(): (PKG / 'data' / n).write_bytes(b)
    big = Image.new('L', (200, 150), 0); big.paste(icon(88, 88).resize((132, 132), Image.NEAREST), (34, 9))
    icons = {'icon_s': icon(88, 88), 'icon_l': big}
    for k, im in icons.items(): im.save(PKG / 'assets' / f'{k}.png')
    body = [('index.lua', code['index.lua'])] + [(n, b) for n, b in code.items() if n != 'index.lua']
    local = {k: v for k, v in man.items() if k not in ('app_icon_s', 'app_icon_l')}  # here the icon has a section of its own
    xtpack.validate_manifest(local, 'manifest.json')
    pkg, _ = xtpack.build_container(local, xtpack.device_pubkey(), body, sorted(files.items()), xtpack.build_xtab([('app_icon_s', xic(icons['icon_s']))]))
    out = ROOT / f'Depot17-{man["version"]}.xtapp'; out.write_bytes(pkg)
    z = studio_zip(man, code, files, icons); (ROOT / 'build/Depot17-studio.zip').write_bytes(z)
    print(f'{len(views)} pictures, data {sum(map(len, files.values())) / 1e6:.1f} MB in {len(files)} files, code {sum(map(len, code.values()))} bytes')
    print(f'{out.name} {len(pkg) / 1e6:.2f} MB, build/Depot17-studio.zip {len(z) / 1e6:.2f} MB')
    assert len(z) < 10e6


if __name__ == '__main__': main()
