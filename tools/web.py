"""The game as a web page:  .venv/bin/python tools/web.py   ->  build/web (after tools/build.py)
The page runs the same package and the same stand-in of the reader (emu/host.lua) as the tests do."""
import hashlib, json, pathlib, shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent


def site(pkg=ROOT / 'build/pkg', out=ROOT / 'build/web'):
    shutil.rmtree(out, ignore_errors=True); (out / 'data').mkdir(parents=True)
    sizes, sha = {}, hashlib.sha256()
    for p in sorted((pkg / 'data').iterdir()): b = p.read_bytes(); sha.update(b); sizes[p.name] = len(b); (out / 'data' / p.name).write_bytes(b)
    man = dict(version=sha.hexdigest()[:12], data=sizes, host=(ROOT / 'emu/host.lua').read_text(), web=(ROOT / 'web/web.lua').read_text(), code={p.stem: p.read_text() for p in sorted(pkg.glob('*.lua'))})
    (out / 'game.json').write_text(json.dumps(man, ensure_ascii=False))
    for n in ('index.html', 'host.js', 'page.js'): shutil.copy(ROOT / 'web' / n, out / n)
    lib = ROOT / 'web/vendor/wasmoon'
    shutil.copy(lib / 'index.js', out / 'wasmoon.js'); shutil.copy(lib / 'glue.wasm', out / 'glue.wasm'); shutil.copy(lib / 'LICENSE', out / 'wasmoon-LICENSE.txt')
    shutil.copy(pkg / 'assets/icon_s.png', out / 'icon.png')
    (out / '.nojekyll').write_text('')
    return out


if __name__ == '__main__':
    out = site(); print(f'{out.relative_to(ROOT)}: {sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 1e6:.1f} MB')
