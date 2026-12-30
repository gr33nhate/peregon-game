-- The state of a game and everything that changes it: the hero, skills, checks, things, the backpack, counters, groups.
-- Every text is a pair { Russian, English, p = what stands for {names} in it }; other languages are found by the English text: src/lang.lua.
local G = { VERSION = 5 }
local S -- the saved table
local floor, min, max = math.floor, math.min, math.max
function G.bind(s) S = s; G.S = s; local h = s and s.hero; if h then h.force, h.xf, h.nerve = h.force or 0, h.xf or 0, nil end end -- a save made before strength was a skill
G.lang = 1
function G.woman() local h = G.S and G.S.hero; return h and h.face and h.face:find('_f', 1, true) ~= nil or false end
function G.L(t, p)
  local s = t
  if type(t) == 'table' then s, p = G.lang > 2 and G.word(t[2] or t[1]) or t[G.lang] or t[1], p or t.p end
  if G.lang == 1 and s:find('|', 1, true) then local f = G.woman(); s = s:gsub('{([^{}|]*)|([^{}|]*)}', function(a, b) return f and b or a end) end -- {he|she}: the hero has the face that was chosen
  if p then s = s:gsub('{(%w+)}', function(k) local v = p[k]; return v ~= nil and tostring(type(v) == 'table' and G.L(v) or v) or nil end) end
  return s
end
local function clamp(x, a, b) return x < a and a or x > b and b or x end
G.clamp = clamp

-- ---- things: name, how many in a slot, price, kind ----
G.ITEMS = {
  hammer = { { 'Кувалда', 'Sledgehammer' }, 1, 18, 'tool' },
  food = { { 'Консервы', 'Canned food' }, 5, 4, 'use' }, water = { { 'Вода', 'Water' }, 5, 3, 'use' },
  medkit = { { 'Аптечка', 'First-aid kit' }, 2, 14, 'use' }, bandage = { { 'Бинт', 'Bandage' }, 5, 5, 'use' }, meds = { { 'Лекарства', 'Medicine' }, 5, 8, 'res' },
  parts = { { 'Детали', 'Parts' }, 8, 4, 'res' }, elec = { { 'Электроника', 'Electronics' }, 5, 8, 'res' }, rag = { { 'Ветошь и масло', 'Rags and oil' }, 5, 3, 'use' },
  token = { { 'Талоны', 'Tokens' }, 99, 1, 'res' }, tea = { { 'Чай', 'Tea' }, 5, 5, 'use' },
  a9 = { { 'Патроны 9 мм', '9 mm rounds' }, 24, 1, 'ammo' }, a12 = { { 'Патроны 12 к.', '12-gauge shells' }, 16, 2, 'ammo' }, a7 = { { 'Патроны 7,62', '7.62 rounds' }, 12, 3, 'ammo' },
  filter = { { 'Фильтр маски', 'Mask filter' }, 3, 10, 'use' }, pick = { { 'Отмычка', 'Lockpick' }, 5, 4, 'res' }, book = { { 'Книга', 'Book' }, 4, 6, 'res' },
  mask = { { 'Противогаз', 'Gas mask' }, 1, 40, 'key' }, key = { { 'Ключ', 'Key' }, 1, 0, 'key' }, coil = { { 'Катушка', 'Trolley coil' }, 1, 0, 'key' }, serum = { { 'Сыворотка', 'Serum' }, 1, 0, 'key' },
  orders = { { 'Приказ', 'The order' }, 1, 0, 'key' }, seeds = { { 'Семена', 'Seeds' }, 1, 0, 'key' }, tape = { { 'Кассета', 'Tape of the Voice' }, 1, 0, 'key' }, toy = { { 'Игрушка', 'Wind-up tram' }, 1, 0, 'key' },
}
-- ---- weapons: name, cartridges, magazine, damage and accuracy by distance, noise, wall force, trace, price, wear of a shot ----
G.GUNS = {
  knife = { { 'Нож', 'Knife' }, dmg = { 3 }, acc = { 92 }, wall = 0, trace = 'scratch', price = 0, wear = 0 },
  pistol = { { 'Пистолет', 'Pistol' }, ammo = 'a9', mag = 8, dmg = { 3, 3, 3, 3, 3 }, acc = { 88, 82, 74, 64, 52 }, noise = 6, wall = 1, trace = 'hole', price = 40, wear = 1.2 },
  double = { { 'Двухстволка', 'Double-barrel' }, ammo = 'a12', mag = 2, dmg = { 10, 7, 4, 2, 1 }, acc = { 96, 90, 80, 66, 50 }, noise = 99, wall = 4, trace = 'spread', price = 60, wear = 2 },
  pump = { { 'Дробовик', 'Pump shotgun' }, ammo = 'a12', mag = 5, dmg = { 7, 5, 3, 2, 1 }, acc = { 94, 88, 78, 62, 46 }, noise = 99, wall = 3, trace = 'spread', price = 90, wear = 1.8, push = true },
  rifle = { { 'Винтовка', 'Rifle' }, ammo = 'a7', mag = 4, dmg = { 7, 8, 8, 8, 8 }, acc = { 70, 82, 88, 86, 82 }, noise = 99, wall = 2, trace = 'chip', price = 110, wear = 2.2, pierce = true },
  -- what is swung: no noise, no cartridges; wall: how it breaks a cracked wall, chop: wooden things fall at once, heavy: strong ones too
  machete = { { 'Мачете', 'Machete' }, dmg = { 4 }, acc = { 88 }, wall = 0, trace = 'scratch', price = 24, wear = 0, chop = true },
  cleaver = { { 'Тесак', 'Cleaver' }, dmg = { 4 }, acc = { 90 }, wall = 0, trace = 'scratch', price = 18, wear = 0 },
  crowbar = { { 'Монтировка', 'Crowbar' }, dmg = { 4 }, acc = { 82 }, wall = 1, trace = 'scratch', price = 26, wear = 0, chop = true, lever = true },
  axe = { { 'Топор', 'Axe' }, dmg = { 6 }, acc = { 76 }, wall = 1, trace = 'chip', price = 38, wear = 0, chop = true },
  pickaxe = { { 'Кирка', 'Pickaxe' }, dmg = { 5 }, acc = { 70 }, wall = 3, trace = 'chip', price = 34, wear = 0, chop = true, heavy = true },
  -- what is shot; burst: how many cartridges go at once
  snub = { { 'Малый револьвер', 'Snub revolver' }, ammo = 'a9', mag = 5, dmg = { 4, 3, 2, 1, 1 }, acc = { 90, 78, 60, 42, 30 }, noise = 5, wall = 1, trace = 'hole', price = 28, wear = .5 },
  revolver = { { 'Револьвер', 'Revolver' }, ammo = 'a9', mag = 6, dmg = { 4, 4, 4, 3, 3 }, acc = { 88, 82, 74, 62, 50 }, noise = 8, wall = 1, trace = 'hole', price = 52, wear = .5 },
  silenced = { { 'Тихий пистолет', 'Silenced pistol' }, ammo = 'a9', mag = 8, dmg = { 3, 3, 3, 2, 2 }, acc = { 88, 82, 74, 62, 48 }, noise = 2, wall = 1, trace = 'hole', price = 75, wear = 1.4 },
  flare = { { 'Ракетница', 'Flare gun' }, ammo = 'a12', mag = 1, dmg = { 6, 6, 5, 4, 3 }, acc = { 80, 80, 72, 60, 48 }, noise = 99, wall = 1, trace = 'spread', price = 30, wear = 1, push = true },
  smg = { { 'Автомат ПП', 'Submachine gun' }, ammo = 'a9', mag = 20, burst = 3, dmg = { 6, 5, 4, 2, 1 }, acc = { 88, 82, 70, 52, 36 }, noise = 99, wall = 1, trace = 'hole', price = 85, wear = 1.8 },
  drum = { { 'ПП с диском', 'Drum gun' }, ammo = 'a9', mag = 35, burst = 5, dmg = { 8, 7, 5, 3, 2 }, acc = { 90, 82, 66, 48, 32 }, noise = 99, wall = 2, trace = 'hole', price = 105, wear = 2.4 },
  lever = { { 'Карабин', 'Lever carbine' }, ammo = 'a7', mag = 6, dmg = { 6, 7, 7, 6, 5 }, acc = { 78, 84, 84, 78, 70 }, noise = 99, wall = 2, trace = 'chip', price = 95, wear = 1.2 },
  auto = { { 'Автомат', 'Assault rifle' }, ammo = 'a7', mag = 12, burst = 2, dmg = { 9, 9, 8, 7, 6 }, acc = { 82, 84, 78, 70, 60 }, noise = 99, wall = 2, trace = 'chip', price = 130, wear = 1.8 },
  crossbow = { { 'Арбалет', 'Crossbow' }, ammo = 'parts', mag = 1, dmg = { 7, 7, 6, 5, 3 }, acc = { 88, 86, 78, 66, 50 }, noise = 1, wall = 0, trace = 'chip', price = 70, wear = .8 },
}
-- what a thing is for, in a few words
G.ABOUT = {
  machete = { 'Тихо. Рубит ящики и мебель с удара', 'Quiet. Cuts crates and furniture at a blow' }, cleaver = { 'Тихий и точный, бьёт сильнее ножа', 'Quiet and sure, hits harder than the knife' },
  crowbar = { 'Тихо отжимает запертые двери', 'Prises locked doors open without noise' }, axe = { 'Самый сильный удар. Рубит ящики', 'The hardest blow. Splits crates' }, pickaxe = { 'Быстро ломает треснувшие стены', 'Breaks cracked walls quickly' },
  snub = { '9 мм. Вблизи. Почти не изнашивается', '9 mm. Close range. Hardly wears' }, revolver = { '9 мм. Надёжный, осечки редки', '9 mm. Reliable, seldom misfires' }, silenced = { '9 мм. Выстрел почти не слышен', '9 mm. The shot is hardly heard' },
  flare = { '12 к. Отбрасывает врага', '12 ga. Knocks the enemy back' }, smg = { '9 мм. Очередь: 3 патрона', '9 mm. A burst of 3 rounds' }, drum = { '9 мм. Очередь: 5 патронов', '9 mm. A burst of 5 rounds' },
  lever = { '7,62. Точный на любой дистанции', '7.62. Accurate at any range' }, auto = { '7,62. Очередь: 2 патрона', '7.62. A burst of 2 rounds' }, crossbow = { 'Бесшумный. Стреляет прутками из деталей', 'Silent. Shoots rods made of parts' },
  hammer = { 'Удар по преграде рядом с тобой', 'Smash a nearby obstacle' },
  food = { 'Съесть: здоровье +4. Или отнести домой', 'Eat: health +4. Or take it home' }, water = { 'Выпить: здоровье +2. Или отнести домой', 'Drink: health +2. Or take it home' }, bandage = { 'Здоровье +3', 'Health +3' }, medkit = { 'Здоровье +8', 'Health +8' },
  meds = { 'Для больных на станции', 'For the sick at the station' }, parts = { 'Для ремонта и постройки', 'For repairs and building' }, elec = { 'Для постройки и приборов', 'For building and machines' }, rag = { 'Чистит оружие, которое в руках', 'Cleans the weapon in your hands' },
  token = { 'Деньги метро', 'Money of the metro' }, tea = { 'До завтра все проверки легче', 'Every check is easier until tomorrow' }, a9 = { 'Для пистолета', 'For the pistol' }, a12 = { 'Для двухстволки и дробовика', 'For the double-barrel and the pump gun' }, a7 = { 'Для винтовки', 'For the rifle' },
  filter = { 'Воздух на поверхности', 'Air for the surface' }, pick = { 'Открывает замки', 'Opens locks' }, book = { 'Для библиотеки', 'For the library' }, mask = { 'Без него наверх нельзя', 'You cannot go up without it' }, key = { 'Подходит к одной двери', 'Fits one door' }, coil = { 'Нужна дрезине', 'The trolley needs it' },
  serum = { 'Её ждут врачи', 'The medics wait for it' }, orders = { 'Его ждут военные', 'The military wait for it' }, seeds = { 'Из них вырастет огород', 'A garden will grow from them' }, tape = { 'Запись Голоса', 'A recording of the Voice' }, toy = { 'Кто-то обрадуется', 'Someone will be happy' },
}
G.ARMS = { 'knife', 'pistol', 'double', 'pump', 'rifle', 'axe', 'machete', 'crowbar', 'cleaver', 'pickaxe', 'revolver', 'snub', 'flare', 'silenced', 'smg', 'drum', 'lever', 'auto', 'crossbow' }
local SHORT = { rag = { 'Ветошь', 'Rags' }, a9 = { '9 мм', '9 mm' }, a12 = { '12 к.', '12 ga.' }, a7 = { '7,62', '7.62' }, filter = { 'Фильтр', 'Filter' }, tape = { 'Кассета', 'Tape' }, elec = { 'Электр.', 'Electr.' }, medkit = { 'Аптечка', 'First aid' }, mask = { 'Маска', 'Mask' }, toy = { 'Игрушка', 'Tram' }, coil = { 'Катушка', 'Coil' }, orders = { 'Приказ', 'Order' }, double = { 'Двухств.', 'Double' }, crowbar = { 'Ломик', 'Crowbar' }, snub = { 'Мал. рев.', 'Snub' }, silenced = { 'Тих. пист.', 'Silenced' }, smg = { 'Авт. ПП', 'SMG' }, drum = { 'ПП диск', 'Drum gun' }, lever = { 'Карабин', 'Carbine' }, auto = { 'Автомат', 'Rifle' }, pump = { 'Дробовик', 'Pump gun' } }
function G.short(id) return SHORT[id] or G.name(id) end -- where a picture stands beside the name
function G.name(id) return G.GUNS[id] and G.GUNS[id][1] or G.ITEMS[id][1] end

G.SKILLS = { 'force', 'shoot', 'mech', 'talk' }
G.SKILL = { force = { 'Сила', 'Strength' }, shoot = { 'Стрельба', 'Shooting' }, mech = { 'Механика', 'Mechanics' }, talk = { 'Разговор', 'Talking' } }
G.NEED = { 8, 20, 38, 62, 94, 135 }
-- one of two at levels 2, 4 and 6
G.PERKS = {
  force = { { 2, 'thick', { 'Толстая кожа', 'Thick skin' }, { 'Каждая рана в бою на 1 легче', 'Every wound in a fight is 1 lighter' }, 'porter', { 'Носильщик', 'Porter' }, { 'Ещё 2 места в рюкзаке', '2 more backpack slots' } },
    { 4, 'blade', { 'Тихий клинок', 'Silent blade' }, { 'Нож из засады бьёт вдвое', 'A knife from ambush does double damage' }, 'breaker', { 'Крушитель', 'Breaker' }, { 'Нож ломает дерево за один удар', 'Break wood with one knife strike' } },
    { 6, 'second', { 'Второе дыхание', 'Second wind' }, { 'Раз в день смертельная рана оставит 1 здоровья', 'Once a day a deadly wound leaves you 1 health' }, 'swift', { 'Вихрь', 'Whirlwind' }, { 'Убийство ножом не тратит ход', 'A kill with the knife takes no turn' } } },
  shoot = { { 2, 'steady', { 'Твёрдая рука', 'Steady hand' }, { 'Каждый выстрел точнее на 8 %', 'Every shot is 8 % more accurate' }, 'saver', { 'Бережливый', 'Thrifty' }, { 'Оружие изнашивается вдвое медленнее', 'Weapons wear half as fast' } },
    { 4, 'quick', { 'Скорый', 'Quick' }, { 'Зарядка не тратит ход', 'Reloading takes no turn' }, 'vital', { 'Точка', 'Vital spot' }, { 'Прицельный выстрел бьёт вдвое', 'An aimed shot does double damage' } },
    { 6, 'calm', { 'Спокойствие', 'Calm' }, { 'Осечек втрое меньше', 'Three times fewer misfires' }, 'hunter', { 'Охотник', 'Hunter' }, { 'Первый выстрел по врагу всегда в цель', 'The first shot at an enemy never misses' } } },
  mech = { { 2, 'scrap', { 'Разборщик', 'Scrapper' }, { 'Из ящиков больше деталей', 'More parts from crates' }, 'locks', { 'Медвежатник', 'Safecracker' }, { 'Отмычки не ломаются', 'Lockpicks do not break' } },
    { 4, 'bag', { 'Разгрузка', 'Load vest' }, { 'Ещё 4 места в рюкзаке', '4 more backpack slots' }, 'watch', { 'Хозяин', 'Caretaker' }, { 'База изнашивается вдвое медленнее', 'The base wears half as fast' } },
    { 6, 'gold', { 'Золотые руки', 'Golden hands' }, { 'Ремонт и постройка на треть дешевле', 'Repairs and building cost a third less' }, 'quiet', { 'Глушитель', 'Silencer' }, { 'Пистолет почти бесшумный', 'The pistol is almost silent' } } },
  talk = { { 2, 'barter', { 'Торг', 'Haggler' }, { 'Цены ниже на пятую часть', 'Prices are a fifth lower' }, 'ear', { 'Слушатель', 'Good listener' }, { 'Видны точные шансы вместо слов', 'You see exact chances, not words' } },
    { 4, 'heart', { 'Своё плечо', 'A shoulder' }, { 'Настроение базы падает вдвое медленнее', 'Base morale falls half as fast' }, 'fear', { 'Тяжёлый взгляд', 'Hard stare' }, { 'Раненый враг может сдаться', 'A wounded man may give up' } },
    { 6, 'leader', { 'Вожак', 'Leader' }, { 'Люди работают на уровень лучше', 'People work one level better' }, 'truth', { 'Прямота', 'Candour' }, { 'Правда всегда убедительна', 'The truth always convinces' } } },
}

-- who the hero was: a skill at level 2 with its perk, what is learnt faster, what comes hard
G.PASTS = { 'loader', 'guard', 'fitter', 'teacher' }
G.PAST = {
  loader = { { 'Грузчик', 'Loader' }, 'force', 'porter', 'talk', { 'Таскал{|а} ящики на Складской. Говорить не любил{|а}, поднимал{|а} молча.', 'Carried crates at Skladskaya. Never liked talking, lifted in silence.' } },
  guard = { { 'Охранник', 'Guard' }, 'shoot', 'steady', 'mech', { 'Стер{ёг|егла} кассы и сдавал{|а} нормативы в тире. Техники боится до сих пор.', 'Watched the ticket halls and passed the range tests. Still afraid of machines.' } },
  fitter = { { 'Слесарь', 'Fitter' }, 'mech', 'scrap', 'force', { 'Чинил{|а} эскалаторы по ночам. Спина сорвана, зато руки помнят всё.', 'Mended escalators by night. A bad back, but the hands remember everything.' } },
  teacher = { { 'Учитель', 'Teacher' }, 'talk', 'ear', 'shoot', { 'Двадцать лет объяснял{|а} литературу. Оружия в руках не держал{|а}.', 'Taught literature for twenty years. Never held a gun.' } },
}
function G.begin(id)
  local q, h = G.PAST[id], S.hero
  h.past = id; h[q[2]] = 2; h['x' .. q[2]:sub(1, 1)] = G.NEED[2]; h.pk[q[3]] = true; h.hp = G.maxhp()
end
local function gift(k) local q = G.PAST[S.hero.past or '']; return q and (q[2] == k and 1 or q[4] == k and -1) or 0 end
G.gift = gift

function G.new(seed)
  local s = { v = G.VERSION, seed = seed or 12345, day = 1, scene = 'intro', part = 1,
    hero = { hp = 12, force = 0, shoot = 0, mech = 0, talk = 0, xf = 0, xs = 0, xm = 0, xt = 0, pk = {}, bag = {}, hand = 'knife', air = 0 },
    base = { food = 14, water = 14, meds = 4, parts = 8, elec = 2, token = 12, mood = 55, mods = {}, folk = {}, store = {}, guns = {}, log = {} },
    rep = { home = 0, med = 0, mil = 0, trade = 0 }, cnt = {}, fl = {}, st = {}, books = {}, diary = {} }
  G.bind(s)
  return s
end

-- ---- chance: a generator of its own, kept in the save ----
function G.rnd(n) -- 1..n
  local x = S.seed & 0x7fffffff
  if x == 0 then x = 7919 end
  x = (x ~ x << 13) & 0x7fffffff; x = x ~ x >> 17; x = (x ~ x << 5) & 0x7fffffff
  S.seed = x
  return n and (x >> 4) % n + 1 or x
end
function G.luck(p) return G.rnd(100) <= p end
function G.pick(t) return t[G.rnd(#t)] end
function G.weighted(t) -- { { weight, thing }, ... }
  local sum = 0
  for _, e in ipairs(t) do sum = sum + max(0, floor(e[1])) end
  if sum < 1 then return end
  local r = G.rnd(sum)
  for _, e in ipairs(t) do r = r - max(0, floor(e[1])); if r <= 0 then return e[2] end end
end

-- ---- flags, counters, groups ----
function G.is(k) return S.fl[k] end
function G.set(k, v) S.fl[k] = v == nil and true or v or nil end
function G.count(k, n) S.cnt[k] = (S.cnt[k] or 0) + (n or 1) end
function G.cnt(k) return S.cnt[k] or 0 end
function G.rep(k, d) if d then S.rep[k] = clamp(S.rep[k] + d, -100, 100); G.say(d > 0 and { '{g}: отношение лучше', '{g}: they think better of you' } or { '{g}: отношение хуже', '{g}: they think worse of you' }, { g = G.GROUP[k] }) end return S.rep[k] end
G.GROUP = { home = { 'Библиотечная', 'Bibliotechnaya' }, med = { 'Врачи', 'Medics' }, mil = { 'Военные', 'Military' }, trade = { 'Торговцы', 'Traders' } }
G.news = {} -- short lines of what has just happened, shown to the player and forgotten
function G.say(t, p) G.news[#G.news + 1] = G.L(t, p) end
function G.diary(t) local d = S.diary; d[#d + 1] = { S.day, t }; if #d > 40 then table.remove(d, 1) end end

-- ---- character: not chosen but read from the counters, -100..100 ----
function G.trait(k)
  local c = G.cnt
  if k == 'mercy' then return clamp((c'spared' * 12 + c'helped' * 9 + c'tamed' * 10) - (c'killmen' * 11 + c'cruel' * 15), -100, 100) end
  if k == 'honest' then return clamp(c'truth' * 9 + c'kept' * 12 - c'lies' * 12 - c'stole' * 14, -100, 100) end
  if k == 'quiet' then local a, b = c'shots', c'turns'; return clamp(60 - floor(a * 900 / max(60, b)) + c'stealth' * 3, -100, 100) end
  if k == 'curious' then return clamp(c'notes' * 5 + c'secrets' * 10 + c'searched' - 20, -100, 100) end
end
G.PORTRAIT = { mercy = { { 'жёстк{ий|ая}', 'harsh' }, { 'милосердн{ый|ая}', 'merciful' } }, honest = { { 'лжив{ый|ая}', 'deceitful' }, { 'честн{ый|ая}', 'honest' } }, quiet = { { 'шумн{ый|ая}', 'loud' }, { 'тих{ий|ая}', 'quiet' } }, curious = { { 'прям{ой|ая}', 'direct' }, { 'любопытн{ый|ая}', 'curious' } } }
function G.portrait()
  local out = {}
  for _, k in ipairs { 'mercy', 'honest', 'quiet', 'curious' } do
    local v = G.trait(k)
    if v >= 25 then out[#out + 1] = G.L(G.PORTRAIT[k][2]) elseif v <= -25 then out[#out + 1] = G.L(G.PORTRAIT[k][1]) end
  end
  return #out > 0 and table.concat(out, ', ') or G.L { 'пока непонятн{ый|ая}', 'hard to read so far' }
end

-- ---- skills ----
local X = { force = 'xf', shoot = 'xs', mech = 'xm', talk = 'xt' }
G.waiting = {} -- perks to choose: { skill, index }
function G.lvl(k) return S.hero[k] end
function G.xp(k, n)
  local h = S.hero
  if n < 1 then return end
  local g = gift(k)
  if g ~= 0 then n = n * (g > 0 and 3 or 1) + (h.half or 0); h.half = n % 2; n = n // 2; if n < 1 then return end end -- half as much again, or only a half
  h[X[k]] = h[X[k]] + n
  if G.got and G.got[1] == k then n = n + G.got[2] end
  G.got = { k, n } -- for the screen: what the last action has taught
  while h[k] < 6 and h[X[k]] >= G.NEED[h[k] + 1] do
    h[k] = h[k] + 1
    G.say({ '{s}: уровень {n}', '{s}: level {n}' }, { s = G.SKILL[k], n = h[k] })
    G.diary(k .. ':' .. h[k])
    if h[k] % 2 == 0 then h.due = h.due or {}; h.due[#h.due + 1] = k .. ':' .. h[k] // 2 end
  end
end
function G.weakest() local best; for _, k in ipairs(G.SKILLS) do if S.hero[k] < 6 and (not best or S.hero[X[k]] < S.hero[X[best]]) then best = k end end return best or 'talk' end
function G.next_xp(k) local h = S.hero; return h[X[k]], G.NEED[h[k] + 1] end
function G.perk(k) return S.hero.pk[k] end

-- a check: chance in percent; extra: a bonus of the place, the group or the character
function G.chance(k, hard, extra)
  return clamp(45 + 12 * (S.hero[k] - hard) + (S.fl.fresh == S.day and 10 or 0) + (gift(k) < 0 and -10 or 0) + (extra or 0), 5, 95)
end
function G.odds(p) if G.perk('ear') then return p .. ' %' end return G.L(p >= 80 and { 'почти наверняка', 'almost certain' } or p >= 60 and { 'скорее да', 'likely' } or p >= 40 and { 'пополам', 'even odds' } or p >= 20 and { 'вряд ли', 'unlikely' } or { 'почти безнадёжно', 'almost hopeless' }) end
function G.check(k, hard, extra)
  local p = G.chance(k, hard, extra)
  local ok = G.luck(p)
  G.xp(k, ok and 2 + max(0, hard) or 1)
  return ok
end

-- ---- health ----
function G.maxhp() return 12 + S.hero.force // 2 + (S.fl.scar and 2 or 0) + (S.base.mods.clinic and S.base.mods.clinic[1] or 0) end
function G.heal(n) local h = S.hero; local a = h.hp; h.hp = min(max(h.hp, G.maxhp()), h.hp + n); return h.hp - a end
function G.hurt(n) if S.dev and S.fl.god then return end; local h = S.hero; h.hp = max(0, h.hp - n); G.count('wounds', n) end
function G.rested() S.fl.fresh = S.day end -- tea or an armchair: every check is easier till the end of the day

-- ---- the backpack: slots { id, n } or a weapon { id, condition, loaded } ----
function G.room() return (S.dev and 27 or 12) + (G.perk('bag') and 4 or 0) + (G.perk('porter') and 2 or 0) end
function G.trial() -- the mode for a look around: everything is there and nothing runs out
  S.dev = true; S.fl.god = true
  local h, b = S.hero, S.base
  h.force, h.shoot, h.mech, h.talk, h.xf, h.xs, h.xm, h.xt = 6, 6, 6, 6, 135, 135, 135, 135
  for _, list in pairs(G.PERKS) do for _, q in ipairs(list) do h.pk[q[2]] = true; h.pk[q[5]] = true end end
  h.air = 120; h.bag = {}
  for _, id in ipairs(G.ARMS) do if id ~= 'knife' then G.give(id, G.GUNS[id].mag, 100) end end
  for _, e in ipairs { { 'a9', 24 }, { 'a12', 16 }, { 'a7', 12 }, { 'medkit', 2 }, { 'bandage', 5 }, { 'food', 5 }, { 'water', 5 }, { 'filter', 3 }, { 'pick', 5 }, { 'rag', 5 }, { 'parts', 8 }, { 'mask', 1 } } do G.give(e[1], e[2]) end
  h.hand = 'pistol'
  for _, k in ipairs { 'food', 'water', 'meds', 'parts', 'elec', 'token' } do b[k] = 99 end
  b.mood = 80; h.hp = G.maxhp()
end
function G.has(id, n)
  local t = 0
  for _, s in ipairs(S.hero.bag) do if s[1] == id then t = t + (G.GUNS[id] and 1 or s[2]) end end
  if n then return t >= n end
  return t
end
function G.own(id) for _, s in ipairs(S.hero.bag) do if s[1] == id then return s end end end
function G.gun(id) return G.GUNS[id] and G.GUNS[id].ammo and G.own(id) or nil end -- what is loaded and cleaned; an axe is not
function G.give(id, n, c) -- returns how many did not fit
  local bag = S.hero.bag
  if G.GUNS[id] then
    if G.own(id) then S.base.store.parts = (S.base.store.parts or 0); return 1 end
    if #bag >= G.room() then return 1 end
    bag[#bag + 1] = { id, c or 60, n or 0 }
    if S.hero.hand == 'knife' and G.GUNS[id].ammo then S.hero.hand = id end
    return 0
  end
  local stack = G.ITEMS[id][2]
  for _, s in ipairs(bag) do if s[1] == id and n > 0 then local k = min(n, stack - s[2]); s[2] = s[2] + k; n = n - k end end
  while n > 0 and (#bag < G.room() or G.ITEMS[id][4] == 'key') do local k = min(n, stack); bag[#bag + 1] = { id, k }; n = n - k end
  return n
end
local FREE = { parts = true, a9 = true, a12 = true, a7 = true, filter = true, pick = true, rag = true, bandage = true, medkit = true } -- never run out in the mode for a look around
function G.take(id, n)
  n = n or 1
  if G.has(id) < n then return false end
  if S.dev and FREE[id] then return true end
  local bag = S.hero.bag
  for i = #bag, 1, -1 do
    local s = bag[i]
    if s[1] == id and n > 0 then
      if G.GUNS[id] then table.remove(bag, i); n = 0; if S.hero.hand == id then S.hero.hand = 'knife' end
      else local k = min(n, s[2]); s[2] = s[2] - k; n = n - k; if s[2] == 0 then table.remove(bag, i) end end
    end
  end
  return true
end
-- what the hero can pay with: the pocket and, at home, the store
local RES = { food = true, water = true, meds = true, parts = true, elec = true, token = true }
G.RES = RES
function G.stock(id) if RES[id] then return S.base[id] end return S.base.store[id] or 0 end
function G.put(id, n) if RES[id] then S.base[id] = max(0, S.base[id] + n) else S.base.store[id] = max(0, (S.base.store[id] or 0) + n); if S.base.store[id] == 0 then S.base.store[id] = nil end end end

function G.use(id) -- something eaten, bandaged, cleaned; returns a line or nil when it makes no sense
  local h = S.hero
  if not G.has(id, 1) then return end
  if id == 'food' then if h.hp >= G.maxhp() then return nil, { 'Ты не голод{ен|на}', 'You are not hungry' } end; G.take(id); G.heal(4); G.count('ate'); return { 'Поел. Здоровье +4', 'You eat. Health +4' }
  elseif id == 'water' then if h.hp >= G.maxhp() then return nil, { 'Пить не хочется', 'You are not thirsty' } end; G.take(id); G.heal(2); return { 'Попил. Здоровье +2', 'You drink. Health +2' }
  elseif id == 'tea' then if S.fl.fresh == S.day then return nil, { 'Ты и так бодр', 'You are fresh enough' } end; G.take(id); G.rested(); return { 'Чай. До завтра всё даётся легче', 'Tea. Everything is easier until tomorrow' }
  elseif id == 'bandage' then if h.hp >= G.maxhp() then return nil, { 'Раны не беспокоят', 'No wounds to bandage' } end; G.take(id); G.heal(3); return { 'Перевязал рану. Здоровье +3', 'Bandaged. Health +3' }
  elseif id == 'medkit' then if h.hp >= G.maxhp() then return nil, { 'Раны не беспокоят', 'No wounds to treat' } end; G.take(id); G.heal(8); return { 'Аптечка. Здоровье +8', 'First aid. Health +8' }
  elseif id == 'filter' then if h.air > 90 then return nil, { 'Фильтр ещё свежий', 'The filter is still fresh' } end; G.take(id); h.air = 120; return { 'Новый фильтр', 'A fresh filter' }
  elseif id == 'rag' then
    local g = G.gun(h.hand)
    if not g then return nil, { 'Возьми в руки оружие, которое чистишь', 'Hold the weapon you want to clean' } end
    if g[2] >= 80 then return nil, { 'Оружие и так чистое', 'The weapon is clean enough' } end
    G.take(id); g[2] = min(80, g[2] + 15 + 3 * h.mech); G.xp('mech', 1); G.count('cleaned'); return { 'Почистил оружие', 'The weapon is clean' }
  end
end
function G.usable(id) return G.ITEMS[id] and G.ITEMS[id][4] == 'use' end
function G.condition(c) return G.L(c >= 80 and { 'как новое', 'like new' } or c >= 60 and { 'хорошее', 'good' } or c >= 40 and { 'потёртое', 'worn' } or c >= 20 and { 'плохое', 'poor' } or { 'на грани', 'failing' }) end

-- ---- prices ----
function G.price(id, buy)
  local p = G.GUNS[id] and G.GUNS[id].price or G.ITEMS[id][3]
  local k = 100 - 3 * S.hero.talk - (G.perk('barter') and 20 or 0) - floor(S.rep.trade / 5) - (S.fl.reader and 5 or 0)
  if G.GUNS[id] then k = k - 5 * S.hero.shoot end
  k = clamp(k, 45, 150)
  if buy then return max(1, (p * k + 50) // 100) end
  return max(p > 0 and 1 or 0, p * (200 - k) // 250)
end

-- ---- books of the reader's own library: titles only, small pleasant things ----
G.CLASSICS = { { { 'Остров сокровищ', 'Treasure Island' }, { 'Р. Л. Стивенсон', 'R. L. Stevenson' } }, { { 'Робинзон Крузо', 'Robinson Crusoe' }, { 'Д. Дефо', 'D. Defoe' } }, { { 'Двадцать тысяч лье под водой', 'Twenty Thousand Leagues Under the Sea' }, { 'Ж. Верн', 'J. Verne' } },
  { { 'Мёртвые души', 'Dead Souls' }, { 'Н. В. Гоголь', 'N. V. Gogol' } }, { { 'Путешествия Гулливера', 'Gulliver\'s Travels' }, { 'Дж. Свифт', 'J. Swift' } }, { { 'Машина времени', 'The Time Machine' }, { 'Г. Уэллс', 'H. G. Wells' } }, { { 'Записки охотника', 'A Sportsman\'s Sketches' }, { 'И. С. Тургенев', 'I. S. Turgenev' } } }
G.library = nil -- { { title, author, status, percent, id }, ... } while the app runs; never saved
function G.a_book(status) -- a book of the player, or a classic when there is none or it is turned off
  local t = {}
  if G.library and not S.fl.nobooks then for _, b in ipairs(G.library) do if not status or b[3] == status then t[#t + 1] = b end end end
  if #t > 0 then return t[G.rnd(#t)], true end
  if status then return end
  local c = G.pick(G.CLASSICS)
  return { G.L(c[1]), G.L(c[2]), 'unread', 0 }, false
end
return G
