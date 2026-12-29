-- The home station: places with a level and a condition, people with a trade, a trait and a memory, the passing of a day,
-- and events. An event is a rule with a weight that is counted from the state of the base and of the hero.
local G = require('game')
local B = {}
local floor, min, max = math.floor, math.min, math.max
local clamp = G.clamp
local function base() return G.S.base end

B.MODS = { 'water', 'kitchen', 'power', 'clinic', 'shop', 'library', 'radio' }
B.MOD = {
  water = { { 'Фильтр', 'Filter' }, { 'Чистая вода каждый день', 'Clean water every day' } },
  kitchen = { { 'Кухня', 'Kitchen' }, { 'Еды уходит меньше, растут грибы', 'Less food is spent, mushrooms grow' } },
  power = { { 'Генератор', 'Generator' }, { 'Без него лазарет, мастерская и радио стоят', 'The clinic, workshop and radio need it' } },
  clinic = { { 'Лазарет', 'Clinic' }, { 'Лечит людей и тебя, запас здоровья больше', 'Heals people and you, more health' } },
  shop = { { 'Мастерская', 'Workshop' }, { 'Ремонт оружия до большего предела, патроны', 'Better weapon repairs, cartridges' } },
  library = { { 'Библиотека', 'Library' }, { 'Настроение и опыт по вечерам', 'Morale and evening experience' } },
  radio = { { 'Радиоузел', 'Radio room' }, { 'Вести со станций, голоса линии по вечерам', 'News of the stations, voices of the line at night' } },
}
B.COST = { { parts = 6, elec = 1 }, { parts = 11, elec = 2 }, { parts = 18, elec = 5 } }
-- name, trade, how good at it, trait
B.FOLK = {
  gleb = { { 'Глеб Петрович', 'Gleb Petrovich' }, 'library', 2, 'kind', { 'библиотекарь, староста', 'librarian, the elder' } }, tasya = { { 'Тася', 'Tasya' }, nil, 0, 'child', { 'десять лет', 'ten years old' } },
  mark = { { 'Марк', 'Mark' }, 'shop', 2, 'hot', { 'слесарь, вспыльчив', 'fitter, hot-tempered' } }, rita = { { 'Рита', 'Rita' }, 'clinic', 3, 'strict', { 'фельдшер, строгая', 'medic, strict' } },
  sych = { { 'Сычёв', 'Sychov' }, 'shop', 2, 'hard', { 'солдат, молчун', 'soldier, silent' } }, anna = { { 'Анна', 'Anna' }, 'water', 3, 'honest', { 'инженер, прямая', 'engineer, plain-spoken' } },
  lev = { { 'Лёва', 'Lyova' }, 'kitchen', 3, 'weak', { 'повар, любит поесть', 'cook, loves to eat' } }, zhuk = { { 'Жук', 'Beetle' }, 'radio', 2, 'thief', { 'курьер, ловкие руки', 'courier, light-fingered' } },
  matvey = { { 'Матвей', 'Matvey' }, 'kitchen', 2, 'stubborn', { 'садовник, упрямый', 'gardener, stubborn' } }, vera = { { 'Вера', 'Vera' }, 'radio', 3, 'kind', { 'дежурная, Голос', 'station keeper, the Voice' } },
}
-- what can be built: three things in every room, in any order; the level of a room is how many of them stand there
B.ITEM = {
  water = { { { 'Фильтр', 'Filter' }, { 'Чистит воду из дренажа', 'Cleans the drain water' } }, { { 'Бак', 'Water tank' }, { 'Нехватка воды злит людей вдвое меньше', 'Lack of water angers people half as much' } }, { { 'Душ', 'Shower' }, { 'Люди болеют реже', 'People fall ill less often' } } },
  kitchen = { { { 'Плита', 'Stove' }, { 'Горячее: еды уходит меньше', 'Hot meals: less food is spent' } }, { { 'Кладовая', 'Pantry' }, { 'Крысы и воры берут меньше', 'Rats and thieves take less' } }, { { 'Грибные грядки', 'Mushroom beds' }, { 'Ещё одна порция еды каждый день', 'One more portion of food every day' } } },
  power = { { { 'Генератор', 'Generator' }, { 'Ток для лазарета, мастерской и радио', 'Current for the clinic, workshop and radio' } }, { { 'Аккумуляторы', 'Batteries' }, { 'Все комнаты изнашиваются медленнее', 'Every room wears out more slowly' } }, { { 'Щит освещения', 'Lighting board' }, { 'Светло по вечерам: настроение растёт', 'Light in the evenings: morale grows' } } },
  clinic = { { { 'Койка', 'Bed' }, { 'За ночь заживает больше ран', 'More wounds heal overnight' } }, { { 'Аптечный шкаф', 'Medicine cabinet' }, { 'Лекарство раз в три дня', 'Medicine every third day' } }, { { 'Операционная', 'Operating table' }, { 'Если упадёшь в тоннеле, шансов больше', 'A better chance if you fall in a tunnel' } } },
  shop = { { { 'Верстак', 'Workbench' }, { 'Оружие чинится лучше', 'Weapons are repaired better' } }, { { 'Станок', 'Lathe' }, { 'Любая постройка дешевле', 'Everything you build is cheaper' } }, { { 'Пресс', 'Cartridge press' }, { 'Два патрона для ружья каждый день', 'Two shotgun shells every day' } } },
  library = { { { 'Полки', 'Bookshelves' }, { 'Есть что почитать вслух', 'There is something to read aloud' } }, { { 'Стол для чтения', 'Reading table' }, { 'Каждый вечер немного опыта в словах', 'A little experience in words every evening' } }, { { 'Кресло и лампа', 'Armchair and lamp' }, { 'Опыт каждый вечер в самом слабом умении', 'Evening experience in your weakest skill' } } },
  radio = { { { 'Приёмник', 'Receiver' }, { 'Ловит голоса линии по вечерам', 'Catches voices of the line in the evenings' } }, { { 'Передатчик', 'Transmitter' }, { 'Торговцы заходят чаще', 'Traders call more often' } }, { { 'Карта тоннелей', 'Map of the tunnels' }, { 'План новой станции известен заранее', 'The plan of a new station is known beforehand' } } },
}
function B.mask(m) return m[3] or (1 << m[1]) - 1 end
function B.has(mod, i) return B.mask(base().mods[mod]) & (1 << i - 1) ~= 0 end
function B.next(mod) for i = 1, 3 do if not B.has(mod, i) then return i end end end
function B.name(id) return B.FOLK[id][1] end
function B.start()
  local b = base()
  b.mods = { water = { 1, 70 }, kitchen = { 1, 80 }, power = { 1, 60 }, clinic = { 0, 0 }, shop = { 0, 0 }, library = { 1, 90 }, radio = { 0, 0 } }
  b.folk = {}; b.pop = 4; b.time = 3; b.ev = {}
  for _, k in ipairs { 'gleb', 'tasya', 'mark' } do B.join(k, true) end
  b.folk.gleb.post = 'library'; b.folk.mark.post = 'power'
end
function B.join(id, quiet)
  local b = base()
  if b.folk[id] then return end
  b.folk[id] = { op = id == 'gleb' and 30 or 10, day = G.S.day }
  if not quiet then G.say({ '{n} теперь живёт на базе', '{n} now lives at the base' }, { n = B.name(id) }); G.diary('join:' .. id); G.count('joined') end
end
function B.here(id) return base().folk[id] ~= nil end
function B.list() local t = {}; for _, k in ipairs { 'gleb', 'tasya', 'mark', 'anna', 'rita', 'lev', 'zhuk', 'sych', 'matvey', 'vera' } do if base().folk[k] then t[#t + 1] = k end end return t end
function B.op(id, d) local f = base().folk[id]; if f then f.op = clamp(f.op + d, -100, 100) end end
function B.mood(d) local b = base(); if d < 0 and G.perk('heart') then d = -(-d // 2) end; b.mood = clamp(b.mood + d, 0, 100) end
function B.lose(id, how) base().folk[id] = nil; G.count(how == 'dead' and 'dead' or 'left'); G.diary((how == 'dead' and 'dead:' or 'left:') .. id) end
function B.mouths() local b = base(); return #B.list() + b.pop + 1 end

function B.idle(id) local f = base().folk[id]; return (base().low or 0) >= 2 and f.post ~= nil and f.op < 35 and B.FOLK[id][4] ~= 'child' end -- on strike; those who are devoted go on
function B.worker(mod) for _, k in ipairs(B.list()) do if base().folk[k].post == mod and not base().folk[k].sick and not B.idle(k) then return k end end end
local NEED_POWER = { clinic = true, shop = true, radio = true }
function B.output(mod) -- how well a place works: 0 .. about 5
  local m = base().mods[mod]
  if m[1] == 0 then return 0 end
  local w, k = B.worker(mod), .6
  if w then local f = B.FOLK[w]; k = f[2] == mod and .8 + .2 * f[3] or .8; k = k + base().folk[w].op / 400 end
  local e = (m[1] + (w and G.perk('leader') and 1 or 0)) * m[2] / 100 * k * (.75 + base().mood / 200)
  if NEED_POWER[mod] then e = e * min(1, .15 + B.output('power')) end
  return e
end
function B.limit() return min(95, 55 + floor(B.output('shop') * 8) + 5 * G.lvl('mech') + (B.has('shop', 1) and 3 or 0)) end -- to what condition a weapon can be brought
function B.cost(mod) -- the next level
  local c = B.COST[base().mods[mod][1] + 1]
  if not c then return end
  local k = (100 - 5 * G.lvl('mech')) * (G.perk('gold') and 67 or 100) // 100 * (B.has('shop', 2) and 90 or 100) // 100
  return { parts = max(1, c.parts * k // 100), elec = max(1, c.elec * k // 100) }
end
function B.can(c) for k, n in pairs(c) do if G.stock(k) < n then return false end end return true end
function B.pay(c) for k, n in pairs(c) do G.put(k, -n) end end
function B.build(mod, i)
  local c, b = B.cost(mod), base()
  i = i or B.next(mod)
  if not c or not i or B.has(mod, i) or b.time < 1 or not B.can(c) then return end
  B.pay(c); b.time = b.time - 1
  local m = b.mods[mod]; m[3] = B.mask(m) | 1 << i - 1; m[1] = m[1] + 1; m[2] = max(m[2], 80); G.xp('mech', 4); B.mood(4); G.count('built'); G.diary('built:' .. mod)
  G.say({ 'Построено: {n}', 'Built: {n}' }, { n = B.ITEM[mod][i][1] })
  return true
end
function B.service(mod)
  local b = base()
  local m = b.mods[mod]
  if b.time < 1 or b.parts < 1 or m[1] == 0 or m[2] >= 95 then return end
  b.time, b.parts = b.time - 1, b.parts - 1
  m[2] = min(100, m[2] + 25 + 6 * G.lvl('mech')); G.xp('mech', 2); G.count('served')
  G.say({ '{n}: состояние {k}', '{n}: condition {k}' }, { n = B.MOD[mod][1], k = m[2] })
  return true
end
function B.repair(id) -- a weapon on the bench; the gun lies in the backpack
  local g = G.gun(id)
  local lim = B.limit()
  if not g or g[2] >= lim or base().parts < 2 then return end
  base().parts = base().parts - 2
  g[2] = min(lim, floor(g[2]) + 14 + 5 * G.lvl('mech')); G.xp('mech', 2); G.count('fixed')
  G.say({ '{n}: {c}', '{n}: {c}' }, { n = G.name(id), c = G.condition(g[2]) })
  return true
end

-- ---- a day goes by ----
function B.day(rest)
  local S, b = G.S, base()
  local news = {}
  local function add(k, n) if n ~= 0 then G.put(k, n); news[k] = (news[k] or 0) + n end end
  S.day = S.day + 1
  b.time = 3
  local n = B.mouths()
  local w = floor(B.output('water') * 3.4 + .5)
  local save = min(.45, B.output('kitchen') * .12)
  local eat, drink = max(1, floor(n * .36 * (1 - save) + .5)), max(1, floor(n * .36 + .5))
  add('water', w); add('food', floor(B.output('kitchen') * 1.7 + .3))
  local hungry, dry = max(0, eat - b.food), max(0, drink - b.water)
  add('food', -min(eat, b.food)); add('water', -min(drink, b.water))
  if B.output('shop') > .5 then G.put('a9', floor(B.output('shop') * 3)); if B.here('sych') then G.put('a12', 2) end end
  if S.fl.garden then add('food', 2) end
  if B.has('kitchen', 3) and b.mods.kitchen[2] > 20 then add('food', 1) end
  if B.has('shop', 3) and B.output('power') > .3 then G.put('a12', 2) end
  if B.has('clinic', 2) and S.day % 3 == 0 then add('meds', 1) end
  if B.has('library', 2) then G.xp('talk', 1) end
  -- those without a place walk the near tunnels and bring what can be unscrewed: a base can always be repaired, slowly
  local free = 0; for _, k in ipairs(B.list()) do local f = b.folk[k]; if not f.post and not f.sick and B.FOLK[k][4] ~= 'child' then free = free + 1 end end
  if (b.low or 0) < 2 then add('parts', min(2, (free + 1) // 2) + (S.day % 2 == 0 and 1 or 0)); if S.day % 4 == 0 then add('elec', 1) end end
  if S.fl.pact_med then add('meds', 1) end
  if S.fl.pact_mil then G.put('a7', 1) end
  -- what people feel: every reason is counted, none is hidden
  local d = floor(B.output('library') * 2.5) + (b.food > n * 2 and 2 or 0) + (S.fl.dogpal and 1 or 0) + (B.output('power') > .5 and 1 or -4) + (B.has('power', 3) and 1 or 0) - 3 * hungry - (B.has('water', 2) and 2 or 4) * dry + (b.mood > 65 and -3 or b.mood < 35 and 1 or -1)
  B.mood(d); news.mood = d
  if hungry > 0 then G.say({ 'Не хватило еды: {n}', 'Short of food: {n}' }, { n = hungry }); G.count('hungry') end
  if dry > 0 then G.say({ 'Не хватило воды: {n}', 'Short of water: {n}' }, { n = dry }); G.count('hungry') end
  local slow = (G.perk('watch') and .5 or 1) * (B.has('power', 2) and .8 or 1) * (1 - .06 * G.lvl('mech'))
  for _, k in ipairs(B.MODS) do local m = b.mods[k]; if m[1] > 0 then m[2] = max(5, floor(m[2] - (4 + G.rnd(6)) * slow - (B.worker(k) and 0 or 2))) end end
  -- patience: a day of warning, then a strike, then a riot; each step is said a day before
  if b.mood < 30 then b.low = (b.low or 0) + 1 else if (b.low or 0) >= 2 then G.say { 'Люди вернулись к работе', 'People are back at work' } end; b.low, b.riot = nil, nil end
  if b.low == 1 then G.say { 'Люди на пределе. Если завтра не станет лучше, они бросят работу', 'People are at the edge. If tomorrow is no better they will stop working' }
  elseif b.low == 2 then G.say { 'Люди бросили работу. Держатся только те, кто тебе предан. Подними настроение хотя бы до 30', 'People have stopped working. Only the devoted carry on. Bring morale up to 30' }
  elseif b.low and not b.riot then b.riot = S.day + 1; G.say { 'На платформе шепчутся и не смотрят на тебя. Завтра будет бунт. Помогут еда, вода и любая постройка', 'They whisper on the platform and look away. There will be a riot tomorrow. Food, water or anything new built will help' } end
  -- the hero
  local h = S.hero
  G.heal((rest and 5 or 2) + floor(B.output('clinic') * 2) + (B.has('clinic', 1) and 1 or 0)); if B.has('library', 3) then G.xp(G.weakest(), 1) end
  -- the sick
  for _, id in ipairs(B.list()) do
    local f = b.folk[id]
    if f.sick then
      if B.output('clinic') > .7 or f.cured then f.sick, f.cured = nil, nil; G.say({ '{n} снова на ногах', '{n} is up again' }, { n = B.name(id) })
      else f.sick = f.sick + 1; if f.sick > 4 and G.luck(35) then B.lose(id, 'dead'); B.mood(-15); G.say({ '{n} умирает от болезни', '{n} dies of the illness' }, { n = B.name(id) }) end end
    end
  end
  if rest then G.count('rested') end
  return news
end

-- ---- events ----
local E = {}
B.EVENTS = E
local function op(id) local f = base().folk[id]; return f and f.op or 0 end
local function trait(id) return B.FOLK[id][4] end
local function who(weight) local t = {}; for _, id in ipairs(B.list()) do t[#t + 1] = { weight(id), id } end return G.weighted(t) end
local OK = { t = { 'Ладно', 'All right' } }
local function done(t, f, p) return { t = t, f = f, p = p, o = { OK } } end

E.theft = { gap = 6, w = function(b) return (b.food < B.mouths() and 25 or 0) + max(0, 50 - b.mood) + (G.is('stole_ok') and 20 or 0) end, run = function()
  local id = who(function(k) return ({ child = 0, honest = 1, strict = 1, thief = 40, weak = 22, hot = 8 })[trait(k)] or 4 + max(0, -op(k)) end)
  if not id then return end
  local n = (B.has('kitchen', 2) and 1 or 2) + G.rnd(2); G.put('food', -n)
  return { who = id, p = { n = B.name(id), k = n }, t = { 'Из кладовой пропало консервов: {k}. Крошки ведут к койке. {n} не смотрит в глаза.', 'Cans missing from the store: {k}. The crumbs lead to a bunk. {n} will not meet your eye.' }, o = {
    { t = { 'Поговорить наедине', 'Talk in private' }, k = { 'talk', 1, floor(op(id) / 4) }, f = function() G.put('food', n - 1); B.op(id, 15); G.count('spared'); G.set('forgave', id) end, to = done({ 'Долгий разговор. Банки возвращаются на полку, почти все.', 'A long talk. The cans go back on the shelf, most of them.' }), no = done({ 'Обида и молчание. Еды не прибавилось.', 'Offended, off to the bunk. No food comes back.' }, function() B.op(id, -8) end) },
    { t = { 'Сказать при всех', 'Say it before everyone' }, f = function() G.put('food', n); B.op(id, -25); B.mood(-3); G.count('cruel') end, to = done({ 'Еду вернули сразу. Стало очень тихо.', 'The food is returned at once. It gets very quiet.' }) },
    { t = { 'Промолчать', 'Say nothing' }, f = function() B.mood(-2); B.op(id, 4); G.set('stole_ok') end, to = done({ 'Ты закрываешь кладовую. {n} знает, что ты знаешь.', 'You close the store. {n} knows that you know.' }, nil, { n = B.name(id) }) } } }
end }
E.grateful = { gap = 99, w = function() local f = G.is('forgave'); return f and f ~= true and B.here(f) and op(f) > 5 and 45 or 0 end, run = function()
  local id = G.is('forgave'); G.set('forgave', false)
  return { who = id, p = { n = B.name(id) }, t = { '{n} ждёт у выхода. «Тогда, с едой. Ты не стал{|а} при всех». В руке свёрток.', '{n} waits by the door. "That time, with the food. You did not say it in front of everyone." A bundle in hand.' }, f = function() B.op(id, 20); B.mood(4); G.put('a12', 4); G.put('medkit', 1); G.say { 'Склад: дробь и аптечка', 'Store: shells and a first-aid kit' } end, o = { { t = { 'Спасибо', 'Thank you' } } } }
end }
E.quarrel = { gap = 7, w = function(b) return #B.list() >= 4 and max(0, 60 - b.mood) + 6 * #B.list() - 10 or 0 end, run = function()
  local a = who(function(k) return ({ hot = 30, stubborn = 24, honest = 16, strict = 16, hard = 14, child = 0 })[trait(k)] or 6 end)
  local c = who(function(k) return k ~= a and trait(k) ~= 'child' and 10 or 0 end)
  if not a or not c then return end
  local p = { a = B.name(a), b = B.name(c) }
  return { who = a, p = p, t = { '{a} и {b} кричат друг на друга через всю платформу. Из-за очереди к воде, а на самом деле из-за всего.', '{a} and {b} shout at each other across the platform. About the water queue, and really about everything.' }, o = {
    { t = { 'Помирить', 'Make peace' }, k = { 'talk', 2, floor((op(a) + op(c)) / 8) }, f = function() B.op(a, 8); B.op(c, 8); B.mood(5) end, to = done({ 'К вечеру они чинят кран вдвоём.', 'By evening they fix the tap together.' }), no = done({ 'Теперь они оба кричат на тебя.', 'Now they both shout at you.' }, function() B.op(a, -6); B.op(c, -6); B.mood(-4) end) },
    { t = { 'Поддержать: {a}', '{a} is right' }, f = function() B.op(a, 12); B.op(c, -14) end, to = done({ '{b} молча уходит.', '{b} walks off in silence.' }, nil, p) }, { t = { 'Поддержать: {b}', '{b} is right' }, f = function() B.op(c, 12); B.op(a, -14) end, to = done({ '{a} хлопает дверью.', '{a} slams the door.' }, nil, p) } } }
end }
E.broken = { gap = 4, w = function(b) local w = 0; for _, k in ipairs(B.MODS) do local m = b.mods[k]; if m[1] > 0 and m[2] < 45 then w = w + 50 - m[2] end end return w end, run = function()
  local t = {}
  for _, k in ipairs(B.MODS) do local m = base().mods[k]; if m[1] > 0 then t[#t + 1] = { max(0, 50 - m[2]), k } end end
  local k = G.weighted(t); if not k then return end
  local m, p = base().mods[k], { n = B.MOD[k][1] }
  return { p = p, t = { 'Ночью скрежет и тишина. {n}: полная остановка.', 'A screech in the night, then silence. {n}: dead stop.' }, o = {
    { t = { 'Разобрать самому', 'Take it apart yourself' }, k = { 'mech', 1 + m[1] // 2 }, f = function() m[2] = 60 end, to = done({ 'Погнутый вал, стёртая втулка. К утру работает.', 'A bent shaft, a worn bushing. By morning it runs.' }), no = done({ 'Стало хуже. Лишние детали остались на полу.', 'You made it worse. Spare pieces are left on the floor.' }, function() m[2] = 12 end) },
    { t = { 'Заменить узел (4 детали)', 'Replace the unit (4 parts)' }, c = function() return G.stock('parts') >= 4 end, f = function() G.put('parts', -4); m[2] = 75 end, to = done({ 'Надёжно и дорого.', 'Reliable and expensive.' }) }, { t = { 'Потом', 'Later' }, f = function() m[2] = 10; B.mood(-4) end } } }
end }
E.sick = { gap = 6, w = function(b) return ((b.water < 4 and 30 or 0) + (B.output('clinic') < .5 and 14 or 3) + (G.cnt('hungry') > 2 and 15 or 0)) // (B.has('water', 3) and 2 or 1) end, run = function()
  local id = who(function(k) return base().folk[k].sick and 0 or trait(k) == 'child' and 14 or 8 end); if not id then return end
  local f = base().folk[id]; f.sick = 1
  return { who = id, p = { n = B.name(id) }, t = { '{n} горит. Кашель слышно на обоих концах платформы.', '{n} is burning up. The cough is heard at both ends of the platform.' }, o = {
    { t = { 'Дать лекарства (2)', 'Give medicine (2)' }, c = function() return G.stock('meds') >= 2 end, f = function() G.put('meds', -2); f.cured = true; B.op(id, 14); G.count('helped') end, to = done({ 'Через ночь жар спадает.', 'The fever breaks overnight.' }) },
    { t = { 'Сидеть рядом ночь', 'Sit by the bunk all night' }, f = function() G.S.hero.hp = max(1, G.S.hero.hp - 1); B.op(id, 18); G.count('helped'); if G.luck(45 + 6 * G.lvl('talk')) then f.cured = true end end, to = done({ 'Ты читаешь вслух, пока не сядет голос. Утром видно, помогло ли.', 'You read aloud until your voice gives out. Morning will show.' }) }, { t = { 'Беречь лекарства', 'Save the medicine' }, f = function() B.op(id, -15); B.mood(-3) end } } }
end }
E.raid = { gap = 8, w = function(b) local loud = G.cnt('shots') - (G.is('heard') or 0); return G.S.day < 5 and 0 or min(40, loud) + (b.food + b.water > 40 and 12 or 0) - floor(G.trait('quiet') / 8) end, run = function()
  G.set('heard', G.cnt('shots'))
  local help = (B.here('sych') and 15 or 0) + (B.here('mark') and 5 or 0) + (G.is('dogpal') and 8 or 0)
  local function lost() local n = min(base().food, 5); G.put('food', -n); G.put('parts', -3); B.mood(-8) end
  return { who = 'raider', t = { 'Стук в ворота. «Мы шли на выстрелы. Там, где стреляют, есть что взять. Открывайте».', 'A knock on the gate. "We followed the shots. Where there is shooting there is something to take. Open up."' }, o = {
    { t = { 'Занять оборону', 'Man the barricade' }, k = { 'shoot', 2, help }, f = function() B.mood(6); G.count('defended') end, to = done({ 'Два залпа поверх голов, один ниже. Они уносят раненого.', 'Two volleys over their heads and one lower. They carry a wounded man away.' }), no = done({ 'Они ворвались в кладовую. Ты ранен{|а}.', 'They break into the store. You are wounded.' }, function() lost(); G.hurt(min(G.S.hero.hp - 1, 4)) end) },
    { t = { 'Говорить через дверь', 'Talk through the door' }, k = { 'talk', 2, floor(G.rep('trade') / 5) }, f = function() G.count('spared') end, to = done({ 'Ты долго рассказываешь, как у вас болеют. Они уходят сами.', 'You tell them at length how sick everyone is. They leave on their own.' }), no = done({ '«Врёшь складно». Они ломают боковую дверь.', '"You lie well." They break the side door.' }, lost) },
    { t = { 'Отдать 8 талонов', 'Give them 8 tokens' }, c = function() return G.stock('token') >= 8 end, f = function() G.put('token', -8); B.mood(-3) end } } }
end }
E.guests = { gap = 7, w = function(b) return b.pop < 14 and G.S.day > 3 and 8 + floor(G.rep('home') / 6) + floor(G.trait('mercy') / 8) + (b.mood > 60 and 8 or 0) or 0 end, run = function()
  local n = 1 + G.rnd(2)
  return { who = G.rnd(2) == 1 and 'folk' or 'folk2', p = { n = n }, t = { 'Люди из тоннеля, {n}. «Говорят, у вас читают вслух и не бьют. Пустите».', 'People from the tunnel, {n}. "They say you read aloud here and nobody gets beaten. Let us in."' }, o = {
    { t = { 'Пустить', 'Let them in' }, f = function() base().pop = base().pop + n; B.mood(3); G.count('helped', n); G.rep('home', 4) end }, { t = { 'Дать еды и проводить', 'Give them food and see them off' }, c = function() return G.stock('food') >= 3 end, f = function() G.put('food', -3); G.count('helped') end }, { t = { 'Отказать', 'Turn them away' }, f = function() B.mood(-5); G.count('cruel') end } } }
end }
E.voice = { gap = 4, w = function(b) return B.output('radio') > .3 and not G.is('end') and 26 or 0 end, run = function()
  local V = { { 'Помехи, потом чужая рация: «Кто-нибудь слышит Голос? У нас тоже тихо». Значит, ждёте не вы одни.', 'Static, then a stranger\'s radio: "Does anyone hear the Voice? It is quiet here too." So you are not the only ones waiting.' }, { 'Кто-то на линии крутит старую запись. Голос читает список станций, как стихи. Вашу называет дважды.', 'Someone on the line plays an old recording. The Voice reads the list of stations like a poem. Yours is named twice.' }, { 'Запись обрывается там же, где оборвался Голос. Платформа договаривает главу по памяти.', 'The recording breaks off where the Voice broke off. The platform finishes the chapter from memory.' }, { '«Если кто-то слушает, постучите по трубе», просит запись. Платформа стучит. Через минуту стучат в ответ.', '"If anyone is listening, knock on a pipe," the recording asks. The platform knocks. A minute later someone knocks back.' } }
  B.mood(3); G.count('voice')
  return { t = V[(G.cnt('voice') - 1) % #V + 1], pic = 'c_radio', o = { { t = { 'Слушать до конца', 'Listen to the end' } } } }
end }
E.evening = { gap = 5, w = function() return B.output('library') > .4 and 14 + G.cnt('books') or 0 end, run = function()
  local b, own = G.a_book()
  local a = b[2] ~= '' and ' (' .. b[2] .. ')' or ''
  return { who = B.here('gleb') and 'gleb' or 'folk', p = { b = b[1], a = a }, t = own and B.here('gleb') and { 'Глеб Петрович достаёт книгу: «{b}»{a}. «Вечером читаем вслух. Начнёшь?»', 'Gleb Petrovich takes out a book: "{b}"{a}. "We read aloud tonight. Will you start?"' } or { 'Вечером на платформе читают «{b}»{a}. Просят тебя начать.', 'Tonight the platform reads "{b}"{a}. They ask you to start.' }, o = {
    { t = { 'Читать', 'Read' }, f = function() B.mood(5); G.xp('talk', 2); G.count('readings') end }, { t = { 'Послушать из угла', 'Listen from the corner' }, f = function() G.heal(2); B.mood(2) end } } }
end }
E.night = { gap = 5, w = function() local n = G.cnt('killmen') - (G.is('dreamt') or 0); return n > 0 and 14 + 8 * n or 0 end, run = function() -- those who were shot come back at night
  G.set('dreamt', G.cnt('killmen'))
  return { who = 'hero', p = { k = G.cnt('kills') }, t = function() return G.cnt('killmen') > 1 and { 'Ты просыпаешься от собственного крика. Те, в кого ты стрелял{|а}, стояли у койки и ждали.', 'Your own scream wakes you. The ones you shot were standing by the bunk, waiting.' } or { 'Ты просыпаешься и слушаешь. Шаги за воротами или кровь в ушах?', 'You wake up and listen. Steps behind the gate, or blood in your ears?' } end, o = {
    { t = { 'Выпить чаю', 'Drink tea' }, c = function() return G.stock('tea') >= 1 end, f = function() G.put('tea', -1); G.rested() end }, { t = { 'Разбудить Глеба Петровича', 'Wake Gleb Petrovich' }, c = function() return B.here('gleb') end, f = function() B.op('gleb', 5); G.count('truth'); G.xp('talk', 2) end, to = done({ '«Я после той войны тоже так. Говори, я слушаю».', '"I was the same after the other war. Talk. I am listening."' }) },
    { t = { 'Лежать до утра', 'Lie awake till morning' }, f = function() G.S.hero.hp = max(1, G.S.hero.hp - 1) end } } }
end }
E.rats = { gap = 7, w = function(b) return (b.food > 18 and 18 or 4) + max(0, 40 - b.mods.kitchen[2]) - (G.is('dogpal') and 25 or 0) - (B.has('kitchen', 2) and 12 or 0) end, run = function()
  return { t = { 'В кладовой шуршит. Крысы прогрызли угол, и мешки шевелятся.', 'Rustling in the store. Rats have gnawed through a corner and the sacks are moving.' }, o = {
    { t = { 'Заделать дыру (2 детали)', 'Seal the hole (2 parts)' }, c = function() return G.stock('parts') >= 2 end, f = function() G.put('parts', -2); G.put('food', -1) end }, { t = { 'Поставить ловушки', 'Set traps' }, k = { 'mech', 1 }, f = function() G.put('food', -1) end, to = done({ 'К утру ловушки полны.', 'By morning the traps are full.' }), no = done({ 'Утром ловушки пусты, а мешки ещё легче.', 'In the morning the traps are empty and the sacks lighter.' }, function() G.put('food', -5) end) }, { t = { 'Махнуть рукой', 'Let it be' }, f = function() G.put('food', -5) end } } }
end }
E.gift = { gap = 6, w = function() local n = 0; for _, id in ipairs(B.list()) do if op(id) >= 35 then n = n + 9 end end return n end, run = function()
  local id = who(function(k) return max(0, op(k) - 25) end); if not id then return end
  local g = ({ shop = { 'parts', 4 }, clinic = { 'medkit', 1 }, kitchen = { 'food', 3 }, radio = { 'elec', 2 }, water = { 'water', 4 }, library = { 'tea', 2 } })[B.FOLK[id][2] or ''] or { 'tea', 1 }
  G.put(g[1], g[2])
  return { who = id, p = { n = B.name(id), g = G.name(g[1]), k = g[2] }, t = { '{n} суёт тебе свёрток. «Это в дорогу. И не спорь». {g}: {k}.', '{n} hands you a bundle. "For the road. And do not argue." {g}: {k}.' }, o = { { t = { 'Спасибо', 'Thank you' }, f = function() B.op(id, 3) end } } }
end }
E.leave = { gap = 6, w = function(b) return (b.low or 0) >= 2 and max(0, 32 - b.mood) * 3 or 0 end, run = function()
  local id = who(function(k) return ({ child = 0 })[trait(k)] or k == 'gleb' and 0 or max(1, 30 - op(k)) end); if not id then return end
  return { who = id, p = { n = B.name(id) }, t = { '{n} собирает мешок. «Здесь все ждут, пока кончится. Я не хочу ждать».', '{n} is packing. "Everyone here is waiting for the end. I do not want to wait."' }, o = {
    { t = { 'Уговорить остаться', 'Ask to stay' }, k = { 'talk', 2, floor(op(id) / 3) }, f = function() B.op(id, 12) end, to = done({ 'Мешок снова под койкой. До следующего раза.', 'The bag is back under the bunk. Until next time.' }), no = done({ 'Дверь закрывается тихо.', 'The door closes quietly.' }, function() B.lose(id, 'left'); B.mood(-5) end) },
    { t = { 'Дать припасов в дорогу', 'Give supplies for the road' }, f = function() G.put('food', -2); G.put('water', -2); B.lose(id, 'left'); G.count('helped'); G.rep('trade', 5) end } } }
end }
E.asks = { gap = 99, w = function() return G.cnt('killmen') >= 3 and B.here('tasya') and 30 or 0 end, run = function()
  return { who = 'tasya', p = { k = G.cnt('killmen') }, t = { 'Тася рисует. «А ты людей убивал{|а}? Марк сказал не спрашивать».', 'Tasya is drawing. "Have you killed people? Mark said not to ask."' }, o = {
    { t = { 'Да', 'Yes' }, f = function() G.count('truth'); G.count('kept'); B.op('tasya', 4) end, to = done({ 'Она долго молчит. Потом рисует рядом с тобой фонарь. «Чтобы видели, что ты идёшь».', 'She is silent for a long time. Then she draws a lamp beside you. "So they can see you coming."' }) },
    { t = { 'Нет', 'No' }, f = function() G.count('lies') end, to = done({ '«Хорошо», говорит она слишком быстро.', '"Good," she says, too quickly.' }) }, { t = { 'Спроси Глеба Петровича', 'Ask Gleb Petrovich' }, c = function() return B.here('gleb') end, f = function() B.op('tasya', -5) end } } }
end }
E.toy = { gap = 99, w = function() return B.here('tasya') and G.S.day > 6 and not G.is('toy_done') and 16 or 0 end, run = function()
  G.set('toy_done')
  return { who = 'tasya', t = { 'У Таси сегодня день рождения. Она ни о чём не просит, только сообщает всем.', 'It is Tasya\'s birthday. She asks for nothing, she just lets everyone know.' }, o = {
    { t = { 'Подарить заводной трамвай', 'Give her the wind-up tram' }, c = function() return G.stock('toy') > 0 or G.has('toy', 1) end, f = function() if G.stock('toy') > 0 then G.put('toy', -1) else G.take('toy') end; B.op('tasya', 40); B.mood(12); G.count('helped') end, to = done({ 'Трамвай едет по платформе. Взрослые отворачиваются, чтобы не плакать.', 'The tram runs along the platform. The adults look away so as not to cry.' }) },
    { t = { 'Почитать ей вслух', 'Read to her' }, f = function() B.op('tasya', 15); B.mood(4) end }, { t = { 'Поздравить на бегу', 'Wish her well on the run' }, f = function() B.op('tasya', -6) end } } }
end }
E.letter = { gap = 8, w = function() return G.is('letter') and not G.is('letter_given') and B.here('tasya') and 60 or 0 end, run = function()
  return { who = 'tasya', t = { 'Тася видит у тебя листок с нарисованным трамваем. «Это мамин почерк. Дай».', 'Tasya sees a sheet with a drawn tram in your hand. "That is Mum\'s writing. Give it to me."' }, o = {
    { t = { 'Отдать записку', 'Give her the note' }, f = function() G.set('letter_given'); G.count('truth'); G.xp('talk', 2); B.op('tasya', 25) end, to = done({ 'Она читает по слогам, хотя давно умеет быстро. «Суп, наверное, остыл». И садится рядом с тобой.', 'She reads it syllable by syllable, though she can read fast. "The soup must be cold by now." She sits down next to you.' }) },
    { t = { 'Мама пошла тебя искать', 'Your mum went to look for you' }, f = function() G.set('letter_given'); G.count('kept'); B.op('tasya', 15) end, to = done({ '«Я знаю», говорит она. «Она всегда ищет». Записку она забирает и прячет под подушку.', '"I know," she says. "She always does." She takes the note and hides it under her pillow.' }) },
    { t = { 'Спрятать листок', 'Hide the sheet' }, f = function() G.count('lies'); B.op('tasya', -10) end, to = done({ '«Показалось», говорит она себе. Тебе она не говорит ничего.', '"I imagined it," she tells herself. To you she says nothing.' }) } } }
end }
E.trader = { gap = 5, w = function() return G.is('hub') and 12 + floor(G.rep('trade') / 6) + (B.has('radio', 2) and 10 or 0) or 0 end, run = function()
  return { who = 'foma', t = { 'Фома прикатил тележку. «Мимо шёл. Ну как мимо».', 'Foma has rolled in his cart. "Was passing by. Well, sort of."' }, o = { { t = { 'Показывай', 'Show me' }, trade = true }, { t = { 'Не сегодня', 'Not today' } } } }
end }
E.medics = { gap = 10, w = function() return G.is('clinic_done') and 10 or 0 end, run = function()
  return { who = 'ilina', t = { 'Врачи с Клинической просят электронику для аппарата. Три штуки. «Долг запомним».', 'The medics of Klinicheskaya ask for electronics for a machine. Three. "We will remember the debt."' }, o = {
    { t = { 'Отдать', 'Give' }, c = function() return G.stock('elec') >= 3 end, f = function() G.put('elec', -3); G.rep('med', 15); G.put('medkit', 1); G.count('helped') end }, { t = { 'Самим нужно', 'We need it ourselves' }, f = function() G.rep('med', -6) end } } }
end }
E.patrol = { gap = 9, w = function() return G.is('mil_seen') and 8 + floor(math.abs(G.rep('mil')) / 5) or 0 end, run = function()
  if G.rep('mil') >= 10 then G.put('a7', 6); G.put('a9', 10); return { who = 'guard', t = { 'Патруль с Казарменной. Снимают маски, пьют чай, оставляют цинк патронов.', 'A patrol from Kazarmennaya. They take off their masks, drink tea and leave a tin of cartridges.' }, o = { { t = { 'Заходите ещё', 'Come again' }, f = function() B.mood(3) end } } } end
  return { who = 'guard', t = { '«Проверка. Излишки еды сдать на нужды обороны».', '"Inspection. Surplus food is to be handed over for defence."' }, o = {
    { t = { 'Отдать 4 банки', 'Hand over 4 cans' }, c = function() return G.stock('food') >= 4 end, f = function() G.put('food', -4); G.rep('mil', 8) end }, { t = { 'Показать пустую кладовую', 'Show them an empty store' }, k = { 'talk', 2, floor(G.trait('honest') / 8) }, f = function() G.count('lies') end, to = done({ 'Смотрят, верят, уходят.', 'They look, believe and leave.' }), no = done({ 'Находят вторую дверь.', 'They find the second door.' }, function() G.put('food', -7); G.rep('mil', -5); B.mood(-4) end) },
    { t = { 'Не пустить', 'Keep them out' }, f = function() G.rep('mil', -12); B.mood(3) end } } }
end }
E.doubt = { gap = 9, w = function() return G.trait('honest') <= -30 and 28 or 0 end, run = function()
  return { who = B.here('anna') and 'anna' or B.here('gleb') and 'gleb' or 'folk', t = { '«Люди сравнили, что ты кому обещал{|а}. Не сходится».', '"People have compared what you promised to whom. It does not add up."' }, o = { { t = { 'Рассказать всё как есть', 'Tell it as it is' }, f = function() G.count('truth', 3); B.mood(-4) end, to = done({ 'Тяжёлый вечер. Но наутро с тобой снова здороваются.', 'A hard evening. But in the morning they greet you again.' }) }, { t = { 'Это слухи', 'Just rumours' }, k = { 'talk', 3 }, f = function() G.count('lies') end, no = done({ 'Никто не спорит. Это хуже всего.', 'Nobody argues. That is the worst of it.' }, function() B.mood(-10) end) } } }
end }

local function riot()
  local b = base()
  b.riot, b.low = nil, nil
  local angry = who(function(k) return trait(k) == 'child' and 0 or k == 'gleb' and 1 or max(1, 60 - op(k)) end)
  local function gone() if angry and angry ~= 'gleb' then B.lose(angry, 'left'); G.say({ 'Утром не нашли: {n}', 'Gone in the night: {n}' }, { n = B.name(angry) }) end; b.pop = max(0, b.pop - 1) end
  G.count('riots')
  return { who = angry, p = { n = angry and B.name(angry) or '' }, t = { 'Они стоят у кладовой с ломами. Впереди {n}. «Ты ходишь где-то, а мы тут гниём. Отойди от двери».', 'They stand at the store with crowbars, {n} in front. "You wander about and we rot here. Step away from the door."' }, o = {
    { t = { 'Открыть кладовую (8 еды)', 'Open the store (8 food)' }, c = function() return b.food >= 8 end, f = function() G.put('food', -8); B.mood(24); G.count('helped') end, to = done({ 'Едят молча, сидя на рельсах. Ломы лежат рядом. К утру кто-то относит их на место.', 'They eat in silence, sitting on the rails. By morning someone has put the crowbars back.' }) },
    { t = { 'Выйти к ним и говорить', 'Go out and talk to them' }, k = { 'talk', 2, floor(G.trait('honest') / 6) + (B.here('gleb') and op('gleb') // 6 or 0) }, f = function() B.mood(20) end, to = done({ 'Ты называешь каждого по имени и не обещаешь лишнего. Первый лом звякает о бетон.', 'You call everyone by name and promise nothing extra. The first crowbar rings on the concrete.' }), no = done({ '«Слова!» Кладовую вскрывают. Утром не хватает людей.', '"Words!" They break into the store. In the morning some of them are missing.' }, function() G.put('food', -5); gone(); B.mood(6) end) },
    { t = { 'Встать в дверях', 'Stand in the doorway' }, k = { 'force', 2, G.gun(G.S.hero.hand) and 15 or 0 }, f = function() B.mood(12); for _, id in ipairs(B.list()) do B.op(id, -10) end; G.count('cruel') end, to = done({ 'Никто не решился первым. Они расходятся, но здороваться перестали.', 'Nobody dares to be the first. They leave, but nobody greets you now.' }), no = done({ 'Удар, ещё удар. Кладовая открыта, ты на полу.', 'A blow, then another. The store is open and you are on the floor.' }, function() G.hurt(min(G.S.hero.hp - 1, 5)); G.put('food', -5); gone(); B.mood(6) end) },
    { t = { 'Отойти', 'Step away' }, f = function() G.put('food', -6); G.put('water', -4); gone(); B.mood(10) end } } }
end
function B.event() -- one event of the day or none: { node }
  if base().riot and G.S.day >= base().riot then return riot(), 'riot' end
  local b, t, sum = base(), {}, 0
  local ids = {}
  for id in pairs(E) do ids[#ids + 1] = id end
  table.sort(ids)
  for _, id in ipairs(ids) do
    local e = E[id]
    if not b.ev[id] or G.S.day - b.ev[id] >= e.gap then local w = max(0, floor(e.w(b))); sum = sum + w; t[#t + 1] = { w, id } end
  end
  t[#t + 1] = { max(10, 40 - sum), 'none' } -- a quiet day
  local id = G.weighted(t)
  if not id or id == 'none' then return end
  local node = E[id].run()
  if not node then return end
  b.ev[id] = G.S.day; G.count('events')
  return node, id
end

-- the hero falls in a tunnel: who will come for him depends on who there is
function B.rescue() return clamp(20 + 9 * #B.list() + floor(G.rep('home') / 3) + base().mood // 4 - 12 * G.cnt('rescued') + (B.has('clinic', 3) and 10 or 0), 5, 96) end
function B.fallen() -- true: carried home
  if not G.luck(B.rescue()) then return false end
  local h = G.S.hero
  for i = #h.bag, 1, -1 do local s = h.bag[i]; if not (G.ITEMS[s[1]] and G.ITEMS[s[1]][4] == 'key') and G.luck(50) then if h.hand == s[1] then h.hand = 'knife' end; table.remove(h.bag, i) end end
  G.count('rescued'); G.set('scar'); h.hp = 5; B.mood(-6); G.diary('fallen')
  return true
end
return B
