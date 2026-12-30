-- "Last Station": screens and flow. The rules live in game, raid and base; the stations in st_*.
local G, P, R, B, V, U, T, X = require('game'), require('place'), require('raid'), require('base'), require('view'), require('ui'), require('story'), require('lang')
local VERSION = '0.18.0' -- the same as in manifest.json: tools/build.py checks it
local L = G.L
local ctx, S, screen, stack, fx, fx_timer
local page, sel, comic, talk, deal, card, report = 1, nil, nil, nil, nil, nil, nil
local note
local go, show_view, talk_open, morning, profile
local bagChanged
local signs -- plates over the doors and the way to the aim, for the raid screen
local box, label, text, button, head = U.box, U.label, U.text, U.button, U.head

G.NAMES = { sklad = { 'Складская', 'Skladskaya' }, rechnaya = { 'Речная', 'Rechnaya' }, uzlovaya = { 'Узловая', 'Uzlovaya' }, klinika = { 'Клиническая', 'Klinicheskaya' }, botanika = { 'Ботаническая', 'Botanicheskaya' }, kazarma = { 'Казарменная', 'Kazarmennaya' },
  arsenal = { 'Арсенальная', 'Arsenalnaya' }, zarechnaya = { 'Заречная', 'Zarechnaya' }, prospekt = { 'Проспект', 'The Avenue' }, depo = { 'Депо', 'The Depot' }, konechnaya = { 'Конечная', 'Last Station' } }

local saveIds={}
for id in pairs(G.NAMES) do saveIds[id]=true end
for id in pairs(require('surface').stairs) do saveIds['yard_'..id]=true end
-- ---- keeping the game: the state holds the current station only, the others lie in files ----
local function read(name)
  if not ctx.storage then return end
  local raw = ctx.storage:read(name)
  local t = raw and ctx.json:decode(raw)
  if t and S and t.run == S.run then return t end
end
local function write(name, t)
  if not ctx.storage then return end
  t.run = S.run
  local s = ctx.json:encode(t)
  return s and ctx.storage:write(name, s)
end
local function own(name) return (S and S.dev and 'dev-' or '') .. name end -- the look-around mode keeps its files apart
function P.fetch(id) local t = read(own('st-' .. id .. '.json')); if t then t.run = nil; return t end end
function P.store(id, st) write(own('st-' .. id .. '.json'), st); st.run = nil end
local function save() V.tidy(); if S and S.raid then P.keep() end; ctx:save_state() end
local function dawn() -- a copy of the morning: to come back to when nobody comes for the hero
  V.drop() -- the whole game in one string: the pictures must not be in its way
  local all = {}
  for id in pairs(saveIds) do if S.fl['been_' .. id] then all[id] = P.fetch(id) end end
  write(own('dawn.json'), { g = S, st = all })
end
local function back_to_dawn()
  local t = read(own('dawn.json'))
  if not t then return false end
  ctx.state.g = t.g; S = t.g; G.bind(S)
  for id in pairs(saveIds) do if t.st[id] then P.store(id, t.st[id]) elseif ctx.storage:exists(own('st-' .. id .. '.json')) then ctx.storage:remove(own('st-' .. id .. '.json')) end end
  return true
end
local function keep() if R.p then save() else ctx:save_state() end end -- a choice of the player is kept at once
local function opt(k, v) local o = ctx.state.opts; if v ~= nil then o[k] = v; keep() end; return o[k] end
local function load_books()
  G.library = nil
  if not opt('books') or not ctx.capabilities.reader or not ctx.reader then return end
  local ok, r = pcall(function() return ctx.reader.library and ctx.reader:library({ limit = 50, sort = 'recent' }) end)
  local list = ok and r and r.books
  if not list then ok, list = pcall(function() return ctx.reader:books() end); if not ok then return end end
  local t = {}
  for _, b in ipairs(list or {}) do
    if b.title and b.title ~= '' then
      local s = b.title
      if utf8.len(s) and utf8.len(s) > 48 then s = s:sub(1, utf8.offset(s, 46) - 1) .. '...' end
      t[#t + 1] = { s, b.author or '', b.status or (b.finished and 'finished' or (b.percent or 0) > 0 and 'reading' or 'unread'), b.percent or 0, b.id }
    end
  end
  G.library = #t > 0 and t or nil
end

local FACES = { 'face_hero', 'face_hero_m1', 'face_hero_f1', 'face_hero_f2', 'face_hero_m2' } -- the moods are the same names with _glad, _grim, _fear
local function hero_face(mood) -- fear when nearly dead, a frown after many killed people, a smile when all is well at home
  local h = S.hero
  local f = h.face or FACES[1]
  mood = mood or h.hp * 3 <= G.maxhp() and 'fear' or G.cnt('killmen') >= 5 and 'grim' or S.base.mood >= 70 and 'glad'
  return mood and f .. '_' .. mood or f
end
-- ---- flow ----
local function stop_fx() fx = nil; if fx_timer then fx_timer:cancel(); fx_timer = nil end end
local function start_fx(name)
  stop_fx(); fx = name
  ctx:defer_full_refresh(2500)
  fx_timer = ctx:after(360, function(c)
    fx,fx_timer=nil,nil
    if screen=='raid' and R.p then show_view() end
    c:invalidate()
  end)
end
function show_view()
  local look=R.view()
  if fx and V.has('hand_strike_'..fx) then look.hand='hand_strike_'..fx end
  look.transient=fx
  local t=S.dev and ctx.clock:millis()
  V.show(look)
  if t then V.stats.render=(ctx.clock:millis()-t)&0x7FFFFFFF end
  V.striking=fx~=nil
  local q=require('signs')
  local list,way=q.plates(R.p.x,R.p.y,R.p.d)
  signs={list=list,way=way}
end
function go(s, p) screen = s; page = p or 1; sel = nil; if s == 'raid' then show_view() elseif s == 'title' then V.picture(L { 'c_title', 'c_title_en' }) elseif s == 'base' then B.picture() elseif s == 'mod' then B.near(card) elseif s == 'dead' then V.picture('c_dead') end end
local function push(s, p)
  sel = nil
  if s=='bag' then bagChanged=false end
  if s=='hero' then V.picture(hero_face()) elseif s=='line' then V.picture('districts'); V.post('post_'..T.focus()) elseif s=='map' then V.picture('grid') end
  stack[#stack + 1] = { screen, page }; screen = s; page = p or 1; sel = nil end
local function pop()
  local t = table.remove(stack)
  if not t then return go(S and S.scene == 'base' and 'base' or 'title') end
  -- The local map uses the small layer. It never changes the raid or its image.
  if (screen=='map' or screen=='bag' and not bagChanged) and t[1]=='raid' and not V.striking then screen,page,sel='raid',t[2],nil
  else go(t[1],t[2]) end
end
local function strip(list, after) comic = { list = list, at = 1, after = after }; screen = 'comic'; V.picture(list[1][1]) end

local WHO = { hero = { 'Ты', 'You' }, foma = { 'Фома', 'Foma' }, kornev = { 'Корнев', 'Kornev' }, ilina = { 'Ильина', 'Ilina' }, shram = { 'Шрам', 'Scar' }, guard = { 'Постовой', 'Sentry' }, raider = { 'Мародёр', 'Raider' }, folk = { 'Прохожий', 'Passer-by' }, folk2 = { 'Женщина', 'Woman' } }
-- a talk: node = { who, t, p, pic, o = { { t, c, k, f, to, no, why, trade } } }
function talk_open(node, after)
  if type(node) == 'function' then node = node() end
  if node == nil then local f = talk and talk.after or after; talk = nil; if f then f() end; return end
  local keep = after or talk and talk.after
  if node.exit or node.ending then talk = nil; if node.ending then return T.finish() end; return T.leave(node.exit) end
  if node.f then node.f() end
  local o = node.o
  if not o or #o == 0 then o = { { t = { 'Дальше', 'Go on' } } } end
  local list = {}
  for _, q in ipairs(o) do
    local e = { q = q, on = not q.c or not not q.c() }
    if q.k then e.p = q.truth and G.perk('truth') and 100 or G.chance(q.k[1], q.k[2], q.k[3]) end
    list[#list + 1] = e
  end
  local t = node.t
  if type(t) == 'function' then t = t() end
  talk = { node = node, t = L(t, node.p), list = list, after = keep, p = node.p }
  screen = 'talk'
  if node.pic and V.has(node.pic) then talk.pic = node.pic; V.picture(node.pic) elseif node.who then
    local pic, f = 'face_' .. node.who, S and S.base.folk and S.base.folk[node.who]
    local m = node.face or f and (f.op >= 45 and 'glad' or f.op <= -15 and 'grim') or nil
    if node.who == 'hero' then pic = hero_face(node.face); m = nil end
    if m and V.has(pic .. '_' .. m) then pic = pic .. '_' .. m end
    talk.pic = pic; V.picture(pic)
  end
end
local function choose(i)
  local e = talk.list[i]
  if not e or not e.on then return end
  local q, p = e.q, talk.p
  local after = talk.after
  G.count('answers')
  local nxt
  if q.k then
    local ok = q.truth and G.perk('truth') or G.check(q.k[1], q.k[2], q.k[3])
    if ok then if q.f then q.f() end; nxt = q.to; if type(nxt) == 'function' then nxt = nxt() end
    else nxt = q.no; if type(nxt) == 'function' then nxt = nxt() end; nxt = nxt or { t = { 'Не вышло.', 'It did not work.' } } end
  else if q.f then q.f() end; nxt = q.to; if type(nxt) == 'function' then nxt = nxt() end end
  if q.trade then talk = nil; deal = { after = after }; screen = 'trade'; page = 1; sel = nil; return end
  if nxt and not nxt.p then nxt.p = nxt.exit == nil and p or nil end
  if nxt then talk_open(nxt, after) else talk = nil; if after then after() end end
end
local function perks_due() local d = S.hero.due; return d and #d > 0 end
local function after_raid_talk() R.after(); if S.hero.hp <= 0 then return T.fall() end; if perks_due() then stack = {}; screen = 'perk'; return end; go('raid') end

local function unload() -- at home the backpack is emptied into the store: weapons and keys stay with the hero
  local bag, keep = S.hero.bag, {}
  for _, s in ipairs(bag) do if G.GUNS[s[1]] or G.ITEMS[s[1]][4] == 'key' then keep[#keep + 1] = s else G.put(s[1], s[2]) end end
  S.hero.bag = keep
end
function morning(rest) -- a day goes by: the report, then perhaps an event
  report = { day = B.day(rest), lines = {} }
  local node = B.event()
  for _, s in ipairs(G.news) do report.lines[#report.lines + 1] = s end
  G.news = {}
  report.node = node
  S.scene = 'base'; stack = {}
  screen = 'report'; save()
end
function T.home(how) -- back from a trip
  if S.raid then R.leave(); V.drop() end
  unload(); if how ~= 'fallen' then G.count('returns') end
  morning(false)
  if how == 'fallen' then table.insert(report.lines, 1, L { 'Тебя нашли в тоннеле и принесли домой. Часть вещей пропала.', 'They found you in the tunnel and carried you home. Some things are lost.' }) end
end
function T.leave(e) -- through a gate
  if e.exit == 'gates' then -- the end of the first evening
    S.raid = nil; S.st = {}; R.bind(); V.drop()
    B.start()
    if not S.fl.tasya then S.base.folk.tasya.op = -5 end
    if S.fl.cart then S.base.mood = S.base.mood + 5; S.base.folk.gleb.op = 45 end
    if S.fl.hinge then S.base.folk.mark.op = 25; S.base.mods.power[2] = 75 end
    S.base.mods.water[2] = 35; S.hero.hp = G.maxhp()
    unload(); S.day = 1
    S.base.store.bandage = (S.base.store.bandage or 0) + 2; S.base.store.rag = 1; S.base.store.tea = 1; S.base.store.pick = 1
    strip(T.GATES, function()
      S.scene = 'base'; stack = {}; save()
      talk_open({ who = 'gleb', t = { '«Фильтр садится, и Голос молчит. Наверное, это не связано. А если связано?» Глеб Петрович разворачивает карту линии. «Начни со Складской. Там еда и детали, и дорога дальше».', '"The filter is failing and the Voice is silent. Perhaps the two are not connected. And if they are?" Gleb Petrovich unfolds the map of the line. "Start with Skladskaya. There is food, there are parts, and the way on."' }, o = { { t = { 'Собираюсь', 'I will get ready' } } } }, function() go('base') end)
    end)
  elseif e.exit == 'base' then R.leave(); V.drop(); S.scene = 'base'; stack = {}; save(); go('base')
  elseif e.exit == 'home' then T.home()
  else
    if (e.stairs or e.exit=='prospekt') and S.hero.air<=0 then G.use('filter') end
    R.leave(); V.drop(); local first = R.go(e.exit, e.at); save()
    if e.ride then return strip(T.RIDE, function() go('raid') end) end
    if e.exit == 'prospekt' and first then return strip(T.CITY, function() go('raid') end) end
    go('raid')
  end
end
function T.fall() -- the hero is down
  local d = S.raid and S.raid.id
  R.leave(); V.drop()
  if B.fallen() then S.fl.fell = d; T.home('fallen') else S.scene = 'dead'; V.picture('c_dead'); screen = 'dead'; save() end
end
function T.finish()
  local k = S.ending
  if S.raid then R.leave(); V.drop() end
  S.scene = 'end'; save()
  local list = { T.last(k) }
  strip(list, function() V.picture(L { 'c_title', 'c_title_en' }); screen = 'epilogue'; page = 1 end)
end

local function new_game()
  local seed = (ctx.clock:millis() ~ 0x5bd1e9) & 0x7fffffff
  local t = ctx.clock:now()
  if t and t.epoch_sec then seed = (seed ~ t.epoch_sec) & 0x7fffffff end
  S = G.new(seed); S.run = seed; ctx.state.g = S
  if ctx.storage then for id in pairs(saveIds) do if ctx.storage:exists(own('st-' .. id .. '.json')) then ctx.storage:remove(own('st-' .. id .. '.json')) end end end
  S.fl.nobooks = not opt('books') or nil
  stack = {}; V.gallery(FACES); go('face')
end
local function look_around(on) -- the real story waits in a file; without that file nothing is started
  if not ctx.storage then return end
  if on then
    if S and not S.dev then S.kept = nil; if not write('real.json', S) then note = L { 'Не удалось отложить сохранение', 'The save could not be put aside' }; return end elseif not S and ctx.storage:exists('real.json') then ctx.storage:remove('real.json') end
    local t = ctx.clock:now()
    local seed = ((t and t.epoch_sec or 77) ~ 0x2bd1e9) & 0x7fffffff
    S = G.new(seed); S.run = seed; S.dev = true; ctx.state.g = S
    for id in pairs(saveIds) do if ctx.storage:exists(own('st-' .. id .. '.json')) then ctx.storage:remove(own('st-' .. id .. '.json')) end end
    R.bind(); B.start(); for id in pairs(B.FOLK) do B.join(id, true) end
    for _, k in ipairs(B.MODS) do S.base.mods[k] = { 3, 100 } end
    G.trial(); S.day = 5; S.scene = 'base'; G.news = {}; stack = {}; save(); go('base')
  else
    local raw = ctx.storage:read('real.json')
    local t = raw and ctx.json:decode(raw)
    S = type(t) == 'table' and t.v == G.VERSION and t or nil
    ctx.state.g = S; if S then G.bind(S) end
    R.p = nil; stack = {}; ctx:save_state(); if raw then ctx.storage:remove('real.json') end; go('title')
  end
end
local function resume()
  G.bind(S)
  stack = {}
  if S.raid then R.bind(); go('raid') elseif S.scene == 'intro' then new_game() elseif S.scene == 'dead' then V.picture('c_dead'); screen = 'dead' elseif S.scene == 'end' then T.finish() else go('base') end
end

-- ---- the title, settings, help ----
local D, C = {}, {} -- what every screen draws; what every screen does with a command
function D.title()
  U.image(V.picture(L { 'c_title', 'c_title_en' }), 0, 0, { x = 0, y = 0, w = 480, h = 480 })
  local has = S ~= nil
  if S and S.dev then box(90, 436, 300, 36, 0); label(96, 454, 288, L { 'Режим осмотра', 'Look-around mode' }, 23, 'center', 15, true) end
  U.poly({ 0, 474, 480, 474, 480, 478, 0, 478 })
  button(12, 488, 456, 84, L(has and { 'Продолжить', 'Continue' } or { 'Новая игра', 'New game' }), has and 'go' or 'new', 'dark', nil, 40)
  if S and S.dev then button(12, 574, 456, 66, L { 'Закончить осмотр', 'Leave this mode' }, 'devoff') elseif has then button(12, 574, 456, 66, L { 'Новая игра', 'New game' }, 'ask') else button(12, 574, 456, 66, L { 'Как играть', 'How to play' }, 'help') end
  button(12, 642, 228, 66, X.name(), 'langs'); button(240, 642, 228, 66, L(U.light and { 'Тёмная тема', 'Dark theme' } or { 'Светлая тема', 'Light theme' }), 'light')
  button(12, 712, 228, 66, L { 'Настройки', 'Settings' }, 'settings'); button(240, 712, 228, 66, L { 'Выйти', 'Quit' }, 'quit')
end
function C.title(k)
  if k == 'go' then resume() elseif k == 'devoff' then look_around(false) elseif k == 'new' then new_game() elseif k == 'ask' then push('ask') elseif k == 'langs' or k == 'settings' then push(k) elseif k == 'light' then opt(k, not opt(k)); U.light = opt(k) == true elseif k == 'help' then push('help') elseif k == 'quit' then save(); ctx:quit() end
end
function D.ask()
  text(30, 240, 420, 130, L { 'Начать заново? Текущая история пропадёт.', 'Start again? The current story will be lost.' }, 30, 'center', 'middle')
  button(20, 420, 440, 84, L { 'Начать заново', 'Start again' }, 'new', 'dark'); button(20, 512, 440, 84, L { 'Отмена', 'Cancel' }, 'back')
end
function C.ask(k) if k == 'new' then stack = {}; new_game() end end
local function switch(y, s, about, on, cmd)
  box(12, y, 456, 76, 15, 2, 12); label(28, y + 26, 330, s, 23, 'left', 15, true); label(28, y + 54, 330, about, 18)
  box(384, y + 22, 64, 32, 15, not on and 2 or nil, 8); box(on and 420 or 390, y + 28, 22, 20, on and 0 or 15); U.zone(12, y, 456, 76, cmd)
end
function D.langs() -- every language by its own name
  head(L { 'Язык', 'Language' }, L { 'Назад', 'Back' })
  local two = #X.list > 9
  for i, q in ipairs(X.list) do
    local r = two and (i - 1) // 2 or i - 1
    button(two and 8 + (i - 1) % 2 * 232 or 8, 76 + r * (two and 58 or 76), two and 232 or 464, two and 58 or 76, q[2], 'lang', i == G.lang and 'dark' or nil, q[1], two and 23 or 30)
  end
end
function C.langs(k, a) if k == 'lang' then ctx.state.lang = X.set(ctx, a); keep(); pop() end end
function D.settings()
  head(L { 'Настройки', 'Settings' }, L { 'Назад', 'Back' })
  button(8, 68, 464, 66, L({ 'Язык: {l}', 'Language: {l}' }, { l = X.name() }), 'langs')
  button(8, 134, 232, 74, L { 'Тёмная тема', 'Dark theme' }, 'theme', not U.light and 'dark' or nil, false); button(240, 134, 232, 74, L { 'Светлая тема', 'Light theme' }, 'theme', U.light and 'dark' or nil, true)
  switch(212, L { 'Мои книги в игре', 'My books in the game' }, L { 'Названия из твоей библиотеки', 'Titles from your own library' }, opt('books'), 'books')
  switch(292, L { 'Крупный текст', 'Large text' }, L { 'В разговорах и записках', 'In talks and notes' }, opt('big'), 'big')
  switch(372, L { 'Вспышки', 'Flashes' }, L { 'Выстрелы и удары на экране', 'Shots and blows on the screen' }, opt('fx'), 'fx')
  button(8, 454, 464, 66, L { 'Как играть', 'How to play' }, 'help')
  button(8, 520, 464, 66, S and S.dev and L { 'Закончить осмотр', 'Leave this mode' } or L { 'Режим осмотра: всё открыто', 'Look around: all is open' }, S and S.dev and 'devoff' or 'dev')
  text(20, 606, 440, 170, note or L({ 'Конечная, версия {v}. Всё сохраняется само. Игра не выходит в сеть, а названия книг остаются на устройстве.', 'Last Station, version {v}. Everything is saved by itself. The game never goes online and book titles stay on the device.' }, { v = VERSION }), 20, 'center')
end
function C.settings(k, a)
  if k == 'langs' then push(k) elseif k == 'theme' then opt('light', a == true); U.light = a == true elseif k == 'help' then push('help') elseif k == 'dev' then note = nil; look_around(true) elseif k == 'devoff' then look_around(false)
  elseif k == 'books' then opt('books', not opt('books')); load_books(); if S then S.fl.nobooks = not opt('books') or nil end elseif k == 'big' or k == 'fx' then opt(k, not opt(k)) end
end
local function body_size() return opt('big') and 30 or 26 end
function D.help()
  local h = T.HELP[page]
  head(L(h[1]), L { 'Назад', 'Back' })
  text(24, 90, 432, 590, L(h[2]), body_size())
  label(160, 748, 160, page .. ' / ' .. #T.HELP, 23, 'center'); button(0, 710, 160, 80, L { 'Назад', 'Prev' }, 'prev'); button(320, 710, 160, 80, L { 'Дальше', 'Next' }, 'next', 'dark')
end
function C.help(k) if k == 'next' or k == 'down' then page = page % #T.HELP + 1 elseif k == 'prev' or k == 'up' then page = (page - 2) % #T.HELP + 1 end end

-- ---- who the hero was ----
function D.face()
  label(16, 46, 448, L { 'Кто ты?', 'Who are you?' }, 34, 'center', 15, true)
  U.image(V.gallery(FACES), 0, 90, { x = 0, y = 0, w = 480, h = 416 })
  for i = 1, #FACES do
    local x, y = (i - 1) % 3 * 160, 90 + (i - 1) // 3 * 208
    box(x, y, 160, 208, 15, 3); U.zone(x, y, 160, 208, 'face', i)
  end
  box(323, 301, 157, 202, 0); text(328, 306, 144, 184, L { 'Коснись лица', 'Touch a face' }, 23, 'center', 'middle')
  text(24, 524, 432, 200, L { 'Лицо ни на что не влияет: умения зависят от прошлого. Его выберешь на следующем экране.', 'The face changes nothing: your skills depend on who you were before. That is on the next screen.' }, 23, 'center', 'top')
end
function C.face(k, i) if k == 'face' then S.hero.face = FACES[i]; go('past') end end
function D.past()
  label(16, 30, 448, L { 'Кем ты был{|а} до сирены?', 'Who were you before the siren?' }, 30, 'center', 15, true)
  for i, id in ipairs(G.PASTS) do
    local q, y = G.PAST[id], 58 + (i - 1) * 184
    box(8, y, 464, 178, 15, 3, 12); U.zone(8, y, 464, 182, 'take', id)
    label(24, y + 24, 220, L(q[1]), 30, 'left', 15, true); label(244, y + 24, 212, L(G.SKILL[q[2]]) .. ' 2', 23, 'right', 15, true)
    text(24, y + 46, 432, 52, L(q[5]), 20)
    local perk; for _, p in ipairs(G.PERKS[q[2]]) do for n = 2, 5, 3 do if p[n] == q[3] then perk = p[n + 2] end end end
    label(24, y + 114, 432, '+ ' .. L(perk), 18)
    label(24, y + 136, 432, L { '+ Опыта в полтора раза больше', '+ Learnt half as fast again' }, 18)
    label(24, y + 158, 432, L { '- {s}: труднее, и опыт вдвое медленнее', '- {s}: harder, learnt at half speed', p = { s = G.SKILL[q[4]] } }, 18)
  end
end
function C.past(k, id)
  if k ~= 'take' then return end
  G.begin(id); strip(T.INTRO, function() R.go('intro'); save(); go('raid') end)
end

-- ---- comics ----
function D.comic()
  local e = comic.list[comic.at]
  U.image(V.picture(e[1]), 0, 0, { x = 0, y = 0, w = 480, h = 480 }); box(0, 478, 480, 3)
  text(24, 496, 432, 200, L(e[2]), body_size(), 'left', 'middle')
  button(240, 710, 240, 84, L { 'Дальше', 'Next' }, 'next', 'dark')
  if #comic.list > 1 then button(0, 710, 240, 84, L { 'Пропустить', 'Skip' }, 'skip') end
end
function C.comic(k)
  if k == 'next' or k == 'down' then comic.at = comic.at + 1 elseif k == 'up' then comic.at = math.max(1, comic.at - 1) elseif k == 'skip' then comic.at = #comic.list + 1 else return end
  if comic.at > #comic.list then local f = comic.after; comic = nil; f() else V.picture(comic.list[comic.at][1]) end
end

-- ---- a talk ----
local TRAIT = {}
function D.talk()
  local n = talk.node
  local y = 12
  if talk.pic then
    local img, h = V.picture(talk.pic)
    local face = talk.pic:sub(1, 5) == 'face_'
    local show = face and h or (#talk.list > 2 and 300 or 400)
    U.image(img, 0, 0, { x = 0, y = face and 0 or (h - show) // 2, w = face and 192 or 480, h = show })
    if face then
      local id = n.who
      local f = B.FOLK[id]
      U.poly({ 192, 0, 198, 0, 198, 190, 180, 208, 0, 208, 0, 203, 178, 203, 192, 188 })
      label(214, 40, 254, L(WHO[id] or f and f[1] or id), 34, 'left', 15, true)
      if f then text(214, 72, 254, 60, L(f[5]), 20) end
      if f and S and S.base.folk[id] then
        local o = S.base.folk[id].op
        label(214, 148, 254, L { 'К тебе: {x}', 'To you: {x}', p = { x = T.opinion(o) } }, 20); U.bar(214, 166, 220, 12, math.max(0, o + 100), 200)
      end
    else box(0, show, 480, 3) end
    y = show + 14
  end
  local bottom = 790 - #talk.list * 76
  text(20, y, 440, bottom - y - 8, talk.t, body_size(), 'left', talk.pic and 'top' or 'middle')
  for i, e in ipairs(talk.list) do
    local by = bottom + (i - 1) * 76
    button(8, by, 464, 76, nil, 'pick', i == 1 and e.on and 'dark' or not e.on and 'off' or nil, i)
    local ink = i == 1 and e.on and 0 or 15
    local s = L(e.q.t, talk.p)
    label(26, by + (e.p and 27 or e.on and 38 or 27), 428, s, 23, 'left', ink)
    if e.p then label(26, by + 54, 190, L(G.SKILL[e.q.k[1]]), 18, 'left', ink); label(220, by + 52, 234, G.odds(e.p), 20, 'right', ink, true)
    elseif not e.on then label(26, by + 54, 428, L(e.q.why or { 'пока недоступно', 'not available now' }), 18); U.shade(12, by + 8, 452, 60, 50, 0) end
  end
end
function C.talk(k, i) if k == 'pick' then choose(i) end end
function T.opinion(o) return o >= 50 and { 'предан', 'devoted' } or o >= 20 and { 'доверяет', 'trusts you' } or o >= -10 and { 'присматривается', 'is watching' } or o >= -40 and { 'обижен', 'is hurt' } or { 'не выносит', 'cannot stand you' } end

-- ---- the trip ----
local function news() if #G.news > 0 then note = table.concat(G.news, '. '); G.news = {} end end
local function progress(k) -- how much of the way to the next level is done
  local a, b = G.next_xp(k)
  local from = G.NEED[S.hero[k]] or 0
  if b then return a - from, b - from end
  return 1, 1
end
local function topbar(name,extra) -- over the station from above
  label(14,28,300,name,34,'left',15,true)
  if extra then box(300,11,106,34,15,nil,8);label(304,28,98,extra,20,'center',0,true) end
  U.sign('menu',446,28);U.zone(412,0,68,60,'menu')
  box(0,56,480,2)
end
local function pad(peace) -- five keys: forward is the main one
  for j,k in ipairs({'up','right','down','left'}) do
    local x,y=120+P.DX[j]*77,676+P.DY[j]*77
    local on=k=='up'
    box(x-37,y-37,74,74,15,not on and 2 or nil,14)
    local c=on and 0 or 15
    if k=='up' or k=='down' then
      local f=k=='up' and 1 or -1
      for _,dy in ipairs{-8,10} do U.poly({x-20,y+(dy+7)*f,x,y+(dy-11)*f,x+20,y+(dy+7)*f,x+20,y+(dy-2)*f,x,y+(dy-20)*f,x-20,y+(dy-2)*f},c) end
    else -- a turn on the spot: a bent arrow
      local f=k=='left' and -1 or 1
      U.poly({x-f*17,y+18,x-f*17,y-4,x-f*7,y-14,x+f*4,y-14,x+f*4,y-23,x+f*20,y-9,x+f*4,y+5,x+f*4,y-4,x-f*4,y-4,x-f*7,y-1,x-f*7,y+18},c)
    end
    U.zone(x-38,y-38,76,76,k)
  end
  local c=peace and 'bag' or 'wait'
  box(83,639,74,74,15,2,14);U.sign(c,120,676);U.zone(82,638,76,76,c)
end
local function plates(list) -- the names over the doors; a near one is more important than a far one
  local took={{0,0,480,74}}
  local function free(x,y,w,h)
    for _,q in ipairs(took) do if x<q[1]+q[3] and x+w>q[1] and y<q[2]+q[4] and y+h>q[2] then return false end end
    return true
  end
  for _,only in ipairs{true,false} do for i,q in ipairs(list) do if (q[4] or false)==only and i<=9 then
    local s=L(q[3])
    local w=math.min(330,U.width(s,20,true)+20)+(q[5] and 22 or 0)
    local x=math.max(4,math.min(476-w,q[1]-w//2))
    local y=math.max(76,q[2]-14)
    for _=1,3 do
      if free(x,y,w,30) then
        took[#took+1]={x-2,y-2,w+4,34}
        local ink,paper=q[4] and 0 or 15,q[4] and 15 or 0
        box(x-3,y-3,w+6,36,15-paper,nil,9);box(x,y,w,30,paper,nil,8)
        if paper==0 then box(x,y+27,w-8,3) end
        local a=q[5]
        label(x+9+(a and a<=0 and 20 or 0),y+14,w-18-(a and 20 or 0),s,20,'center',ink,true)
        if a then U.arrow(a>0 and x+w-16 or x+17,y+14,a==0 and 1 or a>0 and 2 or 4,9,ink) end
        break
      end
      y=y-33
      if y<74 then break end
    end
  end end end
end
local SIDES={{'С','N'},{'В','E'},{'Ю','S'},{'З','W'}}
local function compass(d,way) -- a strip as in the sights: the sides of the world and the mark of the aim
  box(128,40,224,30,0);U.poly({128,70,352,70,346,73,134,73})
  for i=-7,7 do if i%4~=0 then box(239+i*15,i%2==0 and 58 or 62,2,i%2==0 and 9 or 5) end end
  for j=-1,1 do label(240+j*60-16,54,32,L(SIDES[(d+j-1)%4+1]),j==0 and 28 or 20,'center',15,true) end
  if way then -- ahead under the strip, to the sides at the edges of the view, behind at the bottom
    local s=L{'Цель','Objective'}
    local w=U.width(s,20,true)
    if way==1 then U.poly({240,76,251,87,240,98,229,87},0);U.poly({240,78,249,87,240,96,231,87})
    elseif way==3 then box(18,376,w+44,32,0,nil,8);U.arrow(36,391,3,10);label(52,392,w+4,s,20,'left',15,true)
    else
      local x=way==2 and 480-w-42 or 0
      box(x,196,w+42,38,15);box(x,196,w+42,3,0);box(x,231,w+42,3,0)
      U.arrow(way==2 and 461 or 18,215,way,11,0);label(way==2 and x+8 or 34,215,w+4,s,20,'left',0,true)
    end
  end
end
function D.raid()
  local h=S.hero
  U.image(V.layer(),0,0,{x=0,y=0,w=480,h=416})
  if fx then U.effect(fx,0) end
  local peace=R.peace()
  local name=L((R.room()))
  local w=math.min(330,U.width(name,20,true)+30)
  U.poly({0,0,w+14,0,w-4,36,0,36},0);label(12,18,w-18,name,20,'left',15,true)
  for j,cmd in ipairs({'map','menu'}) do local x=374+(j-1)*54;box(x,0,50,46,0);U.sign(cmd,x+25,22);U.zone(x-4,0,56,62,cmd) end
  local enemy,n=R.aim()
  compass(R.p.d,signs and signs.way)
  if signs and not enemy then plates(signs.list) end
  local gun,g=G.gun(h.hand),G.GUNS[h.hand]
  local aim=enemy and gun and gun[3]>0 and not peace
  local hammer=R.can_hammer()
  box(0,416,480,3)
  -- what is happening: the enemy with a block for every point of health, or the last news, or the aim
  local wide=(aim or hammer) and 304 or 452
  local f,far,who,what=R.status()
  if f and not (note and #note>(wide<400 and 62 or 90)) then
    label(14,438,150,L(who),20,'left',15,true)
    U.bar(168,430,wide-150,14,f.hp,P.hp(f.k))
    text(14,447,wide,52,note or L(what)..'. '..L({'Шагов: {n}','Steps: {n}'},{n=far}),20,'left','middle')
  else local s = note or L(R.goal() or ''); text(14,422,wide,76,s,#s>(wide<400 and 110 or 180) and 18 or #s>(wide<400 and 70 or 118) and 20 or 23,'left','middle') end
  if aim then button(326,426,150,70,L{'Прицел','Aim'}..' '..R.accuracy(n,true)..'%','aimed',nil,nil,20)
  elseif hammer then button(326,426,150,70,L{'Кувалда','Hammer'},'hammer',nil,nil,20) end
  box(12,502,456,1)
  box(14,523,22,8);box(21,516,8,22)
  label(44,527,84,h.hp..'/'..G.maxhp(),23,'left',15,true)
  U.bar(130,517,108,20,h.hp,G.maxhp())
  local got=G.got
  local skill=got and got[1] or gun and 'shoot' or 'force'
  if R.outside() then label(262,527,96,L{'Фильтр','Air'},20,'left');label(360,527,104,tostring(h.air),23,'right',15,true)
  else
    label(250,527,148,L(G.SKILL[skill])..' '..(got and '+'..got[2] or h[skill]),20,'left',15,got~=nil)
    U.bar(404,517,64,20,progress(skill))
  end
  pad(peace)
  local a=R.act()
  local t=peace and 'map' or R.trigger()
  local title=peace and {'Карта','Map'} or t=='fire' and {'Огонь','Fire'} or t=='load' and {'Зарядить','Reload'} or {'Удар','Strike'}
  local plain=peace and a -- one filled card at a time says what to do now
  box(246,558,228,92,15,plain and 2 or nil,16);U.zone(242,554,238,98,t)
  if peace then U.sign('map',284,604,plain and 15 or 0);label(312,604,152,L(title),28,'left',plain and 15 or 0,true)
  else
    profile(h.hand,247,562,0)
    label(262,632,118,L(title),28,'left',0,true)
    if gun then label(370,632,94,gun[3]..'/'..G.has(g.ammo),28,'right',0,true) end
    if t=='fire' and R.can_load() then -- away from the trigger
      box(330,368,150,46,0);button(332,366,148,50,L{'Зарядить','Reload'},'load',nil,nil,20)
    end
  end
  -- the button of deeds has a place of its own: it does not become anything else and is dim when there is nothing to do
  local now=a and not enemy
  box(246,654,228,70,15,not now and (a and 2 or 1) or nil,14)
  U.sign('use',280,689,now and 0 or 15);label(306,689,160,L(a or {'Действие','Action'}),28,'left',now and 0 or 15,true)
  if a then U.zone(242,652,238,74,'act') else U.shade(250,658,220,62,50,0) end
  local function shortcut(x,key,s)
    box(x,728,112,64,15,2,12)
    U.sign(key,x+24,760);label(x+42,760,66,s,20,'center')
    U.zone(x-2,726,116,72,key)
  end
  shortcut(246,'bag',L{'Вещи','Bag'})
  if not peace and t~='hit' then shortcut(362,'hit',L{'Нож','Knife'}) else shortcut(362,'menu',L{'Меню','Menu'}) end
end
local function play(what)
  note = nil
  local ev = R.play(what)
  news()
  if opt('fx') then
    if ev.blast then start_fx('blast') elseif ev.loss and ev.by then start_fx(R.FOES[ev.by].gun and 'shot' or ev.by == 'rats' and 'rats' or 'claws') elseif ev.gun and not ev.jam then start_fx(ev.gun) end
  end
  if not note then
    if ev.kill then note = L({ '{n}: готов', '{n}: down' }, { n = ev.killName or R.FOES[ev.kill][1] }) elseif ev.hit then note = L({ 'Попадание: {n}', 'A hit: {n}' }, { n = ev.dmg }) elseif ev.miss then note = L { 'Мимо', 'Missed' }
    elseif ev.loss then note = L({ 'Тебя ранили: {n}', 'You are hurt: {n}' }, { n = ev.loss }) elseif ev.dodge then note = L { 'Мимо тебя!', 'It missed you!' } elseif ev.spotted then note = L { 'Тебя заметили', 'You are noticed' } elseif ev.wall and not ev.crate then note = L { 'След на стене', 'A mark on the wall' } end
    if ev.loss and (ev.kill or ev.hit) then note = note .. '. ' .. L({ 'Тебя ранили: {n}', 'You are hurt: {n}' }, { n = ev.loss }) end
  end
  if ev.dead then stop_fx(); return T.fall() end
  if ev.talk then
    if ev.talk.exit then stop_fx(); return T.leave(ev.talk.exit) end
    stop_fx(); talk = nil
    return talk_open(ev.talk, function() news(); after_raid_talk() end)
  end
  if R.p and not ev.bump then show_view() end
  if ev.turn then S.tick = (S.tick or 0) + 1; if S.tick % 8 == 0 then save() end end
  if perks_due() then screen = 'perk' end
end
local MOVES = { hammer=true, left = true, right = true, up = true, down = true, fire = true, aimed = true, hit = true, load = true, act = true, wait = true }
function C.raid(k)
  if MOVES[k] then play(k) elseif k == 'map' then push('map') elseif k == 'menu' then push('menu') elseif k == 'bag' then note = nil; push('bag') end
end

function C.map(k)
  if k=='zoom' or k=='next' then page=3-page end
end
local function stairs(cx,cy,c,r)
  for j=-1,1 do box(cx+j*r-r//2,cy-j*r,r,r,c) end
end
function D.map()
  local m,seen=P.m,P.seen
  local name,room=R.room()
  local near=page==1
  head(L(m.d.name),L{'Назад','Back'})
  label(330,31,136,P.share()..'%',28,'right',15,true)
  label(18,88,290,L(name),23,'left')
  button(306,64,170,50,L(near and {'Вся карта','Full map'} or {'Ближе','Zoom in'}),'zoom',nil,nil,20)
  local w,h=math.min(m.w,near and 11 or m.w),math.min(m.h,near and 11 or m.h)
  local k=near and 42 or math.min(460//w,462//h)
  local x1=math.max(0,math.min(m.w-w,R.p.x-w//2))
  local y1=math.max(0,math.min(m.h-h,R.p.y-h//2))
  local x0,y0=240-w*k//2-x1*k,354-h*k//2-y1*k
  local function shown(x,y) return x>=x1 and x<x1+w and y>=y1 and y<y1+h end
  local function point(i)
    local x,y=P.xy(i)
    if seen[i] and shown(x,y) then return x0+x*k+k//2,y0+y*k+k//2 end
  end
  -- nil: not known or a wall; door; train; 1: the room where one stands; 2: the others; 3: water
  -- Classify each tile once. A one-cell border keeps both outline scans local.
  local pitch=w+2
  local cells,walk={},{}
  for y=y1,y1+h-1 do
    local i,j=y*m.w+x1+1,(y-y1+1)*pitch+1
    for x=x1,x1+w-1 do
      if seen[i] then
        local a
        if not P.wall(i) then a=m.floor[i]=='water' and 3 or m.room[i]==room and 1 or 2
        elseif m.cell[i]==2 or m.cell[i]==3 then a='door'
        elseif m.face[i]:sub(1,5)=='train' then a='train' end
        cells[j]=a
        if a and a~='train' then walk[j]=true end
      end
      i,j=i+1,j+1
    end
  end
  local function kind(x,y) return cells[(y-y1+1)*pitch+x-x1+1] end
  for y=y1,y1+h-1 do -- the floors
    local x=x1
    while x<x1+w do
      local a,n=kind(x,y),1
      if a and a~='door' then
        while kind(x+n,y)==a do n=n+1 end
        local px,py=x0+x*k,y0+y*k
        if a==1 then box(px,py,n*k,k)
        elseif a==2 then U.shade(px,py,n*k,k,25)
        elseif a==3 then U.shade(px,py,n*k,k,40,15,'line')
        else box(px+2,py+3,n*k-4,k-6,15,2) end
      end
      x=x+n
    end
  end
  for y=y1,y1+h do -- the walls: one line for every straight piece
    local from
    for x=x1,x1+w do
      local j=(y-y1+1)*pitch+x-x1+1
      local e=x<x1+w and walk[j-pitch]~=walk[j]
      if e and not from then from=x elseif not e and from then box(x0+from*k-1,y0+y*k-1,(x-from)*k+3,3); from=nil end
    end
  end
  for x=x1,x1+w do
    local from
    for y=y1,y1+h do
      local j=(y-y1+1)*pitch+x-x1+1
      local e=y<y1+h and walk[j-1]~=walk[j]
      if e and not from then from=y elseif not e and from then box(x0+x*k-1,y0+from*k-1,3,(y-from)*k+3); from=nil end
    end
  end
  for y=y1,y1+h-1 do for x=x1,x1+w-1 do if kind(x,y)=='door' then
    local px,py,i=x0+x*k,y0+y*k,P.i(x,y)
    local z=k//4
    if P.wall(i-1) then box(px+3,py+z,k-6,k-2*z,0);box(px+3,py+z,k-6,k-2*z,15,near and 3 or 2) else box(px+z,py+3,k-2*z,k-6,0);box(px+z,py+3,k-2*z,k-6,15,near and 3 or 2) end
  end end end
  local r=near and 14 or 7
  local function marker(what,x,y,sz) -- a black tile with a white rim, a sign in it
    box(x-sz-1,y-sz-1,sz*2+2,sz*2+2,15);box(x-sz+1,y-sz+1,sz*2-2,sz*2-2,0)
    if what=='stairs' then stairs(x,y,15,math.max(3,sz//2))
    elseif what=='loot' then
      box(x-sz//2,y-sz//3,sz,sz*2//3)
      if sz>=10 then box(x-sz//2,y-1,sz,2,0);box(x-1,y-2,3,4) end
    elseif what=='person' then U.dot(x,y-sz//3,math.max(2,sz//4));box(x-sz//2,y+1,sz,math.max(2,sz//2))
    elseif what=='exit' then
      box(x-sz//2,y-sz*2//3,sz,sz*4//3)
      if sz>=10 then box(x-sz//2+3,y-sz*2//3+3,sz-6,sz*4//3-3,0) end
    else U.poly({x,y-sz+3,x+sz-3,y,x,y+sz-3,x-sz+3,y}) end
  end
  local symbols={column=6,crate=7,bench=8,car=12,jeep=12,van=12,wagon=12,
    tree=16,pine=16,birch=16,plants=16,shrub=16,railguard=17,bin=19,barrel=19}
  local sheet=V.picture('grid')
  for i,e in pairs(m.ent) do
    local x,y=point(i)
    if x then
      local d=P.ent(i)
      local done=P.st.used[P.K[i]]
      if d and d.exit then marker((d.stairs or m.d.parent) and 'stairs' or 'exit',x,y,r+2)
      elseif d and d.npc then marker('person',x,y,r)
      elseif d and (d.act or d.text) and not d.beside and not done then marker('use',x,y,r)
      elseif near and d and d.prop and P.block(i) then
        local n=symbols[d.prop] or 20
        if n==8 or n==12 then n=n+e.front-1 elseif n==17 then n=n+(e.front-1)%2 end
        U.image(sheet,x-20,y-20,{x=n%12*40,y=400+n//12*40,w=40,h=40})
        if d.loot and not done then marker('loot',x+10,y-10,10) end
      elseif d and (d.loot or d.item or d.gun) and not done then marker('loot',x,y,r) end
    end
  end
  if not near then -- the names of the rooms that have been seen
    local took={}
    for n,q in pairs(m.rooms) do
      local x,y=point(q.at)
      if x and q.name and n~=room then -- the name of this room is above the map
        local s=L(q.name)
        local z=math.min(330,U.width(s,20,true)+14)
        x=math.max(4,math.min(476-z,x-z//2));y=y-14
        local ok=true
        for _,t in ipairs(took) do if x<t[1]+t[3] and x+z>t[1] and y<t[2]+30 and y+30>t[2] then ok=false end end
        if ok then
          took[#took+1]={x,y,z}
          box(x-2,y-2,z+4,32,0,nil,8);box(x,y,z,28,15,nil,7)
          label(x+6,y+14,z-12,s,20,'center',0,true)
        end
      end
    end
  end
  for _,f in ipairs(P.st.foes) do
    local x,y=point(f.i)
    if x and f.hp>0 and P.clear(R.me(),f.i) then
      local z=near and 16 or 9
      U.poly({x,y-z-4,x+z+5,y+z,x-z-5,y+z},0);U.poly({x,y-z,x+z,y+z-3,x-z,y+z-3})
      if near then box(x-2,y-6,4,9,0);box(x-2,y+6,4,4,0) end
    end
  end
  local target=require('signs').at()
  local tx,ty
  if target then tx,ty=point(target) end
  if tx then local z=near and 18 or 11;U.poly({tx,ty-z-4,tx+z+4,ty,tx,ty+z+4,tx-z-4,ty},0);U.poly({tx,ty-z,tx+z,ty,tx,ty+z,tx-z,ty});U.poly({tx,ty-z//2,tx+z//2,ty,tx,ty+z//2,tx-z//2,ty},0) end
  local cx,cy=point(R.me())
  local z=near and 19 or 11
  if cx then U.dot(cx,cy,z+4);U.dot(cx,cy,z+1,0);U.arrow(cx,cy,R.p.d,z-3) end
  for j,q in ipairs({{'loot',{'Тайник','Loot'}},{'person',{'Люди','People'}},{'use',{'Дело','Use'}},{'stairs',{'Улица','Street'}},{'exit',{'Выход','Exit'}}}) do
    local x=22+(j-1)*94
    marker(q[1],x,612,10)
    label(x+16,612,74,L(q[2]),18,'left')
  end
  box(8,640,464,150,15,2,16)
  U.poly({34,656,45,667,34,678,23,667});U.dot(34,667,4,0)
  label(56,667,398,L{'Цель','Objective'},28,'left',15,true)
  text(24,692,432,88,L(R.goal() or ''),23)
end

-- the sheet of small pictures: art/icons.py knows the order
local ICON = {}
for i, k in ipairs { 'food', 'water', 'bandage', 'medkit', 'meds', 'parts', 'elec', 'rag', 'token', 'tea', 'a9', 'a12', 'a7', 'filter', 'pick', 'book', 'mask', 'key', 'coil', 'serum', 'orders', 'seeds', 'tape', 'toy', 'mood', 'people', 'jobs', 'hp', 'nerve', 'knife', 'gun', 'letter' } do ICON[k] = i - 1 end
local ARM = {}
for i, k in ipairs { 'knife', 'pistol', 'double', 'pump', 'rifle', 'axe', 'machete', 'hammer', 'crowbar', 'cleaver', 'pickaxe', 'revolver', 'snub', 'flare', 'silenced', 'smg', 'drum', 'lever', 'auto', 'crossbow' } do ARM[k] = i - 1 end -- art/actors.py keeps the same order
local function icon(id, x, y, small, color) -- 64 or 32 dots; a weapon is 80 x 28
  local k = ARM[id]
  if k and small then return U.sign('fire', x + 16, y + 16, color) end
  if k then U.icon(x, y, { x = k % 5 * 96 + 8, y = 416 + k // 5 * 28, w = 80, h = 28 }, color); return end
  k = ICON[id]
  if small then U.icon(x, y, { x = k % 15 * 32, y = 320 + k // 15 * 32, w = 32, h = 32 }, color) else U.icon(x, y, { x = k % 7 * 64, y = k // 7 * 64, w = 64, h = 64 }, color) end
end
function profile(id, x, y, color) -- 224 x 56
  local k = ARM[id]
  U.image(V.icons('arms'), x, y, { x = k % 2 * 240, y = k // 2 * 56, w = 224, h = 56 }, nil, nil, U.ink(color) == 0 or nil)
end
local function describe(s) -- one slot of the backpack
  if G.GUNS[s[1]] and not G.GUNS[s[1]].ammo then return L(G.name(s[1])), '' end
  if G.GUNS[s[1]] then return L(G.name(s[1])), s[3] .. ' / ' .. L({ 'сост. {c}', 'cond. {c}' }, { c = math.floor(s[2]) }) end
  return L(G.name(s[1])), s[2] > 1 and '×' .. s[2] or ''
end
function D.bag() -- the only inventory: what is in the hands above, everything carried below; the knife is slot 0
  local h = S.hero
  if sel == nil or sel > 0 and not h.bag[sel] then sel = 0; for i, s in ipairs(h.bag) do if s[1] == h.hand then sel = i end end end
  head(L({'Рюкзак   {a} / {b}','Bag   {a} / {b}'},{a=#h.bag,b=G.room()}),L{'Назад','Back'})
  local gun=G.gun(h.hand)
  profile(h.hand,12,78)
  label(16,151,210,L(G.name(h.hand)),23,'center',15,true)
  box(239,80,2,83)
  if gun then
    local g=G.GUNS[h.hand]
    U.sign('load',268,103)
    label(291,103,168,gun[3]..' / '..g.mag..'   +'..(G.has(g.ammo)+(S.raid and 0 or G.stock(g.ammo))),26,'left',15,true)
    label(254,145,111,G.condition(gun[2]),18)
    U.bar(366,136,97,18,gun[2],100)
  else
    text(258,80,202,82,L{'Бесшумный удар на одну клетку','Silent attack at one step'},20,'left','middle')
  end
  box(12,176,456,2)
  local total=math.max(G.room(),#h.bag)
  if total<20 then page=1 end
  local first=page==1 and 0 or 20
  for i=first,math.min(first+19,total) do
    local x,y=8+i%5*93,184+(i-first)//5*92
    local item=i==0 and {'knife',100,0} or h.bag[i]
    if item then
      local id=item[1]
      local selected=sel==i
      if selected then
        box(x+1,y+1,90,90);box(x+5,y+5,82,82,0)
      else box(x+2,y+2,88,88,15,1) end
      if G.GUNS[id] then
        icon(id,x+6,y+13)
        if h.hand==id then
          box(x+4,y+60,84,26); label(x+5,y+73,82,L{'В руках','In hand'},18,'center',0,true)
        elseif i>0 and G.GUNS[id].ammo then label(x+6,y+69,80,item[3]..'/'..G.GUNS[id].mag,18,'center',15,true)
        else label(x+6,y+69,80,L(G.short(id)),18,'center') end
      else
        icon(id,x+14,y+6)
        if item[2]>1 then
          local w=item[2]>9 and 44 or 34
          box(x+88-w,y+62,w,25)
          label(x+88-w,y+74,w,'×'..item[2],18,'center',0,true)
        end
      end
      if selected then U.poly({x+2,y+2,x+20,y+2,x+2,y+20}) end
      U.zone(x,y,92,92,'slot',i)
    else
      for _,dx in ipairs({4,76}) do for _,dy in ipairs({4,76}) do
        box(x+dx,y+(dy==4 and 4 or 86),12,2);box(x+(dx==4 and 4 or 86),y+dy,2,12)
      end end
    end
  end
  if total>=20 then button(382,553,93,54,page==1 and '1 / 2' or '2 / 2','more',nil,nil,18) end
  local s=sel==0 and {'knife'} or h.bag[sel]
  local id=s[1]
  box(12,557, total>=20 and 353 or 456,2)
  if note then text(16,565,total>=20 and 350 or 448,68,note,20,'left','middle')
  else
    label(16,583,total>=20 and 345 or 448,L(G.name(id)),26,'left',15,true)
    local g=G.GUNS[id]
    label(16,615,446,G.ABOUT[id] and L(G.ABOUT[id]) or g and g.ammo and L(G.name(g.ammo)) or L{'Всегда с тобой','Always with you'},20,'left')
  end
  if h.hand == id and gun then
    button(8, 638, 232, 76, L { 'Зарядить', 'Reload' }, 'load', R.can_load() and 'dark' or 'off'); button(240, 638, 232, 76, L { 'Почистить', 'Clean' }, 'clean', not G.has('rag', 1) and 'off' or nil)
  elseif id=='hammer' then button(8,638,464,76,L{'Ударить по преграде','Smash obstacle'},'smash',S.raid and R.can_hammer() and 'dark' or 'off')
  elseif G.GUNS[id] then button(8, 638, 464, 76, L { 'Взять в руки', 'Take in hand' }, 'hold', h.hand ~= id and 'dark' or 'off')
  else button(8, 638, 464, 76, L { 'Использовать', 'Use' }, 'use', G.usable(id) and 'dark' or 'off') end
  if id ~= 'knife' then button(8, 716, 464, 76, S.raid and not P.m.d.home and L { 'Выбросить', 'Drop' } or L { 'Оставить на складе', 'Leave in the store' }, 'drop', (G.ITEMS[id] and G.ITEMS[id][4] == 'key') and 'off' or nil) end
end
function C.bag(k, i)
  local h = S.hero
  local s = sel and sel > 0 and h.bag[sel]
  if k=='use' or k=='hold' or k=='drop' or k=='clean' then bagChanged=true end
  local function used(a, b) -- something done with a thing takes a turn
    note = L(a or b or { 'Не сейчас', 'Not now' })
    if a and S.raid then local ev = R.play('wait'); if ev.dead then return T.fall() end; if ev.loss then note = note .. '. ' .. L({ 'Тебя ранили: {n}', 'You are hurt: {n}' }, { n = ev.loss }) end end
  end
  if k=='more' then page=3-page;sel=page==1 and 0 or 20;note=nil
  elseif k == 'slot' then sel = i; note = nil
  elseif k=='smash' and S.raid and R.can_hammer() then pop();play('hammer')
  elseif s and k == 'use' then used(G.use(s[1]))
  elseif k == 'clean' then used(G.use('rag'))
  elseif k == 'hold' then h.hand = s and s[1] or 'knife'; note = nil; if S.raid then pop() end
  elseif k == 'load' then note = nil; if S.raid then pop(); play('load') else R.load_home() end
  elseif s and k == 'drop' then
    if not S.raid or P.m.d.home then if G.GUNS[s[1]] then S.base.guns[#S.base.guns + 1] = { s[1], s[2], s[3] } else G.put(s[1], s[2]) end end
    if h.hand == s[1] then h.hand = 'knife' end; table.remove(h.bag, sel); sel = nil
  end
end
function D.menu()
  head(L { 'Меню', 'Menu' }, L { 'Назад', 'Back' })
  local t = { { { 'Герой', 'The hero' }, 'hero' }, { { 'Дневник', 'Diary' }, 'diary' }, { { 'Карта линии', 'Map of the line' }, 'line' }, { { 'Настройки', 'Settings' }, 'settings' }, { { 'Как играть', 'How to play' }, 'help' }, { { 'В главное меню', 'To the main menu' }, 'title' }, { { 'Выйти из игры', 'Quit' }, 'quit' } }
  if S.dev then table.insert(t, 1, { { 'Осмотр: что ещё можно', 'Look around: what else' }, 'dev' }) end
  local step = math.min(88, 720 // #t)
  for i, e in ipairs(t) do
    local y = 74 + (i - 1) * step
    box(12, y, 456, step - 8, 15, i == 1 and 3 or 1, 14); box(12, y + 14, 60, step - 8 - 14, 15); U.poly({ 26, y, 72, y, 72, y + 14, 12, y + 14 })
    U.sign(e[2], 42, y + (step - 8) // 2, 0)
    label(90, y + (step - 8) // 2, 330, L(e[1]), 28, 'left', 15, true)
    U.arrow(444, y + (step - 8) // 2, 2, 9); U.zone(8, y, 464, step, e[2])
  end
end
function C.menu(k) if k == 'title' then save(); stack = {}; go('title') elseif k == 'quit' then save(); ctx:quit() elseif D[k] then push(k) end end

-- ---- the look-around mode: switches and jumps ----
function D.dev()
  head(L { 'Режим осмотра', 'Look-around mode' }, L { 'Назад', 'Back' })
  switch(76, L { 'Бессмертие', 'Cannot be hurt' }, L { 'Удары не отнимают здоровье', 'Blows take no health' }, S.fl.god, 'god')
  button(8, 182, 232, 84, L { 'Пополнить всё', 'Refill everything' }, 'fill', nil, nil, 23); button(240, 182, 232, 84, L(S.raid and { 'Сразу домой', 'Straight home' } or { 'Прожить день', 'Let a day pass' }), 'day', nil, nil, 23)
  button(8, 270, 232, 84, L { 'База пустая', 'Base: nothing built' }, 'level', nil, 0, 23); button(240, 270, 232, 84, L { 'База построена', 'Base: all built' }, 'level', nil, 3, 23)
  button(8, 358, 232, 84, L { 'Настроение 10', 'Morale 10' }, 'mood', nil, 10, 23); button(240, 358, 232, 84, L { 'Настроение 90', 'Morale 90' }, 'mood', nil, 90, 23)
  button(8, 446, 464, 84, L { 'Открыть карту станции', 'Show the whole plan' }, 'plan', not S.raid and 'off' or nil, nil, 23)
  button(8, 534, 232, 84, L { 'Комикс: начало', 'Comic: the start' }, 'comic', nil, 1, 20); button(240, 534, 232, 84, L { 'Комикс: ворота', 'Comic: the gates' }, 'comic', nil, 2, 20)
  for i, k in ipairs { 'line', 'home', 'quiet' } do button(8 + (i - 1) * 155, 622, 154, 84, L { 'Конец {n}', 'End {n}', p = { n = i } }, 'end', nil, k, 20) end
  local m = V.stats
  if m.step and not note then
    label(10,731,460,L({'Ход {a} мс · Вид {v} · Отрисовка {d}', 'Turn {a} ms · View {v} · Draw {d}'},{a=m.step,v=m.render or 0,d=m.draw or 0}),20,'center')
    label(10,767,460,('SD %d ms / %d   GC %d   %d KB %s'):format(m.card,m.reads,m.gc,m.heap,V.room()),20,'center')
    return
  end
  text(16, 716, 448, 76, note or L { 'Патроны и аптечки не кончаются. Все станции открыты на карте линии.', 'Ammunition and kits never run out. Every station is open on the map of the line.' }, 20, 'center', 'middle')
end
function C.dev(k, a)
  note = nil
  if k == 'god' then S.fl.god = not S.fl.god or nil
  elseif k == 'fill' then G.trial(); if S.raid and not S.fl.god then S.fl.god = true end; note = L { 'Всё полное', 'Everything is full' }
  elseif k == 'day' then S.hero.due = nil; if S.raid then T.home() else morning(true) end
  elseif k == 'level' then for _, m in ipairs(B.MODS) do S.base.mods[m] = { a, a > 0 and 100 or 0 } end; note = L { 'Готово', 'Done' }
  elseif k == 'mood' then S.base.mood = a; note = L { 'Готово', 'Done' }
  elseif k == 'plan' then for i = 1, P.m.w * P.m.h do P.seen[i] = true end; note = L { 'Карта открыта', 'The plan is known' }
  elseif k == 'comic' then strip(a == 1 and T.INTRO or T.GATES, function() screen = 'dev' end)
  elseif k == 'end' then strip({ T.ENDS[a] }, function() screen = 'dev' end) end
end

-- ---- the hero ----
function D.hero()
  local h = S.hero
  head(L { 'Герой', 'The hero' }, L { 'Назад', 'Back' })
  U.image(V.picture(hero_face()), 8, 76, { x = 0, y = 0, w = 192, h = 208 }); box(8, 76, 192, 208, 15, 3)
  label(212, 94, 256, L((G.PAST[h.past] or { { '', '' } })[1]), 26, 'left', 15, true)
  label(212, 126, 150, L { 'Здоровье', 'Health' }, 20); label(362, 126, 106, h.hp .. '/' .. G.maxhp(), 20, 'right', 15, true); U.bar(212, 140, 256, 22, h.hp, G.maxhp())
  text(212, 170, 260, 114, L { 'О тебе говорят: {x}', 'They say you are: {x}', p = { x = G.portrait() } }, 20)
  for i, k in ipairs(G.SKILLS) do
    local y = 290 + (i - 1) * 68
    box(8, y, 464, 65, 15, 2, 10)
    label(20, y + 16, 190, L(G.SKILL[k]) .. '  ' .. h[k], 23, 'left', 15, true); U.bar(212, y + 9, 248, 14, progress(k))
    local names = {}
    for _, q in ipairs(G.PERKS[k]) do if h.pk[q[2]] then names[#names + 1] = L(q[3]) elseif h.pk[q[5]] then names[#names + 1] = L(q[6]) end end
    label(20, y + 46, 440, #names > 0 and table.concat(names, ', ') or L { 'черта на уровнях 2, 4 и 6', 'a perk at levels 2, 4 and 6' }, 20)
  end
  local c = G.cnt
  local t = { { { 'Выстрелов', 'Shots' }, c'shots' }, { { 'Попаданий', 'Hits' }, c'hits' }, { { 'Убито зверей', 'Beasts killed' }, c'kills' - c'killmen' }, { { 'Убито людей', 'People killed' }, c'killmen' }, { { 'Отпущено', 'Spared' }, c'spared' }, { { 'Помощь', 'Helped' }, c'helped' }, { { 'Ложь', 'Lies' }, c'lies' }, { { 'Тайники', 'Secrets' }, c'secrets' }, { { 'Шагов', 'Steps' }, c'steps' }, { { 'Книг найдено', 'Books found' }, c'books' } }
  for i, e in ipairs(t) do local x, y = (i - 1) % 2 * 232 + 16, 582 + (i - 1) // 2 * 29; label(x, y, 160, L(e[1]), 20); label(x + 150, y, 62, tostring(e[2]), 20, 'right', 15, true) end
  local y = 730
  for i, k in ipairs { 'med', 'mil', 'trade' } do label(16 + (i - 1) * 152, y, 146, L(G.GROUP[k]) .. ': ' .. G.rep(k), 20) end
end
local function perk_now() local d = S.hero.due; if not d or #d == 0 then return end; local k, n = d[1]:match('(%l+):(%d)'); return k, G.PERKS[k][tonumber(n)] end
function D.perk()
  local k, q = perk_now()
  if not q then return end
  head(L(G.SKILL[k]) .. ': ' .. L({ 'уровень {n}', 'level {n}' }, { n = q[1] }))
  text(24, 96, 432, 90, L { 'Выбери одну черту. Она останется навсегда.', 'Choose one perk. It stays forever.' }, 26, 'center', 'middle')
  for i = 0, 1 do local y = 210 + i * 230; box(16, y, 448, 214, 15, 4, 12); label(36, y + 46, 408, L(q[3 + i * 3]), 34, 'center', 15, true); text(40, y + 84, 400, 110, L(q[4 + i * 3]), 26, 'center', 'middle'); U.zone(16, y, 448, 214, 'take', q[2 + i * 3]) end
end
function C.perk(k, id)
  if k ~= 'take' then return end
  S.hero.pk[id] = true; table.remove(S.hero.due, 1)
  if not perks_due() then S.hero.due = nil; go(S.raid and 'raid' or 'base') end
end
function D.diary()
  head(L { 'Дневник', 'Diary' }, L { 'Назад', 'Back' })
  local d, n = S.diary, 13
  local pages = math.max(1, (#d + n - 1) // n)
  page = math.min(page, pages)
  if #d == 0 then text(24, 200, 432, 100, L { 'Пока пусто', 'Empty so far' }, 26, 'center') end
  for i = 1, n do local e = d[#d - (page - 1) * n - i + 1]; if e then label(16, 70 + i * 46, 80, L({ 'День {n}', 'Day {n}' }, { n = e[1] }), 20); label(104, 70 + i * 46, 364, T.diary(e[2]), 23) end end
  if pages > 1 then button(0, 710, 160, 80, L { 'Новее', 'Newer' }, 'prev'); label(160, 750, 160, page .. ' / ' .. pages, 23, 'center'); button(320, 710, 160, 80, L { 'Старше', 'Older' }, 'next') end
end
function C.diary(k) if k == 'next' or k == 'down' then page = page + 1 elseif (k == 'prev' or k == 'up') and page > 1 then page = page - 1 end end

-- ---- the base ----
-- the plan of the station (art/station.py): where a room stands, its three places, how a point becomes dots
B.CELL = { radio = { -1, -1 }, library = { 0, -1 }, clinic = { 1, -1 }, power = { -1, 0 }, shop = { 1, 0 }, water = { -1, 1 }, kitchen = { 0, 1 } }
local PLATE = { radio = { 219, 20 }, library = { 366, 74 }, clinic = { 420, 140 }, power = { 76, 74 }, water = { 52, 140 }, kitchen = { 62, 350 }, shop = { 404, 366 } } -- where the names stand, off the rooms
local PLACE = { { -.48, -.6 }, { .5, -.6 }, { -.6, .42 } }
local function dots(x, z) return math.floor(219 + (x - z) * 33.59 + .5), math.floor(240 + (x + z) * 24.16 + .5) end
function B.picture() -- the station from above: what is built, who is where; the far things first
  local t, key = {}, {}
  local function add(name, x, z, u, v) t[#t + 1] = { name, u, v, z = x + z }; key[#key + 1] = name .. (u or '') .. (v or '') end
  for _, k in ipairs(B.MODS) do
    local c = B.CELL[k]
    if S.base.mods[k][1] > 0 then add('s_' .. k .. '0', -9, -9) end -- its own floor
    for i = 1, 3 do if B.has(k, i) then add('s_' .. k .. i, c[1] * 2.1 + PLACE[i][1], c[2] * 2.1 + PLACE[i][2]) end end
  end
  local function person(id, x, z) local u, v = dots(x, z); add('p_' .. id, x, z, u // 8, v) end
  local spare = { { .15, .75 }, { -.55, .3 }, { .62, -.1 }, { 1.7, 2.1 }, { 2.4, 1.8 }, { -.1, -.6 }, { 1.9, 2.7 }, { 2.7, 2.3 }, { .5, .5 }, { 2.2, 1.4 } }
  local n = 0
  for _, id in ipairs(B.list()) do
    local post = S.base.folk[id].post
    if post then local c = B.CELL[post]; person(id, c[1] * 2.1 + .42, c[2] * 2.1 + .4) else n = n + 1; person(id, spare[n][1], spare[n][2]) end
  end
  for i = 1, math.min(2, S.base.pop) do if n < #spare then n = n + 1; person(i == 1 and 'folk' or 'folk2', spare[n][1], spare[n][2]) end end
  table.sort(t, function(a, b) return a.z < b.z end)
  t.key = table.concat(key)
  return V.picture('base0', t)
end
function B.near(k) -- one room near: what stands there and the empty places
  local t = {}
  for i, n in ipairs { 1, 2, 3 } do t[i] = { B.has(k, n) and 'b_' .. k .. n or 'b_none' .. n, z = n } end
  t.key = k .. B.mask(S.base.mods[k])
  return V.picture(S.base.mods[k][1] > 0 and 'room_' .. k or 'room_bare', t)
end
local RES = { 'food', 'water', 'meds', 'parts', 'elec', 'token' }
local function resources(y)
  for i, k in ipairs(RES) do local x = 4 + (i - 1) * 79; icon(k, x + 4, y - 16, true); label(x + 38, y, 40, tostring(S.base[k]), 23, 'left', 15, true) end
end
function D.base()
  local b = S.base
  topbar(L({'Библиотечная · {n} д.', 'Bibliotechnaya · {n} d'}, {n=S.day}),L{'Дел {n}','Jobs {n}',p={n=b.time}})
  resources(78)
  U.image(B.picture(), 0, 104, { x = 0, y = 0, w = 480, h = 476 }); box(0, 100, 480, 2); box(0, 580, 480, 2)
  for _, k in ipairs(B.MODS) do
    local m, c = b.mods[k], B.CELL[k]
    local x, y = dots(c[1] * 2.1, c[2] * 2.1); y = y + 104
    U.zone(x - 70, y - 62, 140, 112, 'mod', k, true)
  end
  for _, k in ipairs(B.MODS) do -- the name of a room, a square for everything built in it
    local m, c = b.mods[k], B.CELL[k]
    local u, v = dots(c[1] * 2.1, c[2] * 2.1); v = v + 104
    local x, y = PLATE[k][1], PLATE[k][2] + 104
    local w = math.max(60, U.width(L(B.MOD[k][1]), 20, true) + 18)
    if k ~= 'radio' then U.line(x, y, u, v, 4, 0); U.line(x, y, u, v, 2, 15); U.dot(u, v, 7, 0); U.dot(u, v, 5) end
    box(x-w//2-2,y-18,w+4,42,0,nil,9);box(x-w//2,y-16,w,38,15,2,8); label(x - w // 2 + 4, y - 3, w - 8, L(B.MOD[k][1]), 20, 'center', 15, true)
    for i = 1, 3 do box(x - 22 + (i - 1) * 16, y + 9, 12, 6, 15, not B.has(k, i) and 1 or nil) end
    U.zone(x - w // 2 - 6, y - 24, w + 12, 54, 'mod', k)
    if m[1] > 0 and m[2] < 45 then U.dot(x + w // 2, y - 14, 12); label(x + w // 2 - 12, y - 14, 24, '!', 20, 'center', 0, true) end
  end
  box(4, 512, 176, 66, 0); button(4, 512, 176, 66, L { 'Пройтись', 'Walk around' }, 'walk', nil, nil, 23)
  label(14, 601, 106, L { 'Настроение', 'Morale' }, 20, 'left')
  U.bar(124, 591, 98, 20, b.mood, 100); if b.low then box(228, 588, 26, 26, 15, nil, 6); label(228, 601, 26, '!', 20, 'center', 0, true) end
  label(258, 601, 212, L({ 'Люди {n} · Силы {h}', 'People {n} · Health {h}' }, { n = B.mouths(), h = S.hero.hp }), 20, 'right')
  button(4, 620, 158, 80, L { 'Люди', 'People' }, 'folk'); button(161, 620, 158, 80, L { 'Склад', 'Store' }, 'pack'); button(318, 620, 158, 80, L { 'Герой', 'Hero' }, 'hero')
  button(4, 702, 190, 92, L { 'Отдых', 'Rest' }, 'rest'); button(192, 702, 284, 92, L { 'На вылазку', 'Go out' }, 'line', 'dark')
end
function C.base(k, a)
  if k == 'mod' then card = a; push('mod'); B.near(a) elseif k == 'rest' then morning(true) elseif k == 'folk' then push('folk') elseif k == 'walk' then note = nil; stack = {}; S.scene = 'raid'; R.go('dom'); save(); go('raid') elseif k == 'pack' or k == 'hero' or k == 'menu' or k == 'line' then push(k); if k == 'line' then local t = T.goal(); sel = T.open(t[1]) and t[1] or nil end end
end
local function costs(c) return L({ 'дет. {p}, эл. {e}', 'parts {p}, elec {e}' }, { p = c.parts, e = c.elec }) end
local SPOT = { { 251, 104 }, { 341, 166 }, { 146, 162 } } -- the middle of every place on the picture of a room
function D.mod()
  local k, b = card, S.base
  local m = b.mods[k]
  if not sel or sel > 3 then sel = B.next(k) or 1 end
  head(L(B.MOD[k][1]), L { 'Назад', 'Back' })
  label(180, 32, 170, L({ 'Дел: {n}', 'Jobs: {n}' }, { n = b.time }), 20, 'right')
  U.image(B.near(k), 0, 66, { x = 0, y = 0, w = 480, h = 368 }); box(0, 434, 480, 2)
  for i = 1, 3 do
    local x, y, on = SPOT[i][1], SPOT[i][2] + 66, sel == i
    local v = y + 84
    box(x - 17, v - 17, 34, 34, 0, nil, 17); box(x - 17, v - 17, 34, 34, 15, not on and 3 or nil, 17); label(x - 16, v, 32, B.has(k, i) and tostring(i) or '+', 23, 'center', on and 0 or 15, true)
    U.zone(x - 62, y - 90, 124, 192, 'spot', i)
  end
  local q, has, c = B.ITEM[k][sel], B.has(k, sel), B.cost(k)
  label(16, 456, 448, L(q[1]), 26, 'left', 15, true); label(16, 486, 448, L(q[2]), 20)
  local can = not has and c and b.time > 0 and B.can(c)
  if has then label(16, 530, 448, L { 'Построено', 'Built' }, 23, 'left', 15, true)
  else
    button(8, 504, 464, 72, nil, 'build', can and 'dark' or 'off')
    label(24, 527, 432, L { 'Построить', 'Build' }, 26, 'center', can and 0 or 15, true)
    label(24, 556, 432, can and costs(c) or L(b.time < 1 and { '{c}. Дела на сегодня кончились', '{c}. No jobs left today' } or { '{c}. Есть: {p} и {e}', '{c}. You have: {p} and {e}' }, { c = costs(c), p = b.parts, e = b.elec }), 18, 'center', can and 0 or 15)
  end
  local w = B.worker(k)
  label(16, 594, 100, L { 'Состояние', 'Condition' }, 18); U.bar(118, 584, 120, 20, m[2], 100)
  local out = ({ water = { 'Воды в день: {n}', 'Water a day: {n}' }, kitchen = { 'Еды в день: {n}', 'Food a day: {n}' }, shop = { 'Чинит оружие до {n}', 'Repairs weapons to {n}' } })[k] or { 'Отдача: {o}', 'Output: {o}' }
  label(250, 594, 214, L(out, { n = k == 'water' and math.floor(B.output(k) * 3.4 + .5) or k == 'kitchen' and math.floor(B.output(k) * 1.7 + .3) + (B.has(k, 3) and 1 or 0) or B.limit(), o = string.format('%.1f', B.output(k)) }), 18, 'right')
  button(4, 608, 236, 72, L { 'Обслужить: 1 деталь', 'Service: 1 part' }, 'service', not (b.time > 0 and b.parts > 0 and m[1] > 0 and m[2] < 95) and 'off' or nil, nil, 20)
  button(240, 608, 236, 72, L { 'Сменить работника', 'Change the worker' }, 'worker', m[1] == 0 and 'off' or nil, nil, 20)
  if k == 'shop' and m[1] > 0 then
    local g = G.gun(S.hero.hand)
    button(4, 682, 472, 66, g and L({ 'Чинить: {n}, {c} (2 дет.)', 'Repair: {n}, {c} (2 parts)' }, { n = G.name(S.hero.hand), c = math.floor(g[2]) }) or L { 'Чинить: возьми оружие в руки', 'Repair: hold a weapon first' }, 'fix', not (g and g[2] < B.limit() and b.parts >= 2) and 'off' or nil, nil, 23)
  elseif k == 'library' then button(4, 682, 472, 66, L { 'Книги на полке', 'Books on the shelf' }, 'books')
  else text(16, 684, 448, 60, L(B.MOD[k][2]), 20, 'center', 'middle') end
  if note then text(12, 749, 456, 50, note, 18, 'center', 'middle'); return end
  label(16, 772, 448, L { 'Работает: {x}', 'Working: {x}', p = { x = w and B.name(w) or { 'никто', 'nobody' } } }, 20, 'center')
end
function C.mod(k, a)
  note = nil
  if k == 'spot' then sel = a; return
  elseif k == 'build' then B.build(card, sel); B.near(card) elseif k == 'service' then B.service(card) elseif k == 'fix' then B.repair(S.hero.hand)
  elseif k == 'books' then push('books')
  elseif k == 'worker' then
    local list, w = {}, B.worker(card)
    for _, id in ipairs(B.list()) do if B.FOLK[id][4] ~= 'child' and not S.base.folk[id].sick then list[#list + 1] = id end end
    local at = 0
    for i, id in ipairs(list) do if id == w then at = i end end
    if w then S.base.folk[w].post = nil end
    local id = list[at + 1]
    if id then S.base.folk[id].post = card end
  end
  news(); if perks_due() then stack = {}; screen = 'perk' end
end
function D.folk()
  head(L { 'Люди', 'People' }, L { 'Назад', 'Back' })
  local list = B.list()
  for i, id in ipairs(list) do
    local f, y = S.base.folk[id], 72 + (i - 1) * 68
    box(8, y, 464, 64, 15, 2, 8); U.zone(8, y, 464, 64, 'one', id)
    label(20, y + 20, 200, L(B.name(id)), 23, 'left', 15, true); label(20, y + 46, 260, L(B.FOLK[id][5]), 18)
    label(228, y + 20, 236, f.sick and L { 'болеет', 'is ill' } or B.idle(id) and L { 'не работает', 'on strike' } or f.post and L(B.MOD[f.post][1]) or L(id == 'tasya' and { 'без дела', 'idle' } or { 'ищет детали', 'looks for parts' }), 20, 'right'); label(284, y + 46, 180, L(T.opinion(f.op)), 18, 'right')
  end
  label(16, 772, 448, L({ 'Ещё на платформе: {n}', 'Others on the platform: {n}' }, { n = S.base.pop }), 20, 'center')
end
local CHAT = {
  gleb = { '«Каталог сгорел, а книги нет. Странно, правда? Обычно наоборот».', '"The catalogue burned and the books did not. Odd, isn\'t it? Usually it is the other way round."' }, tasya = { '«Я нарисовала небо. Марк говорит, оно не такое. А какое?»', '"I drew the sky. Mark says it is not like that. What is it like, then?"' }, mark = { '«Генератор старше меня и характером хуже. Неси детали».', '"The generator is older than me and has a worse temper. Bring parts."' },
  anna = { '«Вода честная. Течёт, куда может. Людям бы так».', '"Water is honest. It runs where it can. If only people did."' }, rita = { '«Мойте руки. Это не просьба».', '"Wash your hands. That was not a request."' }, lev = { '«Суп сегодня исторический. В смысле, вчерашний».', '"The soup is historic today. I mean, it is yesterday\'s."' }, zhuk = { '«Я короткую дорогу знаю на Складскую. Только там крысы здороваются».', '"I know a short way to Skladskaya. Only the rats say hello there."' },
  sych = { '«Спрашивай. Я теперь отвечаю».', '"Ask. I answer now."' }, matvey = { '«Помидор торопить нельзя. Человека тоже».', '"You cannot hurry a tomato. Nor a person."' }, vera = { '«Глава седьмая. Садитесь ближе».', '"Chapter seven. Come closer."' },
}
function T.chat(id) -- B.chat: the same talk on a walk through the station
  local f = S.base.folk[id]
  return { who = id, t = f.op < -20 and { 'Смотрит мимо и молчит.', 'Looks past you and says nothing.' } or CHAT[id], o = {
    { t = { 'Поговорить по душам', 'Have a real talk' }, c = function() return f.day_talk ~= S.day end, why = { 'сегодня уже говорили', 'you have talked today' }, k = { 'talk', 0, 10 }, f = function() f.day_talk = S.day; B.op(id, 8) end, to = { t = { 'Разговор выходит долгим и простым.', 'The talk turns out long and simple.' } }, no = { t = { 'Не сегодня. Слова не идут.', 'Not today. The words will not come.' }, f = function() f.day_talk = S.day end } },
    { t = { 'Дать чаю', 'Give some tea' }, c = function() return G.stock('tea') > 0 end, why = { 'чая нет', 'there is no tea' }, f = function() G.put('tea', -1); B.op(id, 14) end }, { t = { 'Уйти', 'Leave' } } } }
end
B.chat = T.chat
function C.folk(k, id) if k == 'one' then local p = page; talk = nil; talk_open(T.chat(id), function() news(); if perks_due() then stack = {}; screen = 'perk' else screen = 'folk'; page = p end end) end end
function D.books()
  head(L { 'Книжная полка', 'The bookshelf' }, L { 'Назад', 'Back' })
  local own = G.library and opt('books')
  text(20, 74, 440, 70, own and L { 'Книги из твоей библиотеки. Нажми, чтобы открыть и почитать, потом вернёшься сюда.', 'Books from your own library. Press one to open it and read, then come back here.' } or L { 'Твоих книг не видно, поэтому на полке классика.', 'Your own books cannot be seen, so the shelf holds classics.' }, 20, 'center', 'middle')
  local n = own and #G.library or #G.CLASSICS
  local pages = (n + 6) // 7
  page = math.min(page, pages)
  for i = 1, 7 do
    local q = (page - 1) * 7 + i
    if q <= n then
      local y = 150 + (i - 1) * 78
      local a, b, s
      if own then local e = G.library[q]; a, b = e[1], e[2]; s = e[3] == 'finished' and L { 'прочитана', 'finished' } or e[4] > 0 and e[4] .. '%' or '' else a, b, s = L(G.CLASSICS[q][1]), L(G.CLASSICS[q][2]), '' end
      box(8, y, 464, 72, 15, 2, 6); label(20, y + 22, 436, a, 23, 'left', 15, true); label(20, y + 52, 320, b, 18); label(350, y + 52, 106, s, 18, 'right')
      if own then U.zone(8, y, 464, 72, 'open', q) end
    end
  end
  if pages > 1 then button(0, 710, 160, 80, L { 'Назад', 'Prev' }, 'prev'); label(160, 750, 160, page .. ' / ' .. pages, 23, 'center'); button(320, 710, 160, 80, L { 'Дальше', 'Next' }, 'next') end
end
local function open_book(e)
  if not e or not e[5] or not ctx.system then return end
  local ok = pcall(function() if not ctx.system.can_open or ctx.system:can_open('book', { id = e[5] }) then save(); ctx.system:open('book', { id = e[5] }) end end)
  return ok
end
function C.books(k, i)
  if k == 'next' or k == 'down' then page = page + 1 elseif (k == 'prev' or k == 'up') and page > 1 then page = page - 1
  elseif k == 'open' then if S.fl.readday ~= 'd' .. S.day then S.fl.readday = 'd' .. S.day; G.xp('talk', 1); B.mood(2) end; open_book(G.library[i]) end
end

-- the store and the backpack: what is taken is not at home
local function stock_list() local t = {}; for _, id in ipairs { 'food', 'water', 'bandage', 'medkit', 'tea', 'rag', 'a9', 'a12', 'a7', 'filter', 'pick', 'meds', 'parts', 'elec', 'token', 'book', 'toy', 'hammer' } do if G.stock(id) > 0 then t[#t + 1] = id end end; for i, q in ipairs(S.base.guns) do t[#t + 1] = i end return t end
local STEP = { a9 = 8, a12 = 4, a7 = 4, token = 10, parts = 3 }
function D.pack()
  local h = S.hero
  head(L { 'Склад и рюкзак', 'Store and backpack' }, L { 'Назад', 'Back' })
  label(8, 84, 228, L { 'На складе', 'In the store' }, 23, 'center', 15, true); label(244, 84, 228, L({ 'В рюкзаке {a}/{b}', 'In the pack {a}/{b}' }, { a = #h.bag, b = G.room() }), 23, 'center', 15, true)
  local t, n = stock_list(), 11
  local pages = math.max(1, (math.max(#t, #h.bag) + n - 1) // n)
  page = math.min(page, pages)
  for i = 1, n do
    local q, y = (page - 1) * n + i, 104 + (i - 1) * 50
    local id = t[q]
    if id then local gun = S.base.guns[id]; box(8, y, 228, 46, 15, 2, 6); icon(gun and 'gun' or id, 13, y + 7, true); label(50, y + 23, 140, L(G.short(gun and gun[1] or id)), 20); label(190, y + 23, 40, gun and math.floor(gun[2]) .. '' or tostring(G.stock(id)), 20, 'right', 15, true); U.zone(8, y, 228, 50, 'take', id) end
    local s = h.bag[q]
    if s then box(244, y, 228, 46, 15, 2, 6); local _, b = describe(s); icon(G.GUNS[s[1]] and 'gun' or s[1], 249, y + 7, true); label(286, y + 23, 126, L(G.short(s[1])), 20); label(412, y + 23, 52, G.GUNS[s[1]] and math.floor(s[2]) .. '%' or b, 20, 'right', 15, true); U.zone(244, y, 228, 50, 'put', q) end
  end
  if pages > 1 then button(300, 654, 172, 56, L { 'Листать', 'More' } .. ' ' .. page .. '/' .. pages, 'more', nil, nil, 20) end
  label(12, 682, 280, L { 'Нажми, чтобы переложить', 'Press to move a thing' }, 20)
  button(0, 712, 240, 84, L { 'Собрать за меня', 'Pack for me' }, 'auto'); button(240, 712, 240, 84, L { 'Инвентарь', 'Inventory' }, 'bag')
end
local function take(id, n)
  if type(id) == 'number' then local q = S.base.guns[id]; if q and G.give(q[1], q[3], q[2]) == 0 then table.remove(S.base.guns, id) end; return end
  n = math.min(n or STEP[id] or 1, G.stock(id))
  if n > 0 then local left = G.give(id, n); G.put(id, -(n - left)) end
end
function C.pack(k, a)
  local h = S.hero
  if k == 'take' then take(a)
  elseif k == 'put' then
    local s = h.bag[a]
    if s then
      if G.GUNS[s[1]] then S.base.guns[#S.base.guns + 1] = { s[1], s[2], s[3] }; if h.hand == s[1] then h.hand = 'knife' end; table.remove(h.bag, a)
      elseif G.ITEMS[s[1]][4] ~= 'key' then local n = math.min(STEP[s[1]] or 1, s[2]); G.put(s[1], n); G.take(s[1], n) end
    end
  elseif k == 'auto' then T.autopack() elseif k == 'bag' then note = nil; push('bag') elseif k == 'more' or k == 'down' then local n = math.max(#stock_list(), #h.bag); page = page % math.max(1, (n + 10) // 11) + 1 end
end
function T.autopack()
  local function upto(id, n) local d = n - G.has(id); if d > 0 then take(id, d) end end
  for _, s in ipairs(S.hero.bag) do local g = G.GUNS[s[1]]; if g and g.ammo then upto(g.ammo, g.ammo == 'a9' and 24 or g.ammo == 'parts' and 4 or 12) end end
  upto('bandage', 2); upto('medkit', 1); upto('pick', 2); upto('rag', 1); if S.base.food > B.mouths() then upto('food', 1) end; if S.base.water > B.mouths() then upto('water', 1) end; if G.has('mask', 1) then upto('filter', 2) end; if S.fl.hub then upto('token', 25) end
end
function R.load_home() local g, gun = G.GUNS[S.hero.hand], G.gun(S.hero.hand); if gun then local n = math.min(g.mag - gun[3], G.has(g.ammo)); G.take(g.ammo, n); gun[3] = gun[3] + n; local m = math.min(g.mag - gun[3], G.stock(g.ammo)); G.put(g.ammo, -m); gun[3] = gun[3] + m end end

-- ---- the map of the line ----
local LINE = {
  sklad={201,449}, rechnaya={201,401}, uzlovaya={201,353},
  klinika={32,298}, botanika={32,242}, zarechnaya={262,271},
  prospekt={262,191}, depo={262,138}, konechnaya={262,84},
  kazarma={448,138}, arsenal={448,84}
}
local DANGER = { sklad = 1, rechnaya = 2, uzlovaya = 2, klinika = 2, botanika = 3, kazarma = 3, zarechnaya = 3, arsenal = 4, prospekt = 4, depo = 4, konechnaya = 5 }
local ORDER = { 'sklad', 'rechnaya', 'uzlovaya', 'klinika', 'botanika', 'kazarma', 'arsenal', 'zarechnaya', 'prospekt', 'depo', 'konechnaya' }
local LINKS = { { 'sklad', 'rechnaya' }, { 'rechnaya', 'uzlovaya' }, { 'uzlovaya', 'klinika' }, { 'klinika', 'botanika' }, { 'prospekt', 'kazarma' }, { 'kazarma', 'arsenal' }, { 'uzlovaya', 'zarechnaya' }, { 'zarechnaya', 'prospekt' }, { 'prospekt', 'depo' }, { 'depo', 'konechnaya' } }
function T.open(id)
  local f = S.fl
  if S.dev then return true end
  if id == 'sklad' then return true elseif id == 'rechnaya' then return f.done_sklad elseif id == 'uzlovaya' then return f.done_rechnaya elseif id == 'klinika' then return f.pass elseif id == 'kazarma' then return f.been_prospekt or f.been_kazarma or f.done_kazarma elseif id == 'botanika' then return f.done_klinika elseif id == 'arsenal' then return f.done_kazarma
  elseif id == 'zarechnaya' then return f.pass and (f.done_klinika or f.done_kazarma) elseif id == 'prospekt' then return f.done_zarechnaya and G.has('mask', 1) elseif id == 'depo' then return f.been_depo elseif id == 'konechnaya' then return f.done_depo end
end
function T.focus() return sel or (T.goal())[1] end
function D.line()
  head(L{'Линия 17','Line 17'},L{'Назад','Back'})
  U.image(V.picture('districts'),0,62,{x=0,y=0,w=480,h=464},nil,nil,U.light or nil)
  local goal,why=T.goal()
  local is={}
  for _,id in ipairs(goal) do is[id]=true end
  local here=S.raid and (P.m.d.parent or P.m.id) or 'dom'
  local function track(x,y,u,v,on,branch)
    local w=branch and 6 or 10
    U.line(x,y,u,v,w+6,0);U.dot(u,v,w//2+2,0)
    if on then U.line(x,y,u,v,w);U.dot(u,v,w//2)
    else
      local n=math.max(1,math.max(math.abs(u-x),math.abs(v-y))//14)
      for i=0,n-1 do U.line(x+(u-x)*i/n,y+(v-y)*i/n,x+(u-x)*(i+.5)/n,y+(v-y)*(i+.5)/n,4) end
    end
  end
  track(201,497,201,449,true)
  for _,link in ipairs(LINKS) do
    local a,b=LINE[link[1]],LINE[link[2]]
    local on=T.open(link[2])
    if link[2]=='zarechnaya' then
      track(201,353,201,328,on);track(201,328,262,271,on)
    elseif a[1]~=b[1] then
      local u=b[1]+(a[1]>b[1] and 55 or -53)
      track(a[1],a[2],u,a[2],on,true);track(u,a[2],b[1],b[2],on,true)
    else track(a[1],a[2],b[1],b[2],on,b[1]==32 or b[1]==448) end
  end
  for _,id in ipairs(ORDER) do
    local q,on=LINE[id],T.open(id)
    local x,y=q[1],q[2]
    local active=S.raid and here==id or not S.raid and sel==id
    local side=x==32 or x==448
    local left=x==448 or x==262 and id~='zarechnaya'
    local station=L(G.NAMES[id])
    local w=math.min(x==448 and 154 or 170,U.width(station,20,true)+16)
    local gap=active and 26 or w>150 and x==448 and 16 or 20
    local tx=left and x-gap-w or x+gap
    if on or active then box(tx,y-15,w,30,active and 15 or 0,nil,8);if not active then box(tx,y-15,w,30,15,1,8) end
    else box(tx,y-12,w,24,0) end
    label(tx+4,y,w-8,station,20,'center',active and 0 or 15,on or active)
    local z=active and 20 or 14 -- a rhombus: full when all is done there, empty while there is work, small when closed
    if not on and not active then z=9 end
    U.poly({x,y-z-4,x+z+4,y,x,y+z+4,x-z-4,y},0);U.poly({x,y-z,x+z,y,x,y+z,x-z,y})
    if not S.fl['done_'..id] then local i=z-5;U.poly({x,y-i,x+i,y,x,y+i,x-i,y},0) end
    if active then U.poly({x,y-8,x+8,y,x,y+8,x-8,y}) end
    if is[id] then -- the aim of the day
      local ax=left and tx-16 or tx+w+16
      box(ax-12,y-13,24,26,15,nil,6);label(ax-12,y,24,'!',20,'center',0,true)
    end
    if on and not S.raid then U.zone(math.min(x-24,tx-4),y-24,w+gap+32,48,'sel',id) end
  end
  U.sign('line',201,499);box(224,484,218,30,here=='dom' and 15 or 0,nil,8)
  label(232,499,202,L{'Библиотечная','Bibliotechnaya'},20,'center',here=='dom' and 0 or 15,true)
  -- the station that is looked at: its view, what is known, the way there
  local focus=T.focus()
  box(0,526,480,3)
  U.image(V.layer(),0,529,{x=0,y=0,w=480,h=150})
  local name=L(G.NAMES[focus])
  local w=U.width(name,28,true)+34
  U.poly({0,642,w,642,w+22,680,0,680},0);label(14,662,w-20,name,28,'left',15,true)
  box(330,529,150,58,0);label(342,543,130,L{'Угроза','Danger'},18,'left')
  for i=1,5 do local v=342+(i-1)*26;box(v,556,20,14,15,i>DANGER[focus] and 1 or nil) end
  local seen=S.share and S.share[focus]
  if seen then box(318,587,162,30,0);label(326,601,146,L({'Осмотр {n}%','Seen {n}%'},{n=seen}),20,'right',15,true) end
  box(0,679,480,2)
  text(16,690,sel and 270 or 448,102,L(is[focus] and why or T.ABOUT[focus]),20,'left','middle')
  if sel then button(296,690,180,102,L{'Идти','Go'},'depart','dark',nil,28) end
end
function C.line(k, id)
  if k == 'sel' then sel = id; V.post('post_' .. id)
  elseif k == 'depart' and sel then
    if S.hero.air < 1 and sel == 'prospekt' and G.has('filter', 1) then G.use('filter') end
    local at = sel
    dawn(); stack = {}; note = nil
    S.scene = 'raid'; R.go(at); save(); go('raid'); news()
  end
end

-- ---- morning ----
function D.report()
  head(L({ 'Утро, день {n}', 'Morning, day {n}' }, { n = S.day }))
  local y = 96
  for _, e in ipairs(RES) do
    local d = report.day[e] or 0
    icon(e, 20, y - 16, true); label(60, y, 170, L(G.ITEMS[e][1]), 23); label(230, y, 90, tostring(S.base[e]), 23, 'right', 15, true); if d ~= 0 then label(340, y, 110, (d > 0 and '+' or '-') .. math.abs(d), 23, 'right') end
    y = y + 34
  end
  icon('mood', 20, y - 16, true); label(60, y, 170, L { 'Настроение', 'Morale' }, 23); label(230, y, 90, tostring(S.base.mood), 23, 'right', 15, true); local d = report.day.mood or 0; if d ~= 0 then label(340, y, 110, (d > 0 and '+' or '-') .. math.abs(d), 23, 'right') end
  box(24, y + 24, 432, 2)
  text(24, y + 40, 432, 640 - y, #report.lines > 0 and table.concat(report.lines, '\n') or L { 'Ночь прошла спокойно.', 'A quiet night.' }, 23)
  button(20, 706, 440, 88, L { 'Дальше', 'Go on' }, 'next', 'dark')
end
function C.report(k)
  if k ~= 'next' then return end
  local n = report.node
  local function home() news(); save(); if perks_due() then stack = {}; screen = 'perk' else go('base') end end
  if n then report.node = nil; talk = nil; talk_open(n, home) else home() end
end

-- ---- trade ----
local GOODS = { 'food', 'water', 'bandage', 'medkit', 'meds', 'parts', 'elec', 'rag', 'tea', 'pick', 'a9', 'a12', 'a7', 'filter' }
local ONE = { a9 = 6, a12 = 3, a7 = 2 }
local function mine(id) if S.raid then return G.has(id) end return G.stock(id) end
local function pay(id, n) if S.raid then if n > 0 then return G.give(id, n) else G.take(id, -n) return 0 end end G.put(id, n); return 0 end
local function goods() local t = {}; for _, id in ipairs(GOODS) do t[#t + 1] = id end; for _, id in ipairs { 'cleaver', 'crowbar', 'snub', 'pistol', 'revolver', 'double', 'pump', 'crossbow', 'smg', 'lever', 'rifle' } do if not G.own(id) and (G.GUNS[id].price < 75 or id == 'pump' or G.rep('trade') >= 10 or S.hero.shoot >= 2) then t[#t + 1] = id end end return t end
function D.trade()
  head(L { 'Лавка Фомы', 'Foma\'s shop' }, L { 'Назад', 'Back' })
  label(16, 88, 448, L({ 'У тебя талонов: {n}', 'Your tokens: {n}' }, { n = mine('token') }), 23, 'center', 15, true)
  local t, n = goods(), 8
  local pages = (#t + n - 1) // n
  page = math.min(page, pages)
  for i = 1, n do
    local id = t[(page - 1) * n + i]
    if id then
      local y, k = 108 + (i - 1) * 72, ONE[id] or 1
      local gun = G.GUNS[id]
      box(8, y, 464, 68, 15, 1, 8); icon(gun and 'gun' or id, 14, y + 18, true); label(52, y + 22, 176, L(G.name(id)) .. (k > 1 and ' ×' .. k or ''), 23, 'left', 15, true); label(52, y + 50, 176, gun and gun.ammo and L({ 'состояние {n}', 'condition {n}' }, { n = 50 + 5 * S.hero.shoot }) or gun and L { 'без патронов', 'needs no rounds' } or L { 'есть: {n}', 'have: {n}', p = { n = mine(id) } }, 18)
      local buy, sell = G.price(id, true) * k, G.price(id) * k
      button(228, y, 124, 68, L { 'Купить {n}', 'Buy {n}', p = { n = buy } }, 'buy', mine('token') < buy and 'off' or 'dark', id, 20)
      if not gun then button(352, y, 120, 68, L { 'Сдать {n}', 'Sell {n}', p = { n = sell } }, 'sell', (mine(id) < k or sell < 1) and 'off' or nil, id, 20) end
    end
  end
  if note then label(16, 698, 448, note, 20, 'center') end
  button(120, 712, 240, 80, L { 'Листать {a}/{b}', 'More {a}/{b}', p = { a = page, b = pages } }, 'more')
end
function C.trade(k, id)
  note = nil
  if k == 'more' or k == 'down' then page = page % ((#goods() + 7) // 8) + 1
  elseif k == 'buy' then
    local n, gun = ONE[id] or 1, G.GUNS[id]
    local cost = G.price(id, true) * n
    if mine('token') < cost then return end
    local left = gun and G.give(id, 0, 50 + 5 * S.hero.shoot) or pay(id, n)
    if left > 0 then if not gun and left < n then pay(id, -(n - left)) end; note = L { 'Не влезает в рюкзак', 'It does not fit in the backpack' }; return end
    pay('token', -cost); G.count('deals'); G.xp('talk', G.cnt('deals') % 3 == 0 and 1 or 0)
  elseif k == 'sell' then local n = ONE[id] or 1; if mine(id) >= n then pay(id, -n); pay('token', G.price(id) * n); G.count('deals') end end
end

-- ---- the end ----
function D.dead()
  U.image(V.picture('c_dead'), 0, 0, { x = 0, y = 0, w = 480, h = 480 }); box(0, 478, 480, 3)
  text(24, 494, 432, 190, L { 'За тобой никто не пришёл. Может, было некому. Может, никто не захотел. На «Библиотечной» ещё долго держали твою койку пустой.', 'Nobody came for you. Perhaps there was nobody to come. Perhaps nobody wanted to. At Bibliotechnaya they kept your bunk empty for a long time.' }, body_size(), 'center', 'middle')
  button(0, 706, 280, 88, L { 'Вернуться к утру', 'Back to the morning' }, 'dawn', 'dark', nil, 23); button(280, 706, 200, 88, L { 'В меню', 'Menu' }, 'title')
end
function C.dead(k) if k == 'dawn' then if back_to_dawn() then S.scene = 'base'; stack = {}; save(); go('base') end elseif k == 'title' then go('title') end end
function D.epilogue()
  local t = T.epilogue()
  local n = 4
  local pages = (#t + n - 1) // n + 1
  page = math.min(page, pages)
  head(L { 'Конец: {x}', 'The end: {x}', p = { x = T.END_NAME[S.ending] } })
  if page < pages then
    local s = {}
    for i = (page - 1) * n + 1, math.min(#t, page * n) do s[#s + 1] = t[i] end
    text(24, 90, 432, 590, table.concat(s, '\n\n'), body_size())
    button(20, 706, 440, 88, L { 'Дальше', 'Next' }, 'next', 'dark')
  else
    text(24, 90, 432, 200, L({ 'Дней: {d}. Шагов: {s}. Выстрелов: {a}. Помощь: {h}.\nО тебе говорят: {p}.', 'Days: {d}. Steps: {s}. Shots: {a}. Helped: {h}.\nThey say you are: {p}.' }, { d = S.day, s = G.cnt('steps'), a = G.cnt('shots'), h = G.cnt('helped'), p = G.portrait() }), 26)
    text(24, 320, 432, 200, L { 'Вера просила передать: книга всегда кого-нибудь ждёт. Последняя кнопка открывает твою.', 'Vera asked me to tell you: a book is always waiting for someone. The last button opens yours.' }, 26, 'center', 'middle')
    button(20, 540, 440, 110, L { 'Читать', 'Read' }, 'read', G.library and 'dark' or 'off', nil, 40)
    button(20, 660, 440, 80, L { 'В главное меню', 'To the main menu' }, 'title')
  end
end
function C.epilogue(k)
  if k == 'next' or k == 'down' then page = page + 1 elseif k == 'title' then stack = {}; go('title')
  elseif k == 'read' then local b = G.library and G.library[1]; for _, e in ipairs(G.library or {}) do if e[3] == 'reading' then b = e; break end end; open_book(b) end
end

-- ---- the program ----
function on_load(c)
  ctx = c
  if c.budget then c.budget:extend() end
  U.open(c); V.open(c); U.sheet = function() return V.icons('sheet' .. U.own) end
  local st = c.state
  if type(st.opts) ~= 'table' then st.opts = { books = true, big = false, fx = true } end
  U.light = st.opts.light == true
  local lang = ({ 'ru', 'en' })[st.lang] or st.lang -- a number up to 0.15
  if type(lang) ~= 'string' then lang = X.guess(c.i18n and c.i18n.locale) end
  st.lang = X.set(c, lang)
  st.run = nil -- the save of the 0.4 demo
  S = type(st.g) == 'table' and st.g.v == G.VERSION and st.g or nil
  if S then G.bind(S) else st.g = nil end
  stack = {}
  if c.input.keys.ok and not c.input.pointer and T.HELP[1] ~= T.KEYS then table.insert(T.HELP, 1, T.KEYS) end
  load_books()
  U.sheet(); V.icons('arms') -- a layer cannot be filled while a frame is drawn
  go('title')
end
local where, frame -- a reader with arrows and OK: the screen the frame stands on; whether it is shown on a trip, where the arrows walk
function on_draw(c, canvas) if c.budget then c.budget:extend() end; V.tidy(); U.begin(canvas)
  if where ~= screen then where, U.focus = screen, nil; if screen ~= 'raid' then frame = false end end
  local t=screen=='raid' and S.dev and c.clock:millis()
  D[screen]()
  if t then V.stats.draw=(c.clock:millis()-t)&0x7FFFFFFF end
  if c.input.keys.ok and (screen ~= 'raid' or frame) and (not c.input.pointer or U.focus) then U.frame() end
end
local HOME = { title = true, raid = true, base = true, dead = true, epilogue = true, comic = true, talk = true, perk = true, report = true }
function on_input(c, ev)
  if ev.phase ~= 'up' then return true end
  local k, a
  if ev.type == 'pointer' then
    local function at(x,y)
      x,y=(x-U.ox)/U.scale,(y-U.oy)/U.tall
      for i = #U.hot, 1, -1 do local b = U.hot[i]; if x >= b[1] and x < b[1] + b[3] and y >= b[2] and y < b[2] + b[4] and (not b[7] or math.abs(x - b[1] - b[3] / 2) * 2 / b[3] + math.abs(y - b[2] - b[4] / 2) * 2 / b[4] <= 1) then return b end end end
    local p, q = at(ev.down_x or ev.x, ev.down_y or ev.y), at(ev.x, ev.y)
    local swipe=({swipe_left='left',swipe_right='right',swipe_up='up',swipe_down='down'})[ev.gesture]
    local y=((ev.down_y or ev.y)-U.oy)/U.tall
    if screen=='raid' and swipe and y<416 then k=swipe
    elseif not swipe and p and p==q then k,a=q[5],q[6] end
  elseif ev.type == 'key' then
    k = ev.key
    if k == 'back' and screen == 'title' then return false end
    if c.input.keys.ok and (screen ~= 'raid' or frame) then
      if k == 'ok' then local b = U.hot[U.pick() or 0]; k, a = b and b[5], b and b[6]; frame = false
      elseif k == 'back' then if screen == 'raid' then frame = false; c:invalidate(); return true elseif screen == 'base' then k = 'menu' end
      else U.step(k); c:invalidate(); return true end
    elseif c.input.keys.ok then
      if k == 'back' then frame, U.focus = true, { 360, 690 }; c:invalidate(); return true end
      if k == 'ok' then local t = not R.peace() and R.trigger() or nil; k = (R.aim() or not R.act()) and t or R.act() and 'act' or nil end
    elseif screen == 'raid' then if k == 'ok' then k = 'act' elseif k == 'back' then k = 'menu' elseif not c.input.keys.left then k = k == 'up' and 'left' or k == 'down' and 'right' or k end
    elseif k == 'back' and screen == 'base' then k = 'menu' elseif k == 'ok' then k = 'next' end
  end
  if not k then return true end
  if c.budget then c.budget:extend() end
  local t=screen=='raid' and MOVES[k] and S.dev and c.clock:millis()
  local m=V.stats
  local card,reads,collections=m.ms,m.read,m.collections
  if t then m.render=0 end
  V.tidy(); local restore=fx and screen=='raid'; stop_fx()
  if k=='left' or k=='right' or k=='up' or k=='down' then
    if screen=='raid' then c:defer_full_refresh(1200) end
  end
  if k == 'back' then if not HOME[screen] then note = nil; if screen == 'trade' then local f = deal and deal.after; deal = nil; if f then f() else pop() end else pop() end end
  else
    C[screen](k, a)
    if t then
      m.step,m.card,m.heap=(c.clock:millis()-t)&0x7FFFFFFF,m.ms-card,c.gc:count()//1024
      m.reads,m.gc=m.read-reads,m.collections-collections
    end
  end
  if restore and not fx and screen=='raid' and (not MOVES[k] or V.striking) then show_view() end
  c:invalidate()
  return true
end
function on_leave() if S then save() end end
