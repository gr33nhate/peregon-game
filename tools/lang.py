"""Translations. Russian and English stand in the code side by side; every other language is a file lang/<code>.tsv.

  .venv/bin/python tools/lang.py                      what is missing or wrong in every language
  .venv/bin/python tools/lang.py de Deutsch "Äß0"     start a new language, or bring an old file up to date with the code

The code is one of the reader: zh zh-TW ja ko tr de fr es it pt nl pl cs hu vi ms id th el bo sv (docs/xtapp-docs.en.md, section 8).
The last argument is a few letters of the language: the reader looks for a font that has them.
A line is "English<TAB>translation". {names} in braces stay as they are, \\n is a new line. An empty translation is shown in English."""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CODES = 'zh zh-TW en ja ko tr de fr es it pt nl ru pl cs hu vi ms id th el bo sv ar'.split()
Q = r"'((?:[^'\\\n]|\\.)*)'"
PAIR = re.compile(r"\{\s*" + Q + r"\s*,\s*" + Q + r"\s*[,}]")
ORDER = ['index', 'ui', 'signs', 'game', 'base', 'story', 'raid', 'kit', 'surface']


def phrases():  # [(file, English, Russian)] in the order of the code, every English text once
    seen, out = set(), []
    files = sorted((ROOT / 'src').glob('*.lua'), key=lambda f: (ORDER.index(f.stem) if f.stem in ORDER else 99, f.stem))
    for f in files:
        for m in PAIR.finditer(f.read_text()):
            ru, en = (t.replace("\\'", "'") for t in m.groups())
            if en not in seen and (re.search('[А-Яа-яЁё{]', ru) or en.startswith('c_')): seen.add(en); out.append((f.stem, en, ru))
    return out


def read(path):
    head, words = {}, {}
    for l in path.read_text(encoding='utf-8-sig').splitlines():
        m = re.match(r'# (language|sample|title): (.+)', l)
        if m: head[m[1]] = m[2]
        elif '\t' in l and l[0] != '#': k, v = l.split('\t', 1); words[k] = v
    return head, words


def write(path, head, words):
    out = [f'# {k}: {v}' for k, v in head.items()]
    out += ['# "English<TAB>translation". Keep {names} in braces; \\n is a new line. How to add a language: tools/lang.py', '']
    last = None
    for f, en, ru in phrases():
        if f != last: out += ([''] if last else []) + [f'# ---- {f}']; last = f
        out.append(f'{en}\t{words.get(en, "")}')
    path.write_text('\n'.join(out) + '\n')


def check(path):  # -> (translated, all, errors)
    head, words = read(path); bad = []; all_ = phrases(); keys = {en for _, en, _ in all_}
    if path.stem not in CODES or path.stem in ('ru', 'en', 'ar'): bad.append('the reader has no such language: ' + path.stem)
    if 'language' not in head or 'sample' not in head: bad.append('no "# language:" or "# sample:" at the top')
    for en, t in words.items():
        if en not in keys: bad.append('not in the game any more: ' + en[:60]); continue
        if t and set(re.findall(r'\{\w+\}', en)) != set(re.findall(r'\{\w+\}', t)): bad.append('the {names} differ: ' + en[:60])
        if '\t' in t: bad.append('a tab in the translation: ' + en[:60])
    return sum(bool(words.get(k)) for k in keys), len(keys), bad


def packed(path):  # data/t_<code>.txt
    bins, seen = [''] * 64, {}
    for en, t in read(path)[1].items():
        if not t: continue
        h = 0
        for c in en.replace('\\n', '\n').encode(): h = h * 31 + c & 0xFFFFFF
        assert h not in seen, ('two texts with one sum, change a letter in one', en, seen[h]); seen[h] = en
        bins[h % 64] += f'\t{h:06x}{t}'
    b = ('\n'.join(bins) + '\n').encode(); assert max(map(len, b.split(b'\n'))) < 65000 and len(b) <= 256 * 1024
    return b


def languages():  # -> langs.lua, {file: bytes}, {code: the name of the game}
    rows, files, names = ["{ 'ru', 'Русский', 'Жя0' }", "{ 'en', 'English', 'Жя0' }"], {}, {}
    for f in sorted((ROOT / 'lang').glob('*.tsv')):
        head = read(f)[0]; n = f't_{f.stem}.txt'; files[n] = packed(f); names[f.stem] = head.get('title', 'Last Station')
        rows.append(f"{{ '{f.stem}', '{head['language']}', '{head['sample']}', '{n}' }}")
    return '-- Made by tools/build.py from lang/*.tsv: code, name, letters a font must have, file.\nreturn { ' + ', '.join(rows) + ' }\n', files, names


if __name__ == '__main__':
    if len(sys.argv) > 2:
        p = ROOT / 'lang' / f'{sys.argv[1]}.tsv'; head, words = read(p) if p.exists() else ({}, {})
        head.update(language=sys.argv[2], **({'sample': sys.argv[3]} if len(sys.argv) > 3 else {})); head.setdefault('sample', sys.argv[2]); head.setdefault('title', 'Last Station')
        write(p, head, words); print(p.relative_to(ROOT), 'is written')
    for f in sorted((ROOT / 'lang').glob('*.tsv')):
        n, m, bad = check(f); print(f'{f.name}: {n} of {m} texts are translated', *bad, sep='\n  ')
