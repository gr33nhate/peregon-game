"""A player made of code: it presses only what is on the screen and plays the whole game to an end.
  .venv/bin/python tests/bot.py [plan] [seed]    prints the way"""
import functools, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / 'emu'), str(ROOT / 'tools')]
from emu import Emu  # noqa: E402

LUA = b"""
local env, H = ...
local G, P, R, B = env.require('game'), env.require('place'), env.require('raid'), env.require('base')
local N = {}
local function walk(target, hard) -- the next button on the way to stand before a cell
  local W, me = P.m.w, R.me()
  local far, list, n = { [target] = 0 }, { target }, 1
  local best = { [target] = 0 }
  local heap = { { 0, target } }
  while #heap > 0 do
    local at = 1
    for i = 2, #heap do if heap[i][1] < heap[at][1] then at = i end end
    local c, i = table.unpack(table.remove(heap, at))
    if i == me then break end
    if c == best[i] then
      local x, y = P.xy(i)
      for k = 1, 4 do
        local u, v = x + P.DX[k], y + P.DY[k]
        if P.inside(u, v) then
          local q = P.i(u, v)
          local cell, e = P.m.cell[q], P.ent(q)
          local cost
          if cell == 0 or P.st.open[P.K[q]] then
            if not P.block(q) then cost = P.foe(q) and 6 or 1 elseif e and e.prop == 'crate' then cost = 4 end
          elseif cell == 2 then cost = 2
          elseif cell == 3 and hard and not (e and e.act) then cost = 25 end
          if cost and (not best[q] or c + cost < best[q]) then best[q] = c + cost; far[q] = i; heap[#heap + 1] = { c + cost, q } end
        end
      end
    end
  end
  if not best[me] then return 'none' end
  local to, x, y = far[me], P.xy(me)
  local u, v = P.xy(to)
  for k = 1, 4 do if x + P.DX[k] == u and y + P.DY[k] == v then
    local turn = (k - R.p.d) % 4
    if turn == 3 then return 'left' elseif turn > 0 then return 'right' end
    if to == target or P.block(to) then return 'act' end
    return 'up'
  end end
end
function N.go(c, hard) local i = type(c) == 'number' and c or P.letter(c); if not i or (P.m.ent[i].d.when and not P.ent(i)) then return 'gone' end; return walk(i, hard) end
function N.dist(i) local x, y = P.xy(i); return math.max(math.abs(x - R.p.x), math.abs(y - R.p.y)) end
function N.loot(skip) -- the nearest box that has not been searched
  local best, at
  for i, m in pairs(P.m.ent) do
    local e, c = P.ent(i)
    if e and P.seen[i] and not skip[i] and (e.loot or e.item or e.gun or e.text) and not (P.st.used[P.K[i]] and P.st.used[P.K[i]] ~= 0 and e.prop ~= 'crate') and not e.act and not e.npc then local d = N.dist(i); if not best or d < best then best, at = d, i end end
  end
  return at
end
function N.fight() -- what to do about the nearest enemy
  local f, n = R.status()
  if not f or R.peaceful(f) then return end
  local a = R.aim()
  if a and R.accuracy(math.min(5, select(2, R.aim()))) > 0 then return R.trigger() == 'load' and 'load' or R.trigger(), select(2, R.aim()), R.FOES[a.k].man, a.mad end
  if a and R.trigger() == 'load' then return 'load' end
  local x, y = P.xy(f.i); local dx, dy = x - R.p.x, y - R.p.y
  local d = math.max(math.abs(dx), math.abs(dy))
  if (dx == 0 or dy == 0) and (d == 1 or R.trigger() ~= 'hit' and d <= 5) and P.clear(R.me(), f.i, true) then for k = 1, 4 do if (P.DX[k] * dx > 0 or P.DY[k] * dy > 0) and (k - R.p.d) % 4 ~= 0 then return (k - R.p.d) % 4 == 3 and 'left' or 'right' end end end
end
function N.used(c) return P.used(c) and true or false end
function N.gone(c) return P.st.gone[P.K[P.letter(c)]] and true or false end
function N.station() return G.S and G.S.raid and G.S.raid.id end
function N.flag(k) local v = G.S.fl[k]; if v == nil then return false end return v end
function N.has(k, n) return G.has(k, n or 1) end
function N.where() return P.m and R.p and R.p.x .. ',' .. R.p.y end
function N.slot(id) for i, s in ipairs(G.S.hero.bag) do if s[1] == id then return i end end end
function N.best() local b; for _, k in ipairs { 'snub', 'pistol', 'crossbow', 'revolver', 'silenced', 'flare', 'smg', 'double', 'drum', 'pump', 'lever', 'rifle', 'auto' } do local g = G.gun(k); if g and (g[3] > 0 or G.has(G.GUNS[k].ammo, 1)) then b = k end end if b then return b end; for _, k in ipairs { 'axe', 'pickaxe', 'cleaver', 'machete', 'crowbar' } do if G.own(k) then return k end end return 'knife' end
function N.maxhp() return G.maxhp() end
function N.home() local i = R.p and P.letter('A'); return i end
function N.can(k) local c = B.cost(k); return c and B.can(c) and G.S.base.time > 0 end
return N
"""
PAIRS = {b.replace("\\'", "'"): a for p in (ROOT / 'src').glob('*.lua') for a, b in re.findall(r"\{ '((?:[^'\\]|\\.)*)', '((?:[^'\\]|\\.)*)' \}", p.read_text())}
GOOD = ['Я её найду', 'Мама просила', 'Подождём вместе', 'Взяться за тележку', 'Навалиться', 'Взять, оставить', 'Пойдём к нам', 'Идём к нам', 'Отдать печать', 'Заплатить за пропуск', 'с первой волной', 'Выкупить', 'Уговорить Фому', 'Поговорить о книгах', 'Отдать сыворотку', 'Отдать 3 лек', 'починю вам воздух', 'я врач', 'Я врач', 'Койка. Приходите',
        'светящийся мох', 'Зову', 'Вы не знали', 'Приказа может', 'Проверьте меня', 'Попросить Корнева', 'Тот, кого вы', 'Перевязать', 'Рыжий жив', 'Поставить катушку', 'Намотать', 'Поехали', 'Перешагнуть', 'Заменить детали', 'Наладить', '1938', 'Открыть ключом', 'отмычкой', 'плечом', 'Разойдёмся', 'Стрелять', 'плёнку', 'Читать, пока', 'Купить катушку']
CRUEL = ['Бегите вниз', 'Взять бинты', 'Бросьте их', 'Отобрать банку', 'должна за спасение', 'Отдать печать', 'Заплатить за пропуск', 'с первой волной', 'Продать за', 'Я врач', 'силой', 'Шесть недель', 'поддельный', 'Проверьте меня', 'Обыскать его', 'проезд', 'Стрелять'] + GOOD
PLANS = {
    'line': dict(pick=GOOD, ends=['Врачи, военные', 'Дом.', 'Почти ничего'], build=['radio', 'water', 'radio', 'kitchen', 'clinic', 'library'], route=['sklad', 'rechnaya', 'uzlovaya', 'klinika', 'botanika', 'klinika:serum', 'zarechnaya', 'prospekt', 'kazarma', 'arsenal', 'kazarma:orders', 'depo', 'konechnaya']),
    'home': dict(pick=GOOD, ends=['Дом.', 'Почти ничего'], build=['water', 'kitchen', 'library', 'clinic', 'power', 'shop'], route=['sklad', 'rechnaya', 'uzlovaya', 'klinika', 'botanika', 'klinika:serum', 'zarechnaya', 'prospekt', 'depo', 'konechnaya']),
    'cruel': dict(pick=CRUEL, ends=['Почти ничего'], build=['water', 'shop', 'kitchen', 'power'], route=['sklad', 'rechnaya', 'uzlovaya', 'klinika', 'botanika', 'zarechnaya', 'prospekt', 'kazarma', 'arsenal', 'depo', 'konechnaya']),
}
F, U = 'flag', 'used'
# what to do at a station: (letter, is it done)
TASKS = {
    'intro': [('Z', (F, 'tasya')), ('G', (F, 'cart')), ('B', (F, 'hinge')), ('X', None)],
    'sklad': [('V', ('gone', 'V')), ('N', (U, 'N')), ('Z', (F, 'zhuk')), ('Q', (U, 'Q')), ('S', (U, 'S'))],
    'rechnaya': [('Y', (U, 'Y')), ('W', (U, 'W')), ('U', (U, 'U')), ('D', None), ('N', (F, 'anna'))],
    'uzlovaya': [('X', 1), ('V', ('gone', 'V')), ('f', (F, 'pass')), ('R', (F, 'lev'))],
    'klinika': [('J', (F, 'klin_in')), ('Q', (U, 'Q')), ('J', 1), ('R', 1)],
    'botanika': [('M', (F, 'matvey')), ('W', (U, 'W')), ('V', (F, 'moss')), ('M', 1)],
    'kazarma': [('K', (F, 'kaz')), ('Y', 1)],
    'arsenal': [('N', (U, 'N')), ('G', ('gone', 'G')), ('R', ('gone', 'R')), ('B', ('gone', 'B')), ('M', ('gone', 'M')), ('D', None), ('C', (U, 'C'))],
    'zarechnaya': [('W', 1), ('Q', (U, 'Q')), ('S', (U, 'S'))],
    'prospekt': [('C', ('gone', 'C')), ('q', (U, 'q')), ('B', (U, 'B')), ('D', None), ('E', None)],
    'depo': [('N', (U, 'N')), ('X', 1), ('D', (F, 'trolley')), ('S', (U, 'S')), ('W', (U, 'W')), ('D', None)],
    'konechnaya': [('Q', (U, 'Q')), ('V', None)],
    'klinika:serum': [('J', (F, 'pact_med')), ('R', (F, 'rita'))], 'kazarma:orders': [('K', (F, 'pact_mil')), ('Y', (F, 'sych'))],
}


@functools.lru_cache(None)
def words(code):  # what is written on a button -> its Russian text
    f = pathlib.Path(__file__).resolve().parent.parent / 'lang' / f'{code}.tsv'
    if not f.exists(): return PAIRS
    import lang
    said = lang.read(f)[1]; return {said[en].replace(' ', ''): ru for _, en, ru in lang.phrases() if said.get(en)}


class Bot:
    def __init__(self, plan='line', seed=1, loud=False, reload=0, big=False, **kw):
        self.kw, self.reload, self.reloads, self.big = dict(kw, seed=seed), reload, 0, big; self.old = []; self.en = kw.get('locale', 'ru') != 'ru'; self.words = words(kw.get('locale'))
        self.e = Emu(**self.kw); self.plan, self.loud = PLANS[plan], loud
        self.N = self.e.lua.execute(LUA, self.e.H[b'env'], self.e.H); self.log, self.n, self.falls, self.seen = [], 0, 0, set(); self.queue = list(PLANS[plan]['build']); self.stuck = []; self.route = []; self.days = []; self.past = seed % 4
    def ask(self, f, *a): r = self.N[f.encode()](*[x.encode() if isinstance(x, str) else x for x in a]); return r.decode() if isinstance(r, bytes) else r
    def say(self, *a):
        s = ' '.join(map(str, a)); self.log.append(s)
        if self.loud: print(s, flush=True)
    def look(self):  # the zones of the screen, as commands
        self.z = {}
        for c, a, p in self.e.zones(): self.z.setdefault(c, []).append((a, p))
        self.n += 1; self.seen.add(self.name())
        if self.reload and self.n % self.reload == 0 and self.name() in ('raid', 'base'): self.restart()
        return self.z
    def restart(self):  # quit and start again: the same place, the same things
        was = self.name(), self.state(); self.e.do('H.env.on_leave(ctx)'); old = self.e; self.old.append(old)
        self.e = Emu(state=old.saved.decode(), **dict(self.kw, disk=old.disk)); self.N = self.e.lua.execute(LUA, self.e.H[b'env'], self.e.H); n, self.reload = self.reload, 0
        self.look(); self.press('go'); self.reload = n; self.reloads += 1
        assert (self.name(), self.state()) == was, ('after a restart', was, self.name(), self.state())
    def state(self): return self.e.do("""local S = require('game').S; local R, P = require('raid'), require('place'); local s = { S.day, S.hero.hp, S.hero.xf, S.hero.hand, #S.hero.bag, S.base and S.base.food or 0 }
        if S.raid then s[#s + 1] = R.p.x .. ',' .. R.p.y .. ',' .. R.p.d; for _, f in ipairs(P.st.foes) do s[#s + 1] = f.k .. f.i .. ':' .. f.hp end; local n = 0; for _ in pairs(P.seen) do n = n + 1 end; s[#s + 1] = n end
        return table.concat(s, ' ')""")
    def press(self, c, a=None): self.e.press(c, a); return self.look()
    def g(self): return self.e.g()
    def hero(self, k): return self.g()[b'hero'][k.encode()]
    def base(self, k): return self.g()[b'base'][k.encode()]
    def name(self):
        z = self.z
        for k, s in (('mod', 'base'), ('pick', 'talk'), ('up', 'raid'), ('sell', 'trade'), ('buy', 'trade'), ('dawn', 'dead')):
            if k in z: return s
        if 'take' in z and 'auto' not in z and 'put' not in z and 'back' not in z: return 'perk'
        if 'title' in z and 'back' not in z: return 'end'
        if 'skip' in z or ('next' in z and 'back' not in z): return 'next'
        return '?'
    def options(self):  # what is written on the buttons of a talk
        out = {}; ops = self.e.ops(); u = self.e.H[b'env'][b'require'](b'ui')
        for v in u[b'hot'].values():
            if v[5] == b'pick': out[v[6]] = ' '.join(o[6].decode() for o in ops if o[0] == b'text' and v[2] * u[b'tall'] <= o[2] - u[b'oy'] < (v[2] + v[4]) * u[b'tall'])
        return {i: self.russian(t) for i, t in out.items()} if self.en else out
    def russian(self, t):  # the answers are chosen by their Russian text
        if self.words is not PAIRS: t = t.replace(' ', '')
        k = max((k for k in self.words if k in t), key=len, default=None); return self.words[k] if k else t
    def talk(self):
        o = self.options()
        order = [t for t in o.values()]
        if any('Торговать' in t for t in order) and self.ask('flag', 'pass') and not self.said.get('shop') and self.e.do("return require('game').has('token') > 40"): self.said['shop'] = 1; return self.press('pick', 1)
        want = (['Мне надо закончить'] if any(s.startswith(('kazarma', 'arsenal')) for s in self.route) else []) + self.plan['ends'] + self.plan['pick']  # the talk about the end is put off while a pact is missing
        if any('Вентиляция' in t for t in order): want = [['Вентиляция', 'Свет', 'Ворота'][min(2, self.e.do("return require('place').st.lv or 0"))]]
        elif any('Путь 2' in t for t in order): want = [['Путь 2', 'Путь 2', 'Путь 3'][min(2, self.e.do("return require('place').st.lv or 0"))]]
        for w in want:
            for i, t in o.items():
                if w in t and not (w == 'Стрелять' and len(o) > 2 and self.said.get(w, 0) > 3) and self.said.get((w, len(o)), 0) < 6:
                    if w not in ('Вентиляция', 'Свет', 'Ворота'): self.said[(w, len(o))] = self.said.get((w, len(o)), 0) + 1
                    self.say('   >', t); return self.press('pick', i)
        i = next((i for i, t in o.items() if 'Торговать' not in t and ' Отдать 6' not in t), 1)
        if any('Торговать' in t for t in order): i = max(o)
        if len(o) > 1: self.say('   ?', o[i], '|', ' / '.join(order))
        self.press('pick', i)
    def trade(self):  # spare tokens become parts and food
        for id, n in (('parts', 12), ('food', 6), ('elec', 4)):
            for _ in range(n):
                if self.e.do("return require('game').has('token') > 32") and any(a == id.encode() for a, _ in self.z.get('buy', [])): self.press('buy', id)
        self.press('back')
    def flow(self):  # screens that only have to be answered; True when nothing is left
        for _ in range(60):
            k = self.name()
            if k == 'next': self.press('next')
            elif k == 'talk': self.talk()
            elif k == 'perk': self.press('take', self.z['take'][(self.past if len(self.z['take']) == 4 else self.hero('shoot') % 2)][0].decode())
            elif k == 'trade': self.trade()
            else: return k
        raise AssertionError('an endless talk: ' + ' | '.join(self.log[-6:]))
    def heal(self):
        hp = self.hero('hp')
        if hp * 5 > self.ask('maxhp') * 2: return False
        for item in ('medkit', 'bandage', 'food', 'water'):
            i = self.ask('slot', item)
            if i:
                self.press('bag'); self.press('slot', i)
                if 'use' in self.z: self.press('use')
                if self.name() == '?' and 'back' in self.z: self.press('back')
                return True
        return False
    def arm(self):
        w = self.ask('best')
        if self.hero('hand') != w.encode() and 'bag' in self.z:
            self.press('bag'); self.press('slot', 0 if w == 'knife' else self.ask('slot', w))
            if 'hold' in self.z: self.press('hold')
            if self.name() == '?' and 'back' in self.z: self.press('back')
    def fight(self):
        r = self.N[b'fight']()
        if not r: return False
        k, *more = r if isinstance(r, tuple) else (r,); k = k.decode()
        if k in ('left', 'right'):
            self.turns = getattr(self, 'turns', 0) + 1
            if self.turns > 3: self.turns = 0; return False
        else: self.turns = 0
        if more and more[1] and not more[2] and more[0] <= 3 and 'act' in self.z and self.plan['pick'] is GOOD: self.press('act'); self.flow(); return True
        if k == 'fire' and more and more[0] >= 3 and 'aimed' in self.z: k = 'aimed'
        if k == 'hit' and more and more[0] > 1: return False
        if k not in self.z: return False
        self.press(k); return True
    def raid_step(self, target, hard=True):  # one press towards a target; what came of it
        if self.fight() or self.heal(): return 'busy'
        k = self.ask('go', target, hard)
        if k in ('none', 'gone', None): return k or 'none'
        if k not in self.z:
            if k == 'act': return 'off'
            raise AssertionError(f'cannot press {k}')
        self.press(k)
        return k
    def visit(self, target, done, limit=260):
        for q in range(limit):
            if self.flow() != 'raid': return False
            if done and done != 1 and self.ask(*done): return True
            if target != 'A' and self.hero('hp') * 10 <= self.ask('maxhp') * 3 and self.ask('station') != 'intro': self.back = True; return False  # time to go home
            r = self.raid_step(target)
            if r in ('none', 'gone', 'off'): return r == 'gone'
            if r == 'act':
                front = self.e.do("local P, R = require('place'), require('raid'); return R.ahead(1) == (type(a) == 'number' and a or P.letter(a))", target.encode() if isinstance(target, str) else target) if self.name() == 'raid' else True
                k = self.flow()
                if k != 'raid': return False
                if front and done in (None, 1): return True
        self.say('  not reached', target, 'screen', self.name(), 'last', r, 'fight', self.N[b'fight'](), 'at', self.ask('where'), 'hp', self.hero('hp')); return False
    def loot(self, most=40):
        skip = set()
        for _ in range(most):
            if self.flow() != 'raid' or self.e.do("local G = require('game'); return #G.S.hero.bag >= G.room()"): return
            i = self.ask('loot', self.e.lua.table_from({k: True for k in skip}))
            if not i: return
            skip.add(i); self.visit(i, 1, 90)
    def station(self, sid):
        self.say(' station', sid, 'hp', self.hero('hp')); real = sid.split(':')[0]; self.arm()
        self.back = False
        for c, done in TASKS[sid]:
            self.said = {}
            if self.back: self.say('   turns back, hp', self.hero('hp')); break
            if self.flow() != 'raid' or self.ask('station') != real: break
            if done and done != 1 and self.ask(*done): continue
            ok = self.visit(c, done)
            if self.name() == 'raid' and self.ask('station') == real:
                if not ok and not self.back and c in 'QSD': self.loot(12); ok = self.visit(c, done)
                self.say('  ', c, 'done' if ok else 'NOT done', 'hp', self.hero('hp'), 'at', self.ask('where'))
        if self.name() == 'raid' and self.ask('station') == real and not self.back: self.loot()
        for _ in range(5):
            if self.name() != 'raid' or self.ask('station') != real: break
            self.visit('A', None)
        self.said = {}; k = self.flow(); at = self.ask('station')
        if k == 'raid' and at != real: return self.station(at)  # through the far gate
        return k
    def home(self):  # a morning at the base
        b, h = self.g()[b'base'], self.g()[b'hero']
        self.days.append((self.g()[b'day'], b[b'food'], b[b'water'], b[b'parts'], b[b'elec'], b[b'mood'], len(list(b[b'folk'])), h[b'hp'], h[b'force'], h[b'shoot'], h[b'mech'], h[b'talk'])); self.say('day', *self.days[-1])
        mods = {k.decode(): [v[1], v[2]] for k, v in b[b'mods'].items()}
        for k in sorted(mods, key=lambda k: mods[k][1]):
            if 'mod' in self.z and mods[k][0] > 0:
                self.press('mod', k)
                if mods[k][1] < 60 and 'service' in self.z: self.press('service'); self.flow()
                if 'worker' in self.z and not self.e.do("local B = require('base'); return B.worker(a) ~= nil", k.encode()):
                    for _ in range(12):  # hands go round until someone fit has the place
                        w = self.e.do("local B = require('base'); local w = B.worker(a); return w and (B.FOLK[w][2] == a or b) and w or nil", k.encode(), _ > 9)
                        if w: break
                        if self.e.do("local B = require('base'); for _, id in ipairs(B.list()) do local f = B.FOLK[id]; if f[2] == a and not G_ then return true end end return false", k.encode()) is False and _ < 9: break
                        self.press('worker')
                if 'back' in self.z: self.press('back')
        for _ in range(3):  # one thing after another, saving for it
            k = self.queue[0] if self.queue else None
            if k and 'mod' in self.z and self.ask('can', k):
                self.queue.pop(0)
                self.press('mod', k)
                if 'build' in self.z: self.press('build'); self.say('  built', k); self.flow()
                if 'back' in self.z: self.press('back')
        if self.flow() == 'base' and 'mod' in self.z and mods['shop'][0] > 0 and self.hero('hand') != b'knife':
            self.press('mod', 'shop'); 'fix' in self.z and self.press('fix'); 'back' in self.z and self.press('back')
        self.flow()
    def go(self, sid):
        self.press('pack'); self.press('auto'); self.press('back'); self.press('line')
        if not any(a == sid.encode() for a, _ in self.z.get('sel', [])): self.press('back'); return False
        self.press('sel', sid); self.press('depart'); return True
    def play(self, most=45):
        self.look(); self.said = {}
        if self.big: self.press('settings'); self.press('big'); self.press('back')
        self.press('new'); self.press('face', 1); assert self.flow() == 'raid'
        self.station('intro'); route, tries = list(self.plan['route']), 0; self.route, dawn = route, list(route)
        while route:
            k = self.flow()
            if self.g()[b'ending']: break
            if k == 'dead': self.falls += 1; self.say('DEAD, back to the morning'); self.press('dawn'); route[:] = dawn; assert self.falls < 8, 'dies again and again'; self.press('rest'); self.flow(); continue
            assert k == 'base', (k, list(self.z), self.log[-5:]); assert self.g()[b'day'] < most, ('too long', route, self.log[-30:])
            dawn = list(route); self.home()
            if self.g()[b'ending'] or self.flow() != 'base': continue
            if self.hero('hp') * 10 < self.ask('maxhp') * 7 and tries % 4 != 3: self.press('rest'); self.flow(); tries += 1; continue
            sid = route[0]
            if sid == 'depo' and self.plan is PLANS['line'] and self.g()[b'base'][b'mods'][b'radio'][1] < 2:  # the end needs the radio: one more trip for parts
                sid = ['uzlovaya', 'sklad', 'depo', 'kazarma', 'arsenal', 'zarechnaya'][tries % 6]
                if self.go(sid): self.say(' for parts:', sid); self.said = {}; self.arm(); (sid == 'uzlovaya' and self.visit('f', 1)); self.loot(); self.back = False; [self.visit('A', None) for _ in range(4) if self.name() == 'raid']; self.flow()
                tries += 1; continue
            if not self.go(sid.split(':')[0]): self.say('closed:', sid); raise AssertionError(('closed', sid, self.log[-40:]))
            self.station(sid); tries += 1
            done = {'sklad': 'done_sklad', 'rechnaya': 'done_rechnaya', 'uzlovaya': 'pass', 'klinika': 'done_klinika', 'botanika': 'moss', 'klinika:serum': 'pact_med', 'kazarma': 'done_kazarma', 'arsenal': 'done_arsenal', 'kazarma:orders': 'pact_mil', 'zarechnaya': 'done_zarechnaya', 'prospekt': 'been_depo', 'depo': 'done_depo'}.get(sid)
            if self.g()[b'ending']: break
            if sid == 'depo' and not self.ask('flag', 'trolley') and not self.ask('has', 'coil') and 'arsenal' not in route: route[:0] = [s for s in ('kazarma', 'arsenal') if not self.ask('flag', 'done_' + s)]; self.say('the coil is in the Arsenal')
            if done and self.ask('flag', done): route.pop(0); self.say('*', sid, 'finished')
        for _ in range(8):
            if self.name() == 'end': break
            self.press('next')
        assert self.name() == 'end', list(self.z)
        return self.g()[b'ending'].decode()


def run(job):
    plan, seed, *kw = job; b = Bot(plan, seed, **(kw[0] if kw else {})); job = job[:2]
    try: r = b.play()
    except Exception as x: r = f'{type(x).__name__}: {str(x)[:1500]}'
    g = b.g(); return job, r, b.falls, b.n, g[b'day'], b.days, sum((e.problems() for e in b.old + [b.e]), []), max(b.e.costs), max(b.e.draw_costs), b.e.commands, b.log


def many(jobs):
    import multiprocessing as mp
    with mp.Pool(min(8, max(1, mp.cpu_count() - 2))) as pool: return pool.map(run, jobs, 1)


if __name__ == '__main__':
    import collections, time
    t = time.time(); seeds = range(1, 1 + int(sys.argv[1]) if len(sys.argv) > 1 else 3); out = many([(p, s) for p in (sys.argv[2].split(',') if len(sys.argv) > 2 else PLANS) for s in seeds])
    for (p, s), r, falls, n, day, days, bad, a, d, c, log in out:
        print(f'{p} {s}: {r[:300]} | day {day}, presses {n}, deaths {falls}, instructions {a} and {d}, commands {c}'); [print('   !', k, v) for k, v in collections.Counter(bad).most_common(6)]
        (ROOT / f'build/bot_{p}_{s}.log').write_text('\n'.join(log)); print('   food', [q[1] for q in days], 'water', [q[2] for q in days], 'mood', [q[5] for q in days], 'people', days[-1][6] if days else 0, 'skills', days[-1][-3:] if days else 0)
    print(round(time.time() - t), 's')
