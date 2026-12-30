"""Builds the game: src/ + drawn pictures -> build/pkg/ (the app folder), Depot17-<version>.xtapp and build/Depot17-studio.zip.

  .venv/bin/python tools/build.py
Which faces of walls are needed is read from the plans of the stations; everything drawn is kept in build/art, a second run is quick.
"""
import base64, hashlib, io, json, multiprocessing as mp, pathlib, shutil, sys, zipfile, zlib
import numpy as np
from PIL import Image, ImageDraw
from lupa.lua55 import LuaRuntime

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'art'), str(ROOT / 'tools')]
import letters, actors, blocks, comics, station, xtpack, navigation, lang  # noqa: E402

PKG, KEEP = ROOT / 'build/pkg', ROOT / 'build/art'
STATIONS = [p.stem[3:] for p in sorted((ROOT / 'src').glob('st_*.lua'))]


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


def needed():  # faces, floors and ceilings of all the stations
    L = LuaRuntime(); src = ROOT / 'src'; L.execute(f"package.path = '{src}/?.lua'")
    ask = L.execute("""local G = require('game'); G.new(5); G.lang = 1; require('base').start(); local P = require('place'); require('raid')
      return function(id) local out = {}; for f in pairs(P.faces(id)) do out[#out + 1] = f end; local m = P.build(id); local fl = {}; for _, f in pairs(m.floor) do fl[f] = true end; for f in pairs(fl) do out[#out + 1] = 'floor:' .. f end
      out[#out + 1] = m.d.walls[1]; return table.concat(out, ' ') end""")
    out = {'house', 'gate', 'floor:conc', 'ceil:ceil', 'ceil:vault', 'ceil:sky', 'ceil:high', 'tile+escape', 'floor:road', 'floor:soil', 'floor:water', 'fence'}
    for s in STATIONS: out |= set(ask(s).split())
    return sorted(out)


def _piece(job):
    name, seal = job; f = KEEP / f'{name.replace(":", "_")}-{seal}.bin'
    if f.exists(): return name, f.read_bytes()
    kind, _, k = name.rpartition(':'); b = {'': blocks.make_face, 'floor': blocks.make_floor, 'ceil': blocks.make_ceiling}[kind](k); f.write_bytes(b); return name, b


def text(raw, n=1):  # lines of text no longer than the reader allows
    while True:
        k = -(-len(raw) // n); s = [base64.b64encode(zlib.compress(raw[i:i + k], 9)) for i in range(0, len(raw), k)]
        if max(map(len, s)) < 65000: return b'\n'.join(s) + b'\n', len(s)
        n += 1


def cutout(ink, m, x, y):  # the byte 30 is the middle of the view
    pad = (240 + x) % 8; w = m.shape[1]; q = ((0, 0), (pad, -(pad + w) % 8)); m, ink = np.pad(m, q), np.pad(ink, q); ink = ink & m; rows = b''
    for r in np.packbits(m, axis=1):  # for each row: where the picture starts, its solid run, where it ends
        on = np.nonzero(r)[0]; lo, hi = (int(on[0]), int(on[-1]) + 1) if len(on) else (0, 0); best = (hi, hi); i = lo
        while i < hi:
            j = i
            while j < hi and r[j] == 255: j += 1
            if j - i > best[1] - best[0]: best = (i, j)
            i = max(j, i + 1)
        rows += bytes((lo, *best, hi))
    return rows + np.packbits(m, axis=1).tobytes() + np.packbits(ink, axis=1).tobytes(), m.shape[1] // 8, m.shape[0], (240 + x - pad) // 8, y


GLYPHS, WALLS = {}, set()
SCREENS = ('', 480, 1.), ('688', 688, 1.43), ('758', 752, 1.28)  # X4 Pro, Classic and Neo; X4 Ultra; X6 (a row of a layer is whole bytes)
def pictures():
    KEEP.mkdir(parents=True, exist_ok=True); seal = hashlib.sha256((ROOT / 'art/blocks.py').read_bytes() + (ROOT / 'art/textures.py').read_bytes() + (ROOT / 'art/press.py').read_bytes()).hexdigest()[:10]
    with mp.Pool(min(8, max(1, mp.cpu_count() - 2))) as pool:
        out = {k: (b, 0, 0, 0, 0) for k, b in pool.imap_unordered(_piece, [(n, seal) for n in needed()], 2)}; WALLS.update(k for k in out if ':' not in k)
    spr, _, sheet = actors.build()
    for k, v in spr.items(): out[k] = cutout(*v)
    big = {'arms': sheet[1]}
    for name, wide, k in SCREENS:  # things and letters; the letters are drawn anew for every width of a screen
        big['sheet' + name], where = letters.sheet(wide, k, np.asarray(sheet[0], bool)); GLYPHS[f'glyphs{name}.lua'] = letters.lua(where, k).encode()
    for k, a in big.items():
        a = np.asarray(a, bool); assert a.shape[1] % 8 == 0 and max(a.shape) <= {'sheet688': 1144, 'sheet758': 1024}.get(k, 768), (k, a.shape); out[k] = np.packbits(a, axis=1).tobytes(), a.shape[1] // 8, len(a), 0, 0
    pics, cuts, props = station.kept()
    for k, (i, m, x, y) in cuts.items(): out[k] = cutout(i, m, x - 240, y)
    for k, (l, a) in props.items():
        for f in range(1, 6): out[k + str(f)] = cutout(*actors.distance(l, a, f, 1.0, gain=1 + f * .07))
    for k, a in {**comics.build(), **pics, **navigation.pictures()}.items(): assert a.shape[1] == 480, k; out[k] = np.packbits(np.asarray(a, bool), axis=1).tobytes(), 60, a.shape[0], 0, 0
    for f in sorted((ROOT / 'art/post').glob('*.png')):  # the view of every station for the map of the line: made by art/postcards.py
        a = np.asarray(Image.open(f).convert('L')) < 128; assert a.shape[1] == 480, f; out['post_' + f.stem] = np.packbits(a, axis=1).tobytes(), 60, a.shape[0], 0, 0
    return out


def split(cut):  # a line with five figures for every part, where its own line starts; then the parts, a line for each
    L = [base64.b64encode(z) + b'\n' for z in cut]; at, head = len(L) * 5 + 1, b''
    for z in L: head += b'%05d' % at; at += len(z)
    assert at < 100000 and len(head) == len(L) * 5; return head + b'\n' + b''.join(L)


def parts(name, raw):
    """A wall -> its fronts at five distances, then the left and the right side of every place; a floor -> as it is seen along and across. Each compressed alone:
    the view takes only the parts it sees (part and shape in src/view.lua). Anything else -> None."""
    kind, _, _ = name.rpartition(':')
    if kind == 'floor': sizes = [12480] * (len(raw) // 12480)
    elif kind or name not in WALLS: return None
    else:
        tall = 1 if len(raw) < 50000 else 3; sizes = [blocks.WID[i] // 8 * (min(208, blocks.HALF[i] * tall) + blocks.HALF[i]) for i in range(1, 6)]
        for f in range(5):
            for k in range(1, 6):
                q = blocks.side_shape(f, k, tall)
                if q: sizes += [((q[0] // 8 - q[1] // 8) + 2) * (q[2] + q[3])] * 2
    assert sum(sizes) == len(raw), (name, len(raw), sum(sizes)); out, p = [], 0
    for n in sizes: out.append(zlib.compress(raw[p:p + n], 9)); p += n
    return out


def data(pics):
    files, body, n, lua = {}, b'', 1, '-- Made by tools/build.py: file, start, width in bytes, height, left byte, top, lines. One string and not a table: a table of so many small tables takes five times more memory.\nreturn [[\n'
    for name in sorted(pics):
        raw, *m = pics[name]; cut = parts(name, raw)
        if cut: s, k = split(cut), 1
        else: s, k = text(raw, 4 if name.startswith(('sheet', 'arms')) else 1)
        if len(body) + len(s) > 250000: files[f'p{n:02d}.txt'] = body; body = b''; n += 1
        lua += f'{name} p{n:02d}.txt {len(body)} {" ".join(str(int(v)) for v in m)} {k}\n'; body += s
    files[f'p{n:02d}.txt'] = body
    assert len(files) <= 128 and max(map(len, files.values())) <= 256 * 1024
    return files, lua + ']]\n'


def shelves(index, count=256):
    """The list of the pictures -> lines by the sum of the letters of a name without its last figures (q01.txt ...) and a short pics.lua: where every line starts."""
    lines = [[] for _ in range(count)]
    for l in index.split('[[\n')[1].split(']]')[0].splitlines():
        name, file, rest = l.split(' ', 2); h = 0
        for c in name.rstrip('0123456789').encode(): h = h * 31 + c & 0xFFFF
        lines[h % count].append(f'{name} {int(file[1:-4])} {rest}')
    files, body, n, at = {}, b'', 1, []
    for q in lines:
        s = (';' + ';'.join(q) + ';\n').encode()
        if len(body) + len(s) > 250000: files[f'q{n:02d}.txt'] = body; body = b''; n += 1
        at.append(n << 20 | len(body)); body += s
    files[f'q{n:02d}.txt'] = body
    return files, '-- Made by tools/build.py: where the lines of the list of pictures start: the number of a file q??.txt << 20 | a byte.\nreturn { ' + ', '.join(map(str, at)) + ' }\n'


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
    pics = pictures(); files, index = data(pics); more, index = shelves(index); files.update(more)
    words, texts, names = lang.languages(); files.update(texts); assert len(files) <= 128
    man = json.loads((ROOT / 'src/manifest.json').read_text()); man['display_names'].update(names); assert f"local VERSION = '{man['version']}'" in (ROOT / 'src/index.lua').read_text()
    man['data_files'] = xtpack.list_data_files(sorted(files.items()))
    code = {p.name: p.read_bytes() for p in sorted((ROOT / 'src').glob('*.lua'))}
    code['pics.lua'] = index.encode(); code['langs.lua'] = words.encode(); code.update(GLYPHS)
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
    out = (ROOT if 'release' in sys.argv else ROOT / 'build') / f'Depot17-{man["version"]}.xtapp'; out.write_bytes(pkg)  # drafts stay in build/: what lies in the root goes to the reader
    z = studio_zip(man, code, files, icons); (ROOT / 'build/Depot17-studio.zip').write_bytes(z)
    print(f'{len(pics)} pictures, data {sum(map(len, files.values())) / 1e6:.1f} MB in {len(files)} files, code {sum(map(len, code.values()))} bytes')
    print(f'{out.name} {len(pkg) / 1e6:.2f} MB, build/Depot17-studio.zip {len(z) / 1e6:.2f} MB')
    assert len(z) < 10e6


if __name__ == '__main__': main()
