"""Checks of the built game in the emulator, side by side:  .venv/bin/python tests/test_game.py
The emulator is not the device: speed, fonts and the screen differ there."""
import collections, concurrent.futures, json, multiprocessing as mp, pathlib, re, sys, time, traceback
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'emu'), str(ROOT / 'tests'), str(ROOT / 'tools')]
from emu import Emu  # noqa: E402
import bot as B, lang  # noqa: E402

BOOKS = [{'id': '1', 'title': 'Мы', 'author': 'Е. Замятин', 'status': 'finished', 'percent': 100}, {'id': '2', 'title': 'Очень длинное название книги, которое никак не помещается в одну строку кнопки', 'author': 'Автор С. Длинным-Именем', 'status': 'reading', 'percent': 42},
         *({'id': str(i), 'title': f'Book {i}', 'author': '', 'status': 'unread', 'percent': 0} for i in range(3, 40))]


def clean(b, r):  # after a played game: no complaints, limits kept
    bad = collections.Counter(sum((e.problems() for e in b.old + [b.e]), [])); assert not bad, bad.most_common(8)
    every = b.old + [b.e]; assert max(max(e.costs or [0]) for e in every) < 450000, 'too long for a callback of one second'
    assert max(e.commands for e in every) <= 700 and all(len(e.saved or b'') <= 16384 for e in every) and all(e.H[b'layers'] <= 4 and e.H[b'font_n'] <= 32 for e in every)
    return r


def play(plan, seed, want=None, **kw):
    b = B.Bot(plan, seed, **kw); r = clean(b, b.play()); assert want is None or r in want, r; return f'{r}, day {b.g()[b"day"]}, presses {b.n}, falls {b.falls}, restarts {b.reloads}, save {max(len(e.saved or b"") for e in b.old + [b.e])}, instructions {max(max(e.costs or [0]) for e in b.old + [b.e])}'


def foreign(plan, seed, code):  # a whole game in another language: every text that is asked for has a translation
    b = B.Bot(plan, seed, locale=code); b.e.do("ctx.lost = {}; require('game').miss = function(s) ctx.lost[s] = true end"); r = clean(b, b.play())
    lost = [k.decode() for k in b.e.H[b'ctx'][b'lost'].keys()]; lost = [k for k in lost if re.search('[A-Za-z]', k)]; assert not lost, lost; return f'{r}, {len(b.e.saved or b"")} bytes'


def longer(plan, seed, **kw):  # a language with words a third longer than English must fit everywhere
    b = B.Bot(plan, seed, locale='en', **kw); b.e.do("local G = require('game'); G.word = function(s) return s:find('^c_') and s or (s:gsub('%f[%w{]%w%w%w%w%w+%f[^%w}]', function(w) return w .. w:sub(-2):lower() end)) end; G.lang = 3"); b.words = {}; b.en = False
    try: b.play()
    except AssertionError as x: assert 'endless' in str(x) or 'no way' in str(x) or b.n > 200, x
    bad = sorted(set(b.e.problems())); assert not bad, (len(bad), bad[:12]); return f'{b.n} presses'


def languages():
    out = []
    for f in sorted((ROOT / 'lang').glob('*.tsv')): n, m, bad = lang.check(f); assert not bad, (f.name, bad[:5]); out.append(f'{f.stem} {n} of {m}')
    return ', '.join(out)


def package():
    pkg = ROOT / 'build/pkg'; man = json.loads((pkg / 'manifest.json').read_text()); sizes = [p.stat().st_size for p in (pkg / 'data').iterdir()]
    assert man['permissions'] == ['reader'] and len(sizes) <= 128 and max(sizes) <= 262144 and max(len(l) for p in (pkg / 'data').iterdir() for l in p.read_bytes().split(b'\n')) <= 65536
    for p in (ROOT / 'src').glob('*.lua'): assert (pkg / p.name).read_bytes() == p.read_bytes(), f'{p.name}: the build is old'
    return f'{len(sizes)} files, {sum(sizes) / 1e6:.1f} MB'


def pictures():  # every picture named in the code is in the package
    e = Emu(); n = e.do("""
      local V, P, G, B = require('view'), require('place'), require('game'), require('base'); G.new(3); B.start(); local miss, n = {}, 0
      local function need(k) n = n + 1; if not V.has(k) then miss[#miss + 1] = k end end
      for _, id in ipairs { 'intro', 'sklad', 'rechnaya', 'uzlovaya', 'klinika', 'botanika', 'kazarma', 'arsenal', 'zarechnaya', 'prospekt', 'depo', 'konechnaya' } do
        for f in pairs(P.faces(id)) do need(f) end
        local m = P.build(id); for _, f in pairs(m.floor) do need('floor:' .. f) end; for _, w in ipairs(m.d.walls) do if id ~= 'depo' or w ~= 'train' then need(w) end end
        for _, x in pairs(m.ent) do if x.d.npc then for f = 1, 5 do need('man_' .. x.d.npc .. f) end; need('face_' .. x.d.npc) elseif x.d.prop then for f = 1, 5 do need(x.d.prop .. f) end end end
      end
      for id in pairs(B.FOLK) do need('face_' .. id) end; for _, g in ipairs(G.ARMS) do need('hand_' .. g) end
      return table.concat(miss, ' ') .. '|' .. n""").decode(); miss, k = n.split('|')
    code = '\n'.join(p.read_text() for p in (ROOT / 'src').glob('*.lua')); index = ''.join(p.read_text() for p in (ROOT / 'build/pkg/data').glob('q*.txt'))
    lost = [c for c in set(re.findall(r"'(c_\w+)'", code)) | {'dog'} if f';{c} ' not in index]; assert not miss and not lost, (miss, lost); return k + ' pictures'


def texts():  # both languages everywhere
    n = 0
    for p in (ROOT / 'src').glob('*.lua'):
        t = p.read_text()
        for a, b in re.findall(r"\{ '((?:[^'\\]|\\.)*)', '((?:[^'\\]|\\.)*)' \}", t):
            if re.search('[а-яА-Я]', a): n += 1; assert b and not re.search('[а-яА-Я]', b), (p.name, a, b); assert set(re.findall(r'\{\w+\}', a)) == set(re.findall(r'\{\w+\}', b)), (p.name, a, b)
        assert not re.search('[−‹›]', t), p.name
    return f'{n} pairs'


def old_save():  # the state of version 0.4 must not break anything
    e = Emu(state=json.dumps({'run': {'x': 1, 'seen': [1, 2]}, 'lang': 7})); assert any(z[0] == 'new' for z in e.zones()); e.press('new'); e.press('face', 1); e.press('take', 'loader'); e.press('skip'); assert not e.problems(); return 'ok'


def screens(**kw):  # every screen of the base and of the menu, forwards and back, in every language and both themes
    b = B.Bot('home', 3, **kw); b.look(); b.said = {}; b.press('new'); b.press('face', 1); b.flow(); n = 0
    def tour(items):
        nonlocal n
        for path in items:
            for k in path: b.press(*k) if isinstance(k, tuple) else b.press(k); n += 1
            for _ in path:
                if 'back' in b.z: b.press('back')
    menu = [['menu', k] for k in ('hero', 'diary', 'settings', 'help')] + [['menu', 'help', 'next', 'next', 'next', 'next', 'next']]
    tour([['map'], ['bag'], *menu]); b.station('intro'); assert b.name() == 'base'
    for lang in range(3):
        tour([['pack', 'bag'], ['line'], ['hero'], ['folk'], *menu, *[[('mod', m)] for m in ('water', 'kitchen', 'power', 'clinic', 'shop', 'library', 'radio')], [('mod', 'library'), 'books']])
        b.press('menu'); b.press('settings'); b.press('langs'); b.press('lang', ('en', 'zh', 'ru')[lang]); b.press('theme', lang % 2 == 0); b.press('back'); b.press('back')
    b.press('menu'); b.press('title'); b.press('go'); assert b.name() == 'base'; bad = [p for p in b.e.problems()]; assert not bad, bad[:6]; return f'{n} screens'


def look_around(**kw):  # the mode for a look around: everything is there, the real story is untouched by it
    b = B.Bot('home', 5, **kw); b.look(); b.said = {}; b.press('new'); b.press('face', 1); b.flow(); b.station('intro'); was = b.state(); e = b.e
    def go(*k): e.press(*k); e.shot()
    for k in ('menu', 'settings', 'dev'): go(k)
    lua = lambda s: e.do("local G, R, P = require('game'), require('raid'), require('place'); " + s)
    assert lua('return G.S.dev and #G.S.hero.bag') >= 14; go('pack'); go('bag')
    for i in range(16): go('slot', i)
    go('slot', next(i for i in range(1, 16) if lua(f'local s = G.S.hero.bag[{i}]; return s and s[1]') == b'pistol')); lua("G.gun('pistol')[2] = 40"); go('hold') if any(z[0] == 'hold' for z in e.zones()) else None
    assert any(z[0] == 'clean' for z in e.zones()), 'a dirty weapon and a rag, but it cannot be cleaned'; go('clean'); assert lua("return G.gun('pistol')[2]") > 40
    go('back'); go('back'); go('menu'); go('dev')
    for k in (('god',), ('god',), ('fill',), ('level', 0), ('level', 3), ('mood', 10), ('mood', 90)): go(*k)
    go('back'); go('back'); n = 0
    for s in ('sklad', 'rechnaya', 'uzlovaya', 'klinika', 'botanika', 'kazarma', 'arsenal', 'zarechnaya', 'prospekt', 'depo', 'konechnaya'):
        go('line'); go('sel', s); go('depart')
        for _ in range(9):
            if any(z[0] == 'skip' for z in e.zones()): go('skip')
            elif any(z[0] == 'pick' for z in e.zones()): go('pick', max(z[1] for z in e.zones() if z[0] == 'pick'))
            else: break
        assert lua('return P.m.id').decode() == s; ammo = lua("return G.has('a9')"); go('menu'); go('dev'); go('plan'); go('back'); go('back'); go('map'); go('back')
        for w in ('pistol', 'double', 'pump', 'rifle', 'knife', ALL[n % 14], ALL[(n + 7) % 14]):
            lua(f"G.S.hero.hand = '{w}'"); hp = lua('return G.S.hero.hp')
            for k in ('right', 'up', 'fire', 'hit', 'load', 'wait'):
                if any(z[0] == k for z in e.zones()): go(k)
                while any(z[0] == 'pick' for z in e.zones()): go('pick', max(z[1] for z in e.zones() if z[0] == 'pick'))
            assert lua('return G.S.hero.hp') == hp, 'hurt'
        assert lua("return G.has('a9')") == ammo; n += 1; go('menu'); go('dev'); go('day'); go('next')
        while any(z[0] in ('pick', 'more', 'take') for z in e.zones()):
            z = [z for z in e.zones() if z[0] in ('pick', 'take')]
            if not z: go('back'); continue
            go(z[-1][0], z[-1][1])
    go('menu'); go('title'); go('devoff'); assert not e.problems(), e.problems()[:5]; go('go'); assert b.state() == was; return f'{n} stations'


def home(**kw):  # the station: any order of building, the walk, what is built is seen there
    b = B.Bot('home', 5, **kw); b.look(); b.said = {}; b.press('settings'); b.press('dev'); e = b.e; go = lambda *k: (e.press(*k), e.shot())
    lua = lambda s: e.do("local G, R, P, B = require('game'), require('raid'), require('place'), require('base'); " + s); has = lambda *k: any(z[0] == k[0] and (len(k) < 2 or z[1] == k[1]) for z in e.zones())
    go('menu'); go('dev'); go('level', 0); go('back'); go('back'); rooms = ('water', 'kitchen', 'power', 'clinic', 'shop', 'library', 'radio')
    for n, k in enumerate(rooms):
        for i in ((3, 1, 2), (2, 3, 1), (1, 2, 3))[n % 3]:
            lua("G.S.base.time = 3; G.S.base.parts = 99; G.S.base.elec = 99"); go('mod', k); go('spot', i); assert not lua(f"return B.has('{k}', {i})"); go('build'); assert lua(f"return B.has('{k}', {i})"), (k, i)
            while not has('back'): go(*next((z[0], z[1]) if z[1] is not None else (z[0],) for z in e.zones()))
            assert not has('build')
            while not has('mod'): go('back')
        assert lua(f"local m = G.S.base.mods['{k}']; return m[1]") == 3
    assert lua("local m = G.S.base.mods.water; m[3] = nil; m[1] = 2; B.picture(); return B.has('water', 1) and B.has('water', 2) and not B.has('water', 3)"), 'an old save'
    now = "local f, w, t = {}, {}, 0; for i, r in pairs(P.m.room) do if P.m.cell[i] == 0 and r == 1 then f[P.m.floor[i]] = true; local d = P.ent(i); if d and d.prop then t = t + (d.prop == 'it_none' and 100 or 1) end end end; for x = 2, 6 do w[#w + 1] = P.face(P.i(x - 1, 0), 1) end; return (f.conc and 'conc' or '') .. (f.wood and 'wood' or '') .. ' ' .. t .. ' ' .. table.concat(w, ' ')"
    keep = lua("local m = G.S.base.mods.radio; m[1], m[3] = 0, 0; B.picture(); return 1"); go('walk'); assert lua(now).decode() == 'conc 300 conc conc conc conc conc', lua(now)
    lua("G.S.base.time = 3; G.S.base.parts = 99; G.S.base.elec = 99; R.p.x, R.p.y, R.p.d = 2, 2, 1"); go('right'); go('left'); go('act'); go('pick', 1)
    while not has('up'): go('pick', max(z[1] for z in e.zones() if z[0] == 'pick'))
    assert lua(now).decode() == 'wood 202 plaster+radio plaster+phone plaster+poster plaster plaster', lua(now)
    lua("local m = G.S.base.mods.radio; m[1], m[2], m[3] = 3, 90, 7; R.p.x, R.p.y, R.p.d = 15, 14, 3"); go('right'); go('left'); go('act')
    was = lua('return G.S.day'); go('walk'); assert lua(now).decode().startswith('wood 6 '), lua(now); lua("G.S.base.mods.kitchen[1], G.S.base.mods.kitchen[3] = 1, 1; require('st_dom').ready()"); seen = set()
    for (c, i, prop) in [(z[0], int(z[1]), z[2]) for z in (q.split(':') for q in lua("local o = {}; for i, x in pairs(P.m.ent) do local d = P.ent(i); if d and (d.room or d.npc) then o[#o + 1] = x.c .. ':' .. i .. ':' .. (d.prop or d.npc) end end return table.concat(o, ' ')").decode().split())]:
        ok = lua(f"for d = 1, 4 do local x, y = P.xy({i}); x, y = x - P.DX[d], y - P.DY[d]; if P.inside(x, y) and not P.block(P.i(x, y)) then R.p.x, R.p.y, R.p.d = x, y, d; return true end end"); assert ok, ('no way to', c); go('right'); go('left'); assert has('act'), c; go('act'); seen.add(prop)
        for _ in range(9):
            if has('up'): break
            go('pick', max(z[1] for z in e.zones() if z[0] == 'pick'))
    assert 'it_none' in seen and len([p for p in seen if p[:3] == 'it_']) == 42 - 4 - 2 + 1, seen  # 21 things and 21 beside them; two are not built in the kitchen and one by the water; the empty place
    far = lua("local far = P.paths(P.i(14, 13), nil, 99); local n = 0; for i, x in pairs(P.m.cell) do if x == 0 and not far[i] and not P.block(i) then n = n + 1 end end return n"); assert far == 0, ('cut off', far)
    lua("R.p.x, R.p.y, R.p.d = 15, 14, 3"); go('right'); go('left'); go('act'); assert has('mod') and lua('return G.S.day') == was and not lua('return G.S.raid'); assert not e.problems(), e.problems()[:5]; return f'{len(seen)} things and people'


def pasts():  # four beginnings: a strong side, a weak one, a way of their own at the first station
    out = []
    for id, strong, weak in (('loader', 'force', 'talk'), ('guard', 'shoot', 'mech'), ('fitter', 'mech', 'force'), ('teacher', 'talk', 'shoot')):
        e = Emu(); e.press('new'); e.press('face', 1); e.shot(); e.press('take', id); lua = lambda s: e.do("local G, R, P = require('game'), require('raid'), require('place'); local h = G.S.hero; " + s)
        assert lua(f"return h.{strong} == 2 and h.{weak} == 0") and lua("local n = 0; for _ in pairs(h.pk) do n = n + 1 end return n") == 1
        assert lua(f"local x = 'x' .. ('{strong}'):sub(1, 1); local a = h[x]; for _ = 1, 4 do G.xp('{strong}', 3) end return h[x] - a") == 18
        assert lua(f"local x = 'x' .. ('{weak}'):sub(1, 1); for _ = 1, 4 do G.xp('{weak}', 1) end return h[x]") == 2; e.press('skip'); e.shot()
        for k in G4: lua(f"h.{k} = 2")
        assert lua(f"return G.chance('{strong}', 2) - G.chance('{weak}', 2)") == 10
        # the gate of the first station: closed without the generator, open for those who know how
        lua(f"for _, k in ipairs(G.SKILLS) do h[k] = 0 end; h.{strong} = 2; require('base').start(); G.S.st = {{}}; G.S.fl = {{}}; R.go('sklad'); G.S.scene = 'raid'; local x, y = P.xy(P.letter('E')); R.p.x, R.p.y, R.p.d = x - 1, y, 2")
        node = lua("local a, f = R.act(); local n = f(); local s = ''; for i, q in ipairs(n.o) do if q.c and q.c() then s = s .. i; q.f() end end return s .. ':' .. tostring((f() or {}).exit ~= nil)").decode(); own = strong in ('force', 'mech')
        assert node == ({'force': '1:true', 'mech': '2:true'}.get(strong, ':false')), (id, node); assert not e.problems(), e.problems()[:4]; out.append(id)
    return ' '.join(out)
G4 = ('force', 'shoot', 'mech', 'talk')


def unrest():  # low morale: a warning, a strike, a warning, a riot; every answer to it; good days calm everyone
    b = B.Bot('home', 5); b.look(); b.said = {}; b.press('settings'); b.press('dev'); e = b.e; lua = lambda s: e.do("local G, B = require('game'), require('base'); local b = G.S.base; " + s)
    calm = "b.food, b.water = 99, 99; for _, f in pairs(b.folk) do f.op = 0 end; b.folk.anna.post = 'water'; b.mood = 5; "
    def day(): lua("G.news = {}; b.mood = 5; b.ev = {}; for id in pairs(B.EVENTS) do b.ev[id] = G.S.day + 1 end; B.day(false)"); return lua("return table.concat(G.news, '|')").decode()
    lua(calm); a = lua("return B.output('water') * 100"); one = day(); assert 'на пределе' in one and lua("return B.worker('water') ~= nil and B.event() == nil"), one
    two = day(); assert 'бросили работу' in two and lua("return B.worker('water') == nil and B.idle('anna')"), two; lua("b.folk.anna.op = 60"); assert lua("return B.worker('water') == 'anna'"), 'the devoted work'; lua("b.folk.anna.op = 0")
    three = day(); assert 'будет бунт' in three and lua("return B.event() == nil or b.riot > G.S.day"), three; day(); keep = lua("return require('game').S.base.riot"); assert keep and lua("return G.S.day >= b.riot")
    for i in range(1, 5):  # the riot is drawn and answered on the screen
        lua(f"b.low, b.riot, b.food, b.water, b.mood, G.S.hero.hp = 3, G.S.day + 1, 60, 60, 5, 12; G.news = {{}}; for id in pairs(B.EVENTS) do b.ev[id] = G.S.day + 1 end; B.picture()"); e.press('rest'); e.shot(); e.press('next'); e.shot(); assert any(z[0] == 'pick' for z in e.zones()), i
        was = lua("return b.food"); e.press('pick', i); e.shot(); assert lua("return b.mood") > 5 and lua("return b.riot == nil and b.low == nil"), i
        while not any(z[0] == 'rest' for z in e.zones()): e.press(*[(z[0],) if z[1] is None else (z[0], z[1]) for z in e.zones()][-1])
    lua("b.low, b.mood = 2, 90; G.news = {}; B.day(true)"); assert lua("return b.low == nil"); assert not e.problems(), e.problems()[:4]; return 'warning, strike, warning, riot, peace'


ALL = ('axe', 'machete', 'crowbar', 'cleaver', 'pickaxe', 'revolver', 'snub', 'flare', 'silenced', 'smg', 'drum', 'lever', 'auto', 'crossbow')  # swung, then shot
def lessons():  # the weapon of a kill decides what grows; no scale of nerves is left; what replaced it works
    b = B.Bot('home', 5); b.look(); b.said = {}; b.press('settings'); b.press('dev'); e = b.e; lua = lambda s: e.do("local G, R, P = require('game'), require('raid'), require('place'); local h = G.S.hero; " + s)
    lua("h.pk = {}; R.go('sklad'); G.S.scene = 'raid'; G.S.fl.god = false"); out = {}
    for arm, want in (('knife', 'force'), ('pistol', 'shoot'), ('double', 'shoot'), ('pump', 'shoot'), ('rifle', 'shoot')) + tuple((k, 'force' if k in ALL[:5] else 'shoot') for k in ALL):
        xf, xs, left, got = lua("for _, k in ipairs(G.SKILLS) do h[k] = 0 end; h.xf, h.xs, h.xm, h.xt, h.due = 0, 0, 0, 0, nil; local arm = '" + arm + """'; h.hand = arm
          local f = P.st.foes[1]; local function free(i) return P.m.cell[i] == 0 and not P.block(i) and (P.foe(i) == nil or P.foe(i) == f) end
          for d = 1, 4 do for i in pairs(P.m.cell) do local x, y = P.xy(i); local a, b = x + P.DX[d], y + P.DY[d]
            if P.inside(a, b) and free(i) and free(P.i(a, b)) then
              f.k, f.hp = 'raider', 1
              for _ = 1, 40 do if f.hp > 0 then
                f.i, f.hp, f.al, f.am, h.hp, R.p.x, R.p.y, R.p.d = P.i(a, b), 1, 9, nil, 12, x, y, d
                local g = G.gun(arm); if g then g[2], g[3] = 100, G.GUNS[arm].mag end
                R.play(R.trigger())
              end end
              return h.xf .. ' ' .. h.xs .. ' ' .. f.hp .. ' ' .. (G.got and G.got[1] or '-') end end end""").decode().split()
        assert left == '0' and got == want, (arm, xf, xs, left, got); assert (int(xf) >= 6 and xs == '0') if want == 'force' else (int(xs) >= 6 and xf == '0'), (arm, xf, xs); out[arm] = max(int(xf), int(xs))
    assert lua("h.force = 0; local a = G.maxhp(); h.force = 6; return G.maxhp() - a") == 3
    assert lua("G.S.fl.fresh = nil; h.bag = {}; h.talk = 2; local a = G.chance('talk', 2); G.give('tea', 1); G.use('tea'); return G.chance('talk', 2) - a") == 10
    assert lua("h.force = nil; h.xf = nil; h.nerve = 40; G.bind(G.S); return h.force == 0 and h.xf == 0 and h.nerve == nil"), 'an old save'
    code = '\n'.join(p.read_text() for p in (ROOT / 'src').glob('*.lua')); assert not re.search(r'[Нн]ерв|[Nn]erves', code); return ', '.join(f'{k} +{v}' for k, v in out.items())


def reading():  # a book opens and the game is where it was
    b = B.Bot('home', 4, books=BOOKS); b.look(); b.said = {}; b.press('new'); b.press('face', 1); b.flow(); b.station('intro'); b.press('mod', 'library'); b.press('books'); b.press('open', 2); assert b.e.H[b'opened'] == b'2'
    b.e.do('H.env.on_leave(ctx)'); assert json.loads(b.e.saved)['g']['scene'] == 'base'; assert not b.e.problems(), b.e.problems()[:4]; return 'ok'


def death():  # the end of a hero nobody comes for, and the way back to the morning
    b = B.Bot('cruel', 2); b.look(); b.said = {}; b.press('new'); b.press('face', 1); b.flow(); b.station('intro'); was = b.state(); b.press('line'); b.press('sel', 'sklad'); b.press('depart'); b.e.do("local G = require('game'); G.S.base.mood = 0; for _, f in pairs(G.S.base.folk) do f.op = -100 end; G.S.hero.hp = 1; G.S.fl.fellonce = true")
    b.e.do("local R = require('raid'); local f = R.play; R.play = function(k) local ev = f(k); ev.dead = true; require('game').S.hero.hp = 0; R.play = f; return ev end"); b.press('up')
    k = b.name(); assert k in ('dead', 'next'), k
    if k == 'dead': b.press('dawn'); assert b.name() == 'base' and b.state() == was, (was, b.state())
    return k


def choices():  # the language and the theme are kept at once, even if the reader is switched off without a word
    e = Emu(); e.press('langs'); e.press('lang', 'zh'); e.press('light'); d = json.loads(e.saved); assert d['lang'] == 'zh' and d['opts']['light'] is True, d
    e = Emu(state=json.dumps(d), locale='en'); assert e.do("return require('game').lang == 3 and require('ui').light"); e.shot()
    for old, new in ((1, 1), (2, 2), (7, 2), ('xx', 2)): e = Emu(state=json.dumps({'lang': old}), locale='en'); assert e.do("return require('game').lang") == new, (old, new)
    return 'ok'


def cheap_steps():  # 0.14 - 0.16 read 110 - 150 KB from the card at every step and were slow on the reader: the pictures of one view did not fit in the memory kept for them
    import emu as E; got = [0, 0]; old = E.Py.line
    def line(self, n, at): r = old(self, n, at); got[0] += 1; got[1] += len(r or b''); return r
    E.Py.line = line; out = []
    try:
        for s in ('sklad', 'klinika', 'prospekt', 'konechnaya'):
            e = Emu(books=False); has = lambda k: any(z[0] == k for z in e.zones())
            def clear():
                while True:
                    k = next((k for k in ('skip', 'pick', 'next') if has(k)), None)
                    if not k: return
                    e.press(k)
            for k in (('settings',), ('dev',), ('line',), ('sel', s), ('depart',)): e.press(*k)
            clear(); n = 0; got[:] = 0, 0
            for k in ('up', 'up', 'left', 'up', 'right', 'up', 'right', 'up', 'down', 'left') * 5:
                if has(k): e.press(k); n += 1; clear()
            out.append((got[0] / n, got[1] / n / 1024)); assert n > 30 and out[-1][0] < 7 and out[-1][1] < 10, (s, n, out[-1]); assert not e.problems()
    finally: E.Py.line = old
    return ', '.join(f'{a:.1f} reads {b:.1f} KB' for a, b in out)


def keys():  # the two buttons on the sides turn, Home opens the menu
    e = Emu(); e.press('langs'); e.press('lang', 'en'); e.shot(); e.press('light'); e.press('langs'); e.press('lang', 'zh'); e.shot(); e.press('langs'); e.press('lang', 'ru'); e.press('light'); e.press('new'); e.press('face', 1); e.press('take', 'guard'); e.press('skip'); d = lambda: e.do("return require('raid').p.d"); a = d(); e.key('up'); b = d(); e.key('down'); assert b == (a + 2) % 4 + 1 and d() == a, (a, b, d()); assert not e.problems(), e.problems()[:4]; e.key('back'); assert any(z[0] == 'quit' for z in e.zones()); e.key('back'); assert any(z[0] == 'up' for z in e.zones()); return 'ok'


TESTS = [('package', package), ('pictures', pictures), ('texts', texts), ('languages', languages), ('old save', old_save), ('cheap steps', cheap_steps), ('screens', screens), ('screens large', screens, dict(big=True)), ('books', reading), ('lessons', lessons), ('pasts', pasts), ('unrest', unrest), ('look around', look_around), ('base walk', home), ('base walk en', home, dict(locale='en')), ('look around en', look_around, dict(locale='en')), ('death', death), ('keys', keys), ('choices', choices),
         *[(f'line {s}', play, dict(plan='line', seed=s)) for s in (2, 3, 6)], *[(f'home {s}', play, dict(plan='home', seed=s)) for s in (2, 7, 8)], *[(f'cruel {s}', play, dict(plan='cruel', seed=s, want=['quiet'])) for s in (1, 2, 3)],
         ('english', play, dict(plan='line', seed=2, locale='en')), ('english home', play, dict(plan='home', seed=7, locale='en')), ('chinese', foreign, dict(plan='line', seed=5, code='zh')), ('chinese home', foreign, dict(plan='home', seed=9, code='zh')), ('longer words', longer, dict(plan='line', seed=2)), ('chinese little memory', play, dict(plan='line', seed=2, locale='zh', heap=1800000)), ('light', play, dict(plan='cruel', seed=4, state=json.dumps({'opts': {'books': True, 'big': False, 'fx': True, 'light': True}}))),
         ('keys only', play, dict(plan='line', seed=4, touch=False)), ('keys only home', play, dict(plan='home', seed=5, touch=False, locale='en')), ('screens by keys', screens, dict(touch=False)), *[(f'{p} on {m}', play, dict(plan=p, seed=s, model=m, locale=l)) for p, s, m, l in (('line', 9, 'x6', 'ru'), ('home', 10, 'x45', 'en'), ('cruel', 4, 'x4_neo', 'ru'), ('line', 12, 'x4_neo', 'zh'), ('home', 13, 'x6', 'zh'), ('line', 14, 'x45', 'ru'))],
         *[(f'screens {m}', screens, dict(model=m)) for m in ('x4_neo', 'x45', 'x6')], *[(f'large text {m}', play, dict(plan='line', seed=7, big=True, model=m)) for m in ('x4_neo', 'x45')], *[(f'longer words {m}', longer, dict(plan='line', seed=2, model=m)) for m in ('x4_neo', 'x45', 'x6')], ('look around x4_neo', look_around, dict(model='x4_neo')), ('base walk x4_neo', home, dict(model='x4_neo')),
         ('restarts', play, dict(plan='line', seed=3, reload=41)), ('restarts cruel', play, dict(plan='cruel', seed=2, reload=53)),
         ('no library', play, dict(plan='home', seed=2, books=False)), ('own books', play, dict(plan='line', seed=6, books=BOOKS)), ('large text', play, dict(plan='line', seed=7, big=True)), ('wide font', play, dict(plan='home', seed=8, wide=1.06)),
         ('little memory', play, dict(plan='line', seed=2, heap=1700000)), ('much memory', play, dict(plan='cruel', seed=1, heap=4 << 20))]


def one(i):
    n, f, *kw = TESTS[i]; t = time.time()
    try: return n, True, f(**(kw[0] if kw else {})), time.time() - t
    except BaseException as x: return n, False, (str(x)[:1200] or type(x).__name__) + ' @ ' + traceback.format_exc().strip().split('\n')[-3 if isinstance(x, AssertionError) else -5][:160], time.time() - t


if __name__ == '__main__':
    t = time.time()
    with concurrent.futures.ProcessPoolExecutor(min(8, max(1, mp.cpu_count() - 2))) as pool: jobs = [pool.submit(one, i) for i in range(len(TESTS))]
    out = [j.result() if not j.exception() else (TESTS[i][0], False, 'the process died: ' + repr(j.exception())[:200], 0.) for i, j in enumerate(jobs)]  # out of memory kills the whole process
    for n, ok, s, d in out: print('ok  ' if ok else 'FAIL', f'{n}: {s} ({d:.1f} s)')
    ends = {s.split(',')[0] for n, ok, s, _ in out if ok and n.split()[0] in ('line', 'home', 'cruel')}; print('endings reached:', ', '.join(sorted(ends)))
    print(f'{sum(o[1] for o in out)} of {len(out)} passed, {time.time() - t:.0f} s'); sys.exit(0 if all(o[1] for o in out) and ends == {'line', 'home', 'quiet'} else 1)
