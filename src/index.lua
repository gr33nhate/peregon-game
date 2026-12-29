-- "Peregon": screens and flow. The rules live in game, raid and base; the stations in st_*.
local G, P, R, B, V, U, T = require('game'), require('place'), require('raid'), require('base'), require('view'), require('ui'), require('story')
local L = G.L
local ctx, S, screen, stack, fx, fx_timer
local page, sel, comic, talk, deal, card, report = 1, nil, nil, nil, nil, nil, nil
local note
local go, show_view, talk_open, morning
local box, label, text, button, head = U.box, U.label, U.text, U.button, U.head

G.NAMES = { sklad = { 'Складская', 'Skladskaya' }, rechnaya = { 'Речная', 'Rechnaya' }, uzlovaya = { 'Узловая', 'Uzlovaya' }, klinika = { 'Клиническая', 'Klinicheskaya' }, botanika = { 'Ботаническая', 'Botanicheskaya' }, kazarma = { 'Казарменная', 'Kazarmennaya' },
  arsenal = { 'Арсенальная', 'Arsenalnaya' }, zarechnaya = { 'Заречная', 'Zarechnaya' }, prospekt = { 'Проспект', 'The Avenue' }, depo = { 'Депо', 'The Depot' }, konechnaya = { 'Конечная', 'Konechnaya' } }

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
  local all = {}
  for id in pairs(G.NAMES) do if S.fl['been_' .. id] then all[id] = P.fetch(id) end end
  write(own('dawn.json'), { g = S, st = all })
end
local function back_to_dawn()
  local t = read(own('dawn.json'))
  if not t then return false end
  ctx.state.g = t.g; S = t.g; G.bind(S)
  for id in pairs(G.NAMES) do if t.st[id] then P.store(id, t.st[id]) elseif ctx.storage:exists(own('st-' .. id .. '.json')) then ctx.storage:remove(own('st-' .. id .. '.json')) end end
  return true
end
local function opt(k, v) local o = ctx.state.opts; if v ~= nil then o[k] = v end; return o[k] end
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

-- ---- flow ----
local function stop_fx() fx = nil; if fx_timer then fx_timer:cancel(); fx_timer = nil end end
local function start_fx(name)
  stop_fx(); fx = name
  ctx:defer_full_refresh(2500)
  fx_timer = ctx:after(700, function(c) fx, fx_timer = nil, nil; c:invalidate() end)
end
function show_view() V.show(R.view()); V.icons() end
function go(s, p) screen = s; page = p or 1; sel = nil; if s == 'raid' then show_view() elseif s == 'title' then V.picture(L { 'c_title', 'c_title_en' }) elseif s == 'base' then B.picture() elseif s == 'mod' then B.near(card) elseif s == 'dead' then V.picture('c_dead') end end
local function push(s, p) stack[#stack + 1] = { screen, page }; screen = s; page = p or 1; sel = nil end
local function pop() local t = table.remove(stack); if t then go(t[1], t[2]) else go(S and S.scene == 'base' and 'base' or 'title') end end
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
  if S.raid then R.leave() end
  unload(); if how ~= 'fallen' then G.count('returns') end
  morning(false)
  if how == 'fallen' then table.insert(report.lines, 1, L { 'Тебя нашли в тоннеле и принесли домой. Часть вещей пропала.', 'They found you in the tunnel and carried you home. Some things are lost.' }) end
end
function T.leave(e) -- through a gate
  if e.exit == 'gates' then -- the end of the first evening
    S.raid = nil; S.st = {}; R.bind()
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
  elseif e.exit == 'base' then R.leave(); S.scene = 'base'; stack = {}; save(); go('base')
  elseif e.exit == 'home' then T.home()
  else
    R.leave(); local first = R.go(e.exit, e.at); save()
    if e.ride then return strip(T.RIDE, function() go('raid') end) end
    if e.exit == 'prospekt' and first then return strip(T.CITY, function() go('raid') end) end
    go('raid')
  end
end
function T.fall() -- the hero is down
  local d = S.raid and S.raid.id
  R.leave()
  if B.fallen() then S.fl.fell = d; T.home('fallen') else S.scene = 'dead'; V.picture('c_dead'); screen = 'dead'; save() end
end
function T.finish()
  local k = S.ending
  if S.raid then R.leave() end
  S.scene = 'end'; save()
  local list = { T.ENDS[k] }
  strip(list, function() V.picture(L { 'c_title', 'c_title_en' }); screen = 'epilogue'; page = 1 end)
end

local function new_game()
  local seed = (ctx.clock:millis() ~ 0x5bd1e9) & 0x7fffffff
  local t = ctx.clock:now()
  if t and t.epoch_sec then seed = (seed ~ t.epoch_sec) & 0x7fffffff end
  S = G.new(seed); S.run = seed; ctx.state.g = S
  if ctx.storage then for id in pairs(G.NAMES) do if ctx.storage:exists(own('st-' .. id .. '.json')) then ctx.storage:remove(own('st-' .. id .. '.json')) end end end
  S.fl.nobooks = not opt('books') or nil
  stack = {}; go('past')
end
local function look_around(on) -- the real story waits in a file; without that file nothing is started
  if not ctx.storage then return end
  if on then
    if S and not S.dev then S.kept = nil; if not write('real.json', S) then note = L { 'Не удалось отложить сохранение', 'The save could not be put aside' }; return end elseif not S and ctx.storage:exists('real.json') then ctx.storage:remove('real.json') end
    local t = ctx.clock:now()
    local seed = ((t and t.epoch_sec or 77) ~ 0x2bd1e9) & 0x7fffffff
    S = G.new(seed); S.run = seed; S.dev = true; ctx.state.g = S
    for id in pairs(G.NAMES) do if ctx.storage:exists(own('st-' .. id .. '.json')) then ctx.storage:remove(own('st-' .. id .. '.json')) end end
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
  U.image(V.picture(L { 'c_title', 'c_title_en' }), 0, 0, { x = 0, y = 0, w = 480, h = 480 }); box(0, 478, 480, 3)
  local has = S ~= nil
  if S and S.dev then box(90, 440, 300, 34, 0, nil, 6); box(90, 440, 300, 34, 15, 2, 6); label(96, 457, 288, L { 'Режим осмотра', 'Look-around mode' }, 23, 'center', 15, true) end
  button(20, 492, 440, 76, L(has and { 'Продолжить', 'Continue' } or { 'Новая игра', 'New game' }), has and 'go' or 'new', 'dark')
  if S and S.dev then button(20, 572, 440, 66, L { 'Закончить осмотр', 'Leave this mode' }, 'devoff') elseif has then button(20, 572, 440, 66, L { 'Новая игра', 'New game' }, 'ask') else button(20, 572, 440, 66, L { 'Как играть', 'How to play' }, 'help') end
  button(20, 642, 220, 70, G.lang == 1 and 'English' or 'Русский', 'lang'); button(240, 642, 220, 70, L { 'Настройки', 'Settings' }, 'settings')
  button(20, 716, 440, 70, L { 'Выйти из игры', 'Quit' }, 'quit')
end
function C.title(k)
  if k == 'go' then resume() elseif k == 'devoff' then look_around(false) elseif k == 'new' then new_game() elseif k == 'ask' then push('ask') elseif k == 'lang' then G.lang = 3 - G.lang; ctx.state.lang = G.lang; go('title') elseif k == 'settings' then push('settings') elseif k == 'help' then push('help') elseif k == 'quit' then save(); ctx:quit() end
end
function D.ask()
  text(30, 240, 420, 130, L { 'Начать заново? Текущая история пропадёт.', 'Start again? The current story will be lost.' }, 30, 'center', 'middle')
  button(20, 420, 440, 84, L { 'Начать заново', 'Start again' }, 'new', 'dark'); button(20, 512, 440, 84, L { 'Отмена', 'Cancel' }, 'back')
end
function C.ask(k) if k == 'new' then stack = {}; new_game() end end
local function switch(y, s, about, on, cmd)
  box(12, y, 456, 96, 15, 2, 10); label(28, y + 32, 330, s, 26, 'left', 15, true); label(28, y + 68, 330, about, 20)
  box(376, y + 28, 72, 40, 15, not on and 3 or nil, 20); U.dot(on and 428 or 396, y + 48, 13, on and 0 or 15); U.zone(12, y, 456, 96, cmd)
end
function D.settings()
  head(L { 'Настройки', 'Settings' }, L { 'Назад', 'Back' })
  button(12, 80, 456, 80, G.lang == 1 and 'Язык: русский' or 'Language: English', 'lang')
  switch(170, L { 'Мои книги в игре', 'My books in the game' }, L { 'Названия из твоей библиотеки', 'Titles from your own library' }, opt('books'), 'books')
  switch(276, L { 'Крупный текст', 'Large text' }, L { 'В разговорах и записках', 'In talks and notes' }, opt('big'), 'big')
  switch(382, L { 'Вспышки', 'Flashes' }, L { 'Выстрелы и удары на экране', 'Shots and blows on the screen' }, opt('fx'), 'fx')
  button(12, 484, 456, 68, L { 'Как играть', 'How to play' }, 'help')
  button(12, 554, 456, 68, S and S.dev and L { 'Закончить осмотр', 'Leave this mode' } or L { 'Дев-режим: открыто всё', 'Dev mode: everything open' }, S and S.dev and 'devoff' or 'dev')
  text(20, 630, 440, 150, note or L { 'Перегон, версия 0.13. Всё сохраняется само. Игра не выходит в сеть, а названия книг остаются на устройстве.', 'Peregon, version 0.13. Everything is saved by itself. The game never goes online and book titles stay on the device.' }, 20, 'center')
end
function C.settings(k)
  if k == 'lang' then G.lang = 3 - G.lang; ctx.state.lang = G.lang elseif k == 'help' then push('help') elseif k == 'dev' then note = nil; look_around(true) elseif k == 'devoff' then look_around(false)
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
function D.past()
  label(16, 30, 448, L { 'Кем ты был до сирены?', 'Who were you before the siren?' }, 30, 'center', 15, true)
  for i, id in ipairs(G.PASTS) do
    local q, y = G.PAST[id], 58 + (i - 1) * 184
    box(8, y, 464, 178, 15, 3, 12); U.zone(8, y, 464, 182, 'take', id)
    label(24, y + 24, 220, L(q[1]), 30, 'left', 15, true); label(244, y + 24, 212, L(G.SKILL[q[2]]) .. ' 2', 23, 'right', 15, true)
    text(24, y + 46, 432, 52, L(q[5]), 20)
    local perk; for _, p in ipairs(G.PERKS[q[2]]) do for n = 2, 5, 3 do if p[n] == q[3] then perk = p[n + 2] end end end
    label(24, y + 114, 432, '+ ' .. L(perk), 18)
    label(24, y + 136, 432, L { '+ Опыта в полтора раза больше', '+ Learnt half as fast again' }, 18)
    label(24, y + 158, 432, '- ' .. L(G.SKILL[q[4]]) .. L { ': труднее, и опыт вдвое медленнее', ': harder, learnt at half speed' }, 18)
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
    U.image(img, 0, 0, { x = 0, y = face and 0 or (h - show) // 2, w = 480, h = show }); box(0, show, 480, 3)
    if face then
      local id = n.who
      local f = B.FOLK[id]
      label(212, 44, 256, L(WHO[id] or f and f[1] or id), 30, 'left', 15, true)
      if f then text(212, 72, 256, 60, L(f[5]), 20) end
      if f and S and S.base.folk[id] then local o = S.base.folk[id].op; label(212, 180, 256, L { 'К тебе: ', 'To you: ' } .. L(T.opinion(o)), 20) end
    end
    y = show + 14
  end
  local bottom = 790 - #talk.list * 76
  text(20, y, 440, bottom - y - 8, talk.t, body_size(), 'left', talk.pic and 'top' or 'middle')
  for i, e in ipairs(talk.list) do
    local by = bottom + (i - 1) * 76
    button(8, by, 464, 76, nil, 'pick', i == 1 and e.on and 'dark' or not e.on and 'off' or nil, i)
    local ink = i == 1 and e.on and 0 or 15
    local s = L(e.q.t, talk.p)
    if e.p then label(26, by + 27, 428, s, 23, 'left', ink, true); label(26, by + 54, 428, L(G.SKILL[e.q.k[1]]) .. ': ' .. G.odds(e.p), 20, 'left', ink)
    elseif not e.on then label(26, by + 27, 428, s, 23); label(26, by + 54, 428, L(e.q.why or { 'пока недоступно', 'not available now' }), 18)
    else label(26, by + 38, 428, s, 23, 'left', ink, true) end
  end
end
function C.talk(k, i) if k == 'pick' then choose(i) end end
function T.opinion(o) return o >= 50 and { 'предан', 'devoted' } or o >= 20 and { 'доверяет', 'trusts you' } or o >= -10 and { 'присматривается', 'is watching' } or o >= -40 and { 'обижен', 'is hurt' } or { 'не выносит', 'cannot stand you' } end

-- ---- the trip ----
local function news() if #G.news > 0 then note = table.concat(G.news, '. '); G.news = {} end end
local function status()
  local f, n, name, what = R.status()
  local s = note
  if f then
    local hp = f.hp * 3 > P.hp(f.k) * 2 and { 'цел', 'unhurt' } or f.hp * 3 > P.hp(f.k) and { 'ранен', 'wounded' } or { 'едва стоит', 'barely stands' }
    local e = L(name) .. ' ' .. L(what) .. '. ' .. L({ 'Шагов: {n}, {h}', 'Steps: {n}, {h}' }, { n = n, h = hp })
    return s and s .. '. ' .. e or e
  end
  return s or L(R.goal() or '')
end
local function progress(k) -- how much of the way to the next level is done
  local a, b = G.next_xp(k)
  local from = G.NEED[S.hero[k]] or 0
  if b then return a - from, b - from end
  return 1, 1
end
function D.raid()
  local h = S.hero
  label(14, 24, 280, L((R.room())), 26, 'left', 15, true)
  button(296, 0, 92, 48, L { 'Карта', 'Map' }, 'map', nil, nil, 20); button(388, 0, 92, 48, L { 'Меню', 'Menu' }, 'menu', nil, nil, 20)
  U.image(V.layer(), 0, 48, { x = 0, y = 0, w = 480, h = 416 })
  if fx then U.effect(fx, 48) end
  box(0, 48, 480, 3); box(0, 461, 480, 3)
  box(12, 60, 40, 40, 0, nil, 8); box(12, 60, 40, 40, 15, 3, 8); label(14, 80, 36, L(({ { 'С', 'N' }, { 'В', 'E' }, { 'Ю', 'S' }, { 'З', 'W' } })[R.p.d]), 23, 'center', 15, true)
  if not R.peace() then
    for _, z in ipairs { { 0, 'left' }, { 350, 'right' } } do U.zone(z[1], 104, 130, 356, z[2]) end
  end
  local f, n = R.aim()
  local aim = f and G.gun(h.hand) and G.gun(h.hand)[3] > 0 and not R.peace()
  text(10, 468, aim and 330 or 460, 56, status(), 23, 'left', 'middle')
  if aim then button(344, 466, 136, 60, L { 'Прицел', 'Aim' } .. ' ' .. R.accuracy(math.min(n, 5), true) .. '%', 'aimed', nil, nil, 20) end
  local most = G.maxhp()
  label(8, 544, 92, L { 'Здоровье', 'Health' }, 18); U.bar(100, 532, 96, 24, h.hp, most); label(202, 544, 56, h.hp .. '/' .. most, 20)
  local got = not R.outside() and G.got -- the skill of the weapon in the hands, or the one that has just grown
  local k = got and got[1] or G.gun(h.hand) and 'shoot' or 'force'
  label(262, 544, R.outside() and 110 or 130, L(G.SKILL[k]) .. ' ' .. (got and '+' .. got[2] or h[k]), 18, 'left', 15, got and true)
  if not R.outside() then U.bar(394, 532, 78, 24, progress(k)) end
  if R.outside() then label(374, 544, 104, L { 'Фильтр ', 'Air ' } .. h.air, 18) end
  local w, y = 96, 566
  button(0, y, w, 116, nil, 'left'); U.turn(48, y + 58, -1); button(w, y, w, 116, nil, 'up'); U.arrow(144, y + 58, 1, 27); button(2 * w, y, w, 116, nil, 'right'); U.turn(240, y + 58, 1)
  y = y + 116
  button(0, y, w, 116, L { 'Вещи', 'Things' }, 'bag', nil, nil, 23); button(w, y, w, 116, nil, 'down'); U.arrow(144, y + 58, 3, 27)
  if not R.peace() then
    button(2 * w, y, w, 116, L { 'Ждать', 'Wait' }, 'wait', nil, nil, 23)
    local t = R.trigger()
    local gun, g = G.gun(h.hand), G.GUNS[h.hand]
    button(288, 566, 192, 116, nil, t, 'dark')
    label(298, 606, 172, L(t == 'fire' and { 'Огонь', 'Fire' } or t == 'load' and { 'Зарядить', 'Reload' } or { 'Удар', 'Strike' }), 34, 'center', 0, true)
    label(298, 648, 172, gun and L(g[1]) .. ' ' .. gun[3] .. '/' .. G.has(g.ammo) or L(G.GUNS.knife[1]), 20, 'center', 0)
  end
  local a = R.act()
  button(288, R.peace() and 566 or y, 192, R.peace() and 232 or 116, a and L(a) or L { 'Действие', 'Action' }, 'act', a and 'dark' or 'off', nil, 34)
end
local function play(what)
  note = nil
  local ev = R.play(what)
  news()
  if opt('fx') then
    if ev.blast then start_fx('blast') elseif ev.loss and ev.by then start_fx(R.FOES[ev.by].gun and 'shot' or ev.by == 'rats' and 'rats' or 'claws') elseif ev.gun and not ev.jam then start_fx(ev.gun) end
  end
  if not note then
    if ev.kill then note = L({ '{n}: готов', '{n}: down' }, { n = ev.killName or R.FOES[ev.kill][1] }) elseif ev.hit then note = L({ 'Попал: {n}', 'A hit: {n}' }, { n = ev.dmg }) elseif ev.miss then note = L { 'Мимо', 'Missed' }
    elseif ev.loss then note = L({ 'Тебя ранили: {n}', 'You are hurt: {n}' }, { n = ev.loss }) elseif ev.dodge then note = L { 'Мимо тебя!', 'It missed you!' } elseif ev.spotted then note = L { 'Тебя заметили', 'You are noticed' } elseif ev.wall and not ev.crate then note = L { 'След на стене', 'A mark on the wall' } end
    if ev.loss and (ev.kill or ev.hit) then note = note .. '. ' .. L({ 'Тебя ранили: {n}', 'You are hurt: {n}' }, { n = ev.loss }) end
  end
  if ev.dead then stop_fx(); return T.fall() end
  if ev.talk then
    if ev.talk.exit then stop_fx(); return T.leave(ev.talk.exit) end
    stop_fx(); talk = nil
    return talk_open(ev.talk, function() news(); after_raid_talk() end)
  end
  if ev.turn or ev.turned then show_view() end
  if ev.turn then S.tick = (S.tick or 0) + 1; if S.tick % 8 == 0 then save() end end
  if perks_due() then screen = 'perk' end
end
local MOVES = { left = true, right = true, up = true, down = true, fire = true, aimed = true, hit = true, load = true, act = true, wait = true }
function C.raid(k)
  if MOVES[k] then play(k) elseif k == 'map' then push('map') elseif k == 'menu' then push('menu') elseif k == 'bag' then note = nil; push('bag') end
end

-- the plan of a station: rooms are white, walls are lines, everything known has a sign
function D.map()
  local m, seen = P.m, P.seen
  head(L(m.d.name), L { 'Назад', 'Back' })
  local k = math.min(456 // m.w, 470 // m.h)
  local x0, y0 = 240 - m.w * k // 2, 76
  local cells = 0
  for y = 0, m.h - 1 do
    local x = 0
    while x < m.w do -- runs of the same kind are drawn at once: the frame has a limit of commands
      local i = P.i(x, y)
      local function kind(q)
        if not seen[q] then return 'fog' end
        if P.wall(q) then return m.cell[q] == 1 and (m.ent[q] and m.ent[q].d.exit and 'exit' or m.face[q] == 'train' and 'train' or 'wall') or m.cell[q] == 4 and 'wall' or 'door' end
        return m.cell[q] == 2 and 'open' or m.floor[q] == 'water' and 'water' or m.floor[q] == 'rail' and 'rail' or 'floor'
      end
      local a, n = kind(i), 1
      while x + n < m.w and kind(i + n) == a and a ~= 'door' and a ~= 'exit' do n = n + 1 end
      local px, py = x0 + x * k, y0 + y * k
      if a == 'wall' then box(px, py, n * k, k) elseif a == 'train' then box(px, py + 2, n * k, k - 4, 15, 2)
      elseif a == 'door' then box(px, py, k, k, 15, 1); box(px + 3, py + 3, k - 6, k - 6) elseif a == 'open' then box(px, py, k, k, 15, 1)
      elseif a == 'rail' then box(px, py + k // 2 - 3, n * k, 1); box(px, py + k // 2 + 2, n * k, 1)
      elseif a == 'water' then for q = 0, n - 1 do box(px + q * k + 3, py + k // 2, k - 7, 1) end
      elseif a == 'fog' then cells = cells + 1; if n > 1 then box(px + 2, py + k // 2, n * k - 4, 1) end end
      if a == 'exit' then box(px - 1, py - 1, k + 2, k + 2, 0); box(px - 1, py - 1, k + 2, k + 2, 15, 2); label(px - 3, py + k // 2, k + 6, m.ent[i].d.exit == 'home' and L { 'Д', 'H' } or '!', 18, 'center', 15, true) end
      x = x + n
    end
  end
  for i, e in pairs(m.ent) do
    if seen[i] and not e.d.exit then
      local d = P.ent(i)
      local x, y = P.xy(i)
      local cx, cy, r = x0 + x * k + k // 2, y0 + y * k + k // 2, k // 2 - 2
      local done = P.st.used[P.K[i]]
      if d and d.npc then U.dot(cx, cy, r); U.dot(cx, cy, r - 3, 0)
      elseif d and (d.act or d.text) and not d.beside and not done then U.poly({ cx, cy - r, cx + r, cy, cx, cy + r, cx - r, cy }, d.wall and 0 or 15)
      elseif d and (d.loot or d.item or d.gun) and not d.wall and not done then box(cx - 3, cy - 3, 6, 6)
      elseif d and d.loot and d.wall and not done then box(cx - 2, cy - 2, 4, 4, 0) end
    end
  end
  for q, r in pairs(m.rooms) do
    if seen[r.at] then local x, y = P.xy(r.at); local cx, cy = x0 + x * k + k // 2, y0 + y * k + k // 2; box(cx - 9, cy - 9, 18, 18, 0); label(cx - 14, cy, 28, tostring(q == 0 and 10 or q), 18, 'center', 15, true) end
  end
  local cx, cy = x0 + R.p.x * k + k // 2, y0 + R.p.y * k + k // 2
  U.dot(cx, cy, 15, 0); U.arrow(cx, cy, R.p.d, 14)
  local y = y0 + m.h * k + 8
  local names = {}
  for q = 1, 10 do local r = m.rooms[q % 10]; if r and seen[r.at] then names[#names + 1] = q .. ' ' .. L(r.name) end end
  local bottom = 640
  text(14, y, 452, bottom - y - 4, table.concat(names, '   '), 20)
  box(12, bottom, 456, 2)
  U.dot(26, bottom + 20, 8); U.dot(26, bottom + 20, 5, 0); label(40, bottom + 20, 90, L { 'житель', 'person' }, 18)
  U.poly({ 136, bottom + 12, 144, bottom + 20, 136, bottom + 28, 128, bottom + 20 }); label(150, bottom + 20, 110, L { 'механизм', 'machine' }, 18)
  box(268, bottom + 17, 6, 6); label(282, bottom + 20, 70, L { 'вещи', 'things' }, 18); label(352, bottom + 20, 120, L { 'Д дом  ! путь', 'H home  ! way' }, 18)
  text(14, bottom + 40, 452, 110, L { 'Задача: ', 'Task: ' } .. L(R.goal() or ''), 23, 'left', 'middle')
end

-- the sheet of small pictures: art/icons.py knows the order
local ICON = {}
for i, k in ipairs { 'food', 'water', 'bandage', 'medkit', 'meds', 'parts', 'elec', 'rag', 'token', 'tea', 'a9', 'a12', 'a7', 'filter', 'pick', 'book', 'mask', 'key', 'coil', 'serum', 'orders', 'seeds', 'tape', 'toy', 'mood', 'people', 'jobs', 'hp', 'nerve', 'knife', 'gun', 'letter' } do ICON[k] = i - 1 end
local ARM = { knife = 0, pistol = 1, double = 2, pump = 3, rifle = 4 }
local function icon(id, x, y, small) -- 64 or 32 dots; a weapon is 80 x 28
  local k = ARM[id]
  if k then U.image(V.icons(), x, y, { x = k * 96 + 8, y = 488, w = 80, h = 28 }); return end
  k = ICON[id]
  if small then U.image(V.icons(), x, y, { x = k % 16 * 32, y = 256 + k // 16 * 32, w = 32, h = 32 }) else U.image(V.icons(), x, y, { x = k % 8 * 64, y = k // 8 * 64, w = 64, h = 64 }) end
end
local function describe(s) -- one slot of the backpack
  if G.GUNS[s[1]] then return L(G.name(s[1])), s[3] .. ' / ' .. L({ 'сост. {c}', 'cond. {c}' }, { c = math.floor(s[2]) }) end
  return L(G.name(s[1])), s[2] > 1 and '×' .. s[2] or ''
end
function D.bag() -- the only inventory: what is in the hands above, everything carried below; the knife is slot 0
  local h = S.hero
  if sel == nil or sel > 0 and not h.bag[sel] then sel = 0; for i, s in ipairs(h.bag) do if s[1] == h.hand then sel = i end end end
  head(L({ 'Инвентарь, место {a} из {b}', 'Inventory, {a} of {b}' }, { a = #h.bag, b = G.room() }), L { 'Назад', 'Back' })
  local k, gun = ARM[h.hand], G.gun(h.hand)
  box(8, 72, 464, 116, 15, 3, 10)
  U.image(V.icons(), 16, 84, { x = k % 2 * 256, y = 320 + k // 2 * 56, w = 224, h = 56 })
  label(22, 166, 210, L { 'В руках: ', 'In hand: ' } .. L(G.name(h.hand)), 20, 'left', 15, true)
  if gun then
    local g = G.GUNS[h.hand]
    label(252, 98, 212, L({ 'Заряжено {a} из {b}', 'Loaded {a} of {b}' }, { a = gun[3], b = g.mag }), 20); label(252, 124, 212, L({ 'В запасе {n}', 'Spare {n}' }, { n = S.raid and G.has(g.ammo) or G.has(g.ammo) + G.stock(g.ammo) }), 20)
    label(252, 164, 94, G.condition(gun[2]), 18); U.bar(350, 154, 110, 20, math.floor(gun[2]), 100)
  else text(252, 86, 208, 90, L { 'Тихий, бьёт на шаг, не ломается', 'Silent, one step away, never breaks' }, 20, 'left', 'middle') end
  for i = 0, G.room() do
    local x, y = 8 + i % 5 * 93, 196 + i // 5 * 92
    local s = i == 0 and { 'knife', 100, 0 } or h.bag[i]
    box(x + 2, y + 2, 88, 88, 15, s and (sel == i and 5 or 2) or 1, 8)
    if s then
      if G.GUNS[s[1]] then
        icon(s[1], x + 6, y + 16); if i > 0 then label(x + 6, y + 58, 80, s[3] .. '/' .. G.GUNS[s[1]].mag, 18, 'center', 15, true) end
        if h.hand == s[1] then box(x + 8, y + 70, 76, 14, 15, nil, 4); label(x + 8, y + 77, 76, L { 'в руках', 'in hand' }, 18, 'center', 0) end
      else icon(s[1], x + 14, y + 6); if s[2] > 1 then box(x + (s[2] > 9 and 48 or 58), y + 65, s[2] > 9 and 38 or 28, 21, 0); label(x + 40, y + 76, 44, '×' .. s[2], 20, 'right', 15, true) end end
      U.zone(x, y, 93, 92, 'slot', i)
    end
  end
  local s = sel == 0 and { 'knife' } or h.bag[sel]
  local id = s[1]
  if note then text(16, 570, 448, 62, note, 23, 'center', 'middle')
  else label(16, 586, 448, L(G.name(id)), 26, 'center', 15, true); local a = G.ABOUT[id]; local g = G.GUNS[id]; label(16, 616, 448, a and L(a) or g.ammo and L(g[1]) .. ': ' .. L(G.name(g.ammo)) or L { 'Всегда с тобой', 'Always with you' }, 20, 'center') end
  if h.hand == id and gun then
    button(8, 638, 232, 76, L { 'Зарядить', 'Reload' }, 'load', R.can_load() and 'dark' or 'off'); button(240, 638, 232, 76, L { 'Почистить', 'Clean' }, 'clean', not G.has('rag', 1) and 'off' or nil)
  elseif G.GUNS[id] then button(8, 638, 464, 76, L { 'Взять в руки', 'Take in hand' }, 'hold', h.hand ~= id and 'dark' or 'off')
  else button(8, 638, 464, 76, L { 'Использовать', 'Use' }, 'use', G.usable(id) and 'dark' or 'off') end
  if id ~= 'knife' then button(8, 716, 464, 76, S.raid and not P.m.d.home and L { 'Выбросить', 'Drop' } or L { 'Оставить на складе', 'Leave in the store' }, 'drop', (G.ITEMS[id] and G.ITEMS[id][4] == 'key') and 'off' or nil) end
end
function C.bag(k, i)
  local h = S.hero
  local s = sel and sel > 0 and h.bag[sel]
  local function used(a, b) -- something done with a thing takes a turn
    note = L(a or b or { 'Не сейчас', 'Not now' })
    if a and S.raid then local ev = R.play('wait'); if ev.dead then return T.fall() end; if ev.loss then note = note .. '. ' .. L({ 'Тебя ранили: {n}', 'You are hurt: {n}' }, { n = ev.loss }) end end
  end
  if k == 'slot' then sel = i; note = nil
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
  if S.dev then table.insert(t, 1, { { 'Дев: что ещё можно', 'Dev: what else' }, 'dev' }) end
  local step = math.min(90, 720 // #t)
  for i, e in ipairs(t) do button(20, 76 + (i - 1) * step, 440, step - 6, L(e[1]), e[2]) end
end
function C.menu(k) if k == 'title' then save(); stack = {}; go('title') elseif k == 'quit' then save(); ctx:quit() elseif D[k] then push(k) end end

-- ---- the look-around mode: switches and jumps ----
function D.dev()
  head(L { 'Дев-режим', 'Dev mode' }, L { 'Назад', 'Back' })
  switch(76, L { 'Бессмертие', 'Cannot be hurt' }, L { 'Удары не отнимают здоровье', 'Blows take no health' }, S.fl.god, 'god')
  button(8, 182, 232, 84, L { 'Пополнить всё', 'Refill everything' }, 'fill', nil, nil, 23); button(240, 182, 232, 84, L(S.raid and { 'Сразу домой', 'Straight home' } or { 'Прожить день', 'Let a day pass' }), 'day', nil, nil, 23)
  button(8, 270, 232, 84, L { 'База пустая', 'Base: nothing built' }, 'level', nil, 0, 23); button(240, 270, 232, 84, L { 'База построена', 'Base: all built' }, 'level', nil, 3, 23)
  button(8, 358, 232, 84, L { 'Настроение 10', 'Morale 10' }, 'mood', nil, 10, 23); button(240, 358, 232, 84, L { 'Настроение 90', 'Morale 90' }, 'mood', nil, 90, 23)
  button(8, 446, 464, 84, L { 'Открыть карту станции', 'Show the whole plan' }, 'plan', not S.raid and 'off' or nil, nil, 23)
  button(8, 534, 232, 84, L { 'Комикс: начало', 'Comic: the start' }, 'comic', nil, 1, 20); button(240, 534, 232, 84, L { 'Комикс: ворота', 'Comic: the gates' }, 'comic', nil, 2, 20)
  for i, k in ipairs { 'line', 'home', 'quiet' } do button(8 + (i - 1) * 155, 622, 154, 84, L { 'Конец ', 'End ' } .. i, 'end', nil, k, 20) end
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
  label(16, 92, 120, L { 'Здоровье', 'Health' }, 23); U.bar(150, 80, 220, 26, h.hp, G.maxhp()); label(384, 92, 86, h.hp .. '/' .. G.maxhp(), 23)
  for i, k in ipairs(G.SKILLS) do
    local y = 114 + (i - 1) * 93
    box(8, y, 464, 88, 15, 2, 10)
    label(22, y + 20, 260, L(G.SKILL[k]), 26, 'left', 15, true); label(300, y + 20, 156, L({ 'уровень {n}', 'level {n}' }, { n = h[k] }), 23, 'right')
    U.bar(22, y + 37, 436, 16, progress(k))
    local names = {}
    for _, q in ipairs(G.PERKS[k]) do if h.pk[q[2]] then names[#names + 1] = L(q[3]) elseif h.pk[q[5]] then names[#names + 1] = L(q[6]) end end
    label(22, y + 70, 436, #names > 0 and table.concat(names, ', ') or L { 'черта на уровнях 2, 4 и 6', 'a perk at levels 2, 4 and 6' }, 20)
  end
  text(16, 488, 448, 62, L { 'О тебе говорят: ', 'They say you are: ' } .. G.portrait(), 23)
  local c = G.cnt
  local t = { { { 'Выстрелов', 'Shots' }, c'shots' }, { { 'Попаданий', 'Hits' }, c'hits' }, { { 'Убито зверей', 'Beasts killed' }, c'kills' - c'killmen' }, { { 'Убито людей', 'People killed' }, c'killmen' }, { { 'Отпущено', 'Spared' }, c'spared' }, { { 'Помощь', 'Helped' }, c'helped' }, { { 'Ложь', 'Lies' }, c'lies' }, { { 'Тайники', 'Secrets' }, c'secrets' }, { { 'Шагов', 'Steps' }, c'steps' }, { { 'Книг найдено', 'Books found' }, c'books' } }
  for i, e in ipairs(t) do local x, y = (i - 1) % 2 * 232 + 16, 566 + (i - 1) // 2 * 30; label(x, y, 160, L(e[1]), 20); label(x + 150, y, 62, tostring(e[2]), 20, 'right', 15, true) end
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
  label(14, 24, 250, L({ 'Библиотечная, день {n}', 'Bibliotechnaya, day {n}' }, { n = S.day }), 23, 'left', 15, true); button(388, 0, 92, 48, L { 'Меню', 'Menu' }, 'menu', nil, nil, 20)
  label(270, 24, 116, L { 'Дел: ', 'Jobs: ' } .. b.time, 23, 'center')
  resources(60)
  U.image(B.picture(), 0, 104, { x = 0, y = 0, w = 480, h = 476 }); box(0, 102, 480, 2); box(0, 580, 480, 2)
  for _, k in ipairs(B.MODS) do
    local m, c = b.mods[k], B.CELL[k]
    local x, y = dots(c[1] * 2.1, c[2] * 2.1); y = y + 104
    U.zone(x - 70, y - 62, 140, 112, 'mod', k, true)
  end
  for _, k in ipairs(B.MODS) do -- the name of a room, a square for everything built in it
    local m, c = b.mods[k], B.CELL[k]
    local u, v = dots(c[1] * 2.1, c[2] * 2.1); v = v + 104
    local x, y = PLATE[k][1], PLATE[k][2] + 104
    local w = math.max(60, U.width(L(B.MOD[k][1]), 18, true) + 16)
    if k ~= 'radio' then U.line(x, y, u, v, 4, 0); U.line(x, y, u, v, 2, 15); U.dot(u, v, 7, 0); U.dot(u, v, 5) end
    box(x - w // 2, y - 14, w, 34, 0, nil, 6); box(x - w // 2, y - 14, w, 34, 15, 2, 6); label(x - w // 2 + 4, y - 3, w - 8, L(B.MOD[k][1]), 18, 'center', 15, true)
    for i = 1, 3 do box(x - 22 + (i - 1) * 16, y + 9, 12, 6, 15, not B.has(k, i) and 1 or nil) end
    U.zone(x - w // 2 - 6, y - 24, w + 12, 54, 'mod', k)
    if m[1] > 0 and m[2] < 45 then U.dot(x + w // 2, y - 14, 12); label(x + w // 2 - 12, y - 14, 24, '!', 20, 'center', 0, true) end
  end
  box(4, 510, 168, 66, 0, nil, 10); button(4, 510, 168, 66, L { 'Пройтись', 'Walk around' }, 'walk', nil, nil, 23)
  label(12, 598, 110, L { 'Настроение', 'Morale' }, 20, 'left', 15, b.low ~= nil); if b.low then U.dot(240, 598, 12); label(228, 598, 24, '!', 20, 'center', 0, true) end; U.bar(124, 588, 100, 20, b.mood, 100); label(232, 598, 240, L({ 'Людей {n}, здоровье {h}', 'People {n}, health {h}' }, { n = B.mouths(), h = S.hero.hp }), 20, 'right')
  button(0, 614, 160, 84, L { 'Люди', 'People' }, 'folk'); button(160, 614, 160, 84, L { 'Склад', 'Store' }, 'pack'); button(320, 614, 160, 84, L { 'Герой', 'Hero' }, 'hero')
  button(0, 698, 200, 96, L { 'Отдохнуть', 'Rest a day' }, 'rest'); button(200, 698, 280, 96, L { 'На вылазку', 'Go out' }, 'line', 'dark')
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
    label(24, 556, 432, costs(c) .. (can and '' or b.time < 1 and L { '. Дела на сегодня кончились', '. No jobs left today' } or L({ '. Есть: {p} и {e}', '. You have: {p} and {e}' }, { p = b.parts, e = b.elec })), 18, 'center', can and 0 or 15)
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
  label(16, 772, 448, L { 'Работает: ', 'Working: ' } .. (w and L(B.name(w)) or L { 'никто', 'nobody' }), 20, 'center')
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
    label(228, y + 20, 236, f.sick and L { 'болеет', 'is ill' } or B.idle(id) and L { 'не работает', 'on strike' } or f.post and L(B.MOD[f.post][1]) or L { 'без дела', 'idle' }, 20, 'right'); label(284, y + 46, 180, L(T.opinion(f.op)), 18, 'right')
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
local function stock_list() local t = {}; for _, id in ipairs { 'food', 'water', 'bandage', 'medkit', 'tea', 'rag', 'a9', 'a12', 'a7', 'filter', 'pick', 'meds', 'parts', 'elec', 'token', 'book', 'toy' } do if G.stock(id) > 0 then t[#t + 1] = id end end; for i, q in ipairs(S.base.guns) do t[#t + 1] = i end return t end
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
    if id then local gun = S.base.guns[id]; box(8, y, 228, 46, 15, 2, 6); icon(gun and 'gun' or id, 13, y + 7, true); label(50, y + 23, 128, L(G.short(gun and gun[1] or id)), 20); label(176, y + 23, 54, gun and math.floor(gun[2]) .. '' or tostring(G.stock(id)), 20, 'right', 15, true); U.zone(8, y, 228, 50, 'take', id) end
    local s = h.bag[q]
    if s then box(244, y, 228, 46, 15, 2, 6); local _, b = describe(s); icon(G.GUNS[s[1]] and 'gun' or s[1], 249, y + 7, true); label(286, y + 23, 116, L(G.short(s[1])), 20); label(398, y + 23, 66, G.GUNS[s[1]] and math.floor(s[2]) .. '%' or b, 20, 'right', 15, true); U.zone(244, y, 228, 50, 'put', q) end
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
  for _, s in ipairs(S.hero.bag) do local g = G.GUNS[s[1]]; if g then upto(g.ammo, g.ammo == 'a9' and 24 or 12) end end
  upto('bandage', 2); upto('medkit', 1); upto('pick', 2); upto('rag', 1); if S.base.food > B.mouths() then upto('food', 1) end; if S.base.water > B.mouths() then upto('water', 1) end; if G.has('mask', 1) then upto('filter', 2) end; if S.fl.hub then upto('token', 25) end
end
function R.load_home() local g, gun = G.GUNS[S.hero.hand], G.gun(S.hero.hand); if gun then local n = math.min(g.mag - gun[3], G.has(g.ammo)); G.take(g.ammo, n); gun[3] = gun[3] + n; local m = math.min(g.mag - gun[3], G.stock(g.ammo)); G.put(g.ammo, -m); gun[3] = gun[3] + m end end

-- ---- the map of the line ----
local LINE = { sklad = { 240, 596 }, rechnaya = { 240, 536 }, uzlovaya = { 240, 476 }, klinika = { 96, 410 }, botanika = { 96, 344 }, kazarma = { 384, 410 }, arsenal = { 384, 344 }, zarechnaya = { 240, 286 }, prospekt = { 240, 226 }, depo = { 240, 166 }, konechnaya = { 240, 106 } }
local ORDER = { 'sklad', 'rechnaya', 'uzlovaya', 'klinika', 'botanika', 'kazarma', 'arsenal', 'zarechnaya', 'prospekt', 'depo', 'konechnaya' }
local LINKS = { { 'sklad', 'rechnaya' }, { 'rechnaya', 'uzlovaya' }, { 'uzlovaya', 'klinika' }, { 'klinika', 'botanika' }, { 'uzlovaya', 'kazarma' }, { 'kazarma', 'arsenal' }, { 'uzlovaya', 'zarechnaya' }, { 'zarechnaya', 'prospekt' }, { 'prospekt', 'depo' }, { 'depo', 'konechnaya' } }
function T.open(id)
  local f = S.fl
  if S.dev then return true end
  if id == 'sklad' then return true elseif id == 'rechnaya' then return f.done_sklad elseif id == 'uzlovaya' then return f.done_rechnaya elseif id == 'klinika' or id == 'kazarma' then return f.pass elseif id == 'botanika' then return f.done_klinika elseif id == 'arsenal' then return f.done_kazarma
  elseif id == 'zarechnaya' then return f.pass and (f.done_klinika or f.done_kazarma) elseif id == 'prospekt' then return f.done_zarechnaya and G.has('mask', 1) elseif id == 'depo' then return f.been_depo elseif id == 'konechnaya' then return f.done_depo end
end
function D.line()
  head(L { 'Карта линии', 'Map of the line' }, L { 'Назад', 'Back' })
  local function thick(a, b, solid) -- a line of a metro map: a chain of dots
    local n = math.max(math.abs(a[1] - b[1]), math.abs(a[2] - b[2])) // (solid and 5 or 14)
    for i = 0, n do U.dot(a[1] + (b[1] - a[1]) * i // n, a[2] + (b[2] - a[2]) * i // n, solid and 5 or 2) end
  end
  thick({ 240, 640 }, LINE.sklad, true); box(150, 636, 180, 34, 15, nil, 17); label(156, 653, 168, L { 'Библиотечная', 'Bibliotechnaya' }, 20, 'center', 0, true)
  for _, k in ipairs(LINKS) do thick(LINE[k[1]], LINE[k[2]], T.open(k[2])) end
  for _, id in ipairs(ORDER) do
    local q, on, been = LINE[id], T.open(id), S.fl['been_' .. id]
    U.dot(q[1], q[2], sel == id and 21 or 15); U.dot(q[1], q[2], sel == id and 14 or 10, 0); if S.fl['done_' .. id] then U.dot(q[1], q[2], 6) end
    local left = q[1] > 300
    if on or been then
      if q[1] ~= 240 then local far = id == 'botanika' or id == 'arsenal'; label(left and 292 or 8, q[2] + (far and -30 or 32), 180, L(G.NAMES[id]), 20, left and 'right' or 'left', 15, sel == id) else label(268, q[2] + (id == 'uzlovaya' and 8 or 0), 200, L(G.NAMES[id]), 23, 'left', 15, sel == id) end
    elseif q[1] == 240 then label(268, q[2], 60, '?', 23) end
    if on and not S.raid then U.zone(q[1] - 70, q[2] - 28, q[1] == 240 and 270 or 140, 58, 'sel', id) end
  end
  local goal, why = T.goal()
  local is = {}
  for _, id in ipairs(goal) do -- a flag beside the station
    local q = LINE[id]; is[id] = true
    local x = q[1] < 200 and q[1] + 26 or q[1] - 98
    box(x - 3, q[2] - 17, 78, 34, 0, nil, 8); box(x, q[2] - 14, 72, 28, 15, nil, 6); label(x + 3, q[2], 66, L { 'Сюда', 'Here' }, 20, 'center', 0, true)
  end
  if S.raid then text(16, 676, 448, 118, L { 'Ты сейчас здесь: ', 'You are here: ' } .. L(P.m.d.name) .. '\n' .. L { 'Цель: ', 'Goal: ' } .. L(G.NAMES[goal[1]]) .. '. ' .. L(why), 23, 'center', 'middle')
  elseif sel then text(14, 676, 300, 118, L(is[sel] and why or require('st_' .. sel).about), is[sel] and 23 or 20, 'left', 'middle'); button(320, 684, 160, 104, L { 'Идти', 'Go' }, 'depart', 'dark', nil, 34)
  else text(16, 690, 448, 90, L { 'Выбери станцию. Рюкзак собирается на складе.', 'Choose a station. The backpack is packed in the store.' }, 23, 'center', 'middle') end
end
function C.line(k, id)
  if k == 'sel' then sel = id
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
local function goods() local t = {}; for _, id in ipairs(GOODS) do t[#t + 1] = id end; for _, id in ipairs { 'pistol', 'double', 'pump', 'rifle' } do if not G.gun(id) and (id ~= 'rifle' or G.rep('trade') >= 10 or S.hero.shoot >= 2) then t[#t + 1] = id end end return t end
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
      box(8, y, 464, 68, 15, 1, 8); icon(gun and 'gun' or id, 14, y + 18, true); label(52, y + 22, 176, L(G.name(id)) .. (k > 1 and ' ×' .. k or ''), 23, 'left', 15, true); label(52, y + 50, 176, gun and L({ 'состояние {n}', 'condition {n}' }, { n = 50 + 5 * S.hero.shoot }) or L { 'есть: ', 'have: ' } .. mine(id), 18)
      local buy, sell = G.price(id, true) * k, G.price(id) * k
      button(228, y, 124, 68, L { 'Купить ', 'Buy ' } .. buy, 'buy', mine('token') < buy and 'off' or 'dark', id, 20)
      if not gun then button(352, y, 120, 68, L { 'Сдать ', 'Sell ' } .. sell, 'sell', (mine(id) < k or sell < 1) and 'off' or nil, id, 20) end
    end
  end
  if note then label(16, 698, 448, note, 20, 'center') end
  button(120, 712, 240, 80, L { 'Листать ', 'More ' } .. page .. '/' .. pages, 'more')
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
  head(L { 'Конец: ', 'The end: ' } .. L(T.END_NAME[S.ending]))
  if page < pages then
    local s = {}
    for i = (page - 1) * n + 1, math.min(#t, page * n) do s[#s + 1] = t[i] end
    text(24, 90, 432, 590, table.concat(s, '\n\n'), body_size())
    button(20, 706, 440, 88, L { 'Дальше', 'Next' }, 'next', 'dark')
  else
    text(24, 90, 432, 200, L({ 'Дней: {d}. Шагов: {s}. Выстрелов: {a}. Помог: {h}.\nО тебе говорят: {p}.', 'Days: {d}. Steps: {s}. Shots: {a}. Helped: {h}.\nThey say you are: {p}.' }, { d = S.day, s = G.cnt('steps'), a = G.cnt('shots'), h = G.cnt('helped'), p = G.portrait() }), 26)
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
  U.open(c); V.open(c)
  local st = c.state
  if type(st.opts) ~= 'table' then st.opts = { books = true, big = false, fx = true } end
  if not st.lang then local l = tostring(c.i18n and c.i18n.locale or 'ru'):sub(1, 2); st.lang = (l == 'ru' or l == 'uk' or l == 'be' or l == 'kk') and 1 or 2 end
  G.lang = st.lang
  st.run = nil -- the save of the 0.4 demo
  S = type(st.g) == 'table' and st.g.v == G.VERSION and st.g or nil
  if S then G.bind(S) else st.g = nil end
  stack = {}
  load_books()
  V.icons() -- a layer cannot be filled while a frame is drawn
  go('title')
end
function on_draw(c, canvas) if c.budget then c.budget:extend() end; V.tidy(); U.begin(canvas); D[screen]() end
local HOME = { title = true, raid = true, base = true, dead = true, epilogue = true, comic = true, talk = true, perk = true, report = true }
function on_input(c, ev)
  if ev.phase ~= 'up' then return true end
  local k, a
  if ev.type == 'pointer' then
    local function at(x, y) x, y = (x - U.ox) / U.scale, (y - U.oy) / U.scale; for i = #U.hot, 1, -1 do local b = U.hot[i]; if x >= b[1] and x < b[1] + b[3] and y >= b[2] and y < b[2] + b[4] and (not b[7] or math.abs(x - b[1] - b[3] / 2) * 2 / b[3] + math.abs(y - b[2] - b[4] / 2) * 2 / b[4] <= 1) then return b end end end
    local p, q = at(ev.down_x or ev.x, ev.down_y or ev.y), at(ev.x, ev.y)
    if p and p == q then k, a = q[5], q[6] end
  elseif ev.type == 'key' then
    k = ev.key
    if k == 'back' and screen == 'title' then return false end
    if screen == 'raid' then if k == 'ok' then k = 'act' elseif k == 'back' then k = 'menu' elseif not c.input.keys.left then k = k == 'up' and 'left' or k == 'down' and 'right' or k end
    elseif k == 'back' and screen == 'base' then k = 'menu' elseif k == 'ok' then k = 'next' end
  end
  if not k then return true end
  if c.budget then c.budget:extend() end
  V.tidy(); stop_fx()
  if k == 'back' then if not HOME[screen] then note = nil; if screen == 'trade' then local f = deal and deal.after; deal = nil; if f then f() else pop() end else pop() end end
  else C[screen](k, a) end
  c:invalidate()
  return true
end
function on_leave() if S then save() end end
