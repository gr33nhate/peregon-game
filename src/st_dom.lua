-- The home station on foot: the same plan as on the picture from above. What stands here was built by the player.
local G, P = require('game'), require('place')
local B = require('base')
local L = {}
local function here(k, i) return function() return B.has(k, i) end end
-- the letters of the things: a room, its number
local THING = { A = { 'radio', 1 }, B = { 'radio', 2 }, C = { 'radio', 3 }, D = { 'library', 1 }, E = { 'library', 2 }, G = { 'library', 3 }, I = { 'clinic', 1 }, J = { 'clinic', 2 }, K = { 'clinic', 3 }, M = { 'power', 1 }, N = { 'power', 2 }, O = { 'power', 3 },
  P = { 'shop', 1 }, Q = { 'shop', 2 }, R = { 'shop', 3 }, S = { 'water', 1 }, U = { 'water', 2 }, V = { 'water', 3 }, W = { 'kitchen', 1 }, X = { 'kitchen', 2 }, Z = { 'kitchen', 3 } }
-- a room is bare concrete until something is built there; then it gets its own floor and walls, and every thing brings what stands beside it and hangs on the walls
local NAME = { 'radio', 'library', 'clinic', 'power', false, 'shop', 'water', 'kitchen', false } -- the numbers of the rooms on the plan
local AT = { radio = { 1, 1 }, library = { 7, 1 }, clinic = { 13, 1 }, power = { 1, 6 }, shop = { 13, 6 }, water = { 1, 11 }, kitchen = { 7, 11 } } -- the corner of a room
local WALLS = { radio = 'plaster', library = 'plaster', clinic = 'tile', power = 'metal', shop = 'metal', water = 'tile', kitchen = 'tile' }
local FLOORS = { radio = 'wood', library = 'wood', clinic = 'check', power = 'grate', shop = 'grate', water = 'check', kitchen = 'check' }
local BESIDE = { { 0, 0 }, { 4, 0 }, { 0, 3 } }
local GEAR = { -- for every thing: cells of the walls from the corner of the room and what hangs there
  radio = { { 0, -1, 'radio', 1, -1, 'phone', 2, -1, 'poster' }, { 3, -1, 'switch1', 4, -1, 'pipe' }, { -1, 2, 'chart', -1, 3, 'poster' } },
  library = { { 0, -1, 'books', 1, -1, 'books', 2, -1, 'books' }, { 3, -1, 'books', 4, -1, 'books' }, { -1, 2, 'books', -1, 3, 'books' } },
  clinic = { { 0, -1, 'poster', 1, -1, 'phone' }, { 2, -1, 'med', 3, -1, 'med', 4, -1, 'locker' }, { -1, 2, 'switch1', -1, 3, 'med' } },
  power = { { 0, -1, 'pipe', 1, -1, 'switch1' }, { 3, -1, 'switch1', 4, -1, 'pipe' }, { -1, 2, 'chart', -1, 3, 'switch1' } },
  shop = { { 0, -1, 'shelf', 1, -1, 'locker' }, { 3, -1, 'switch1', 4, -1, 'pipe' }, { -1, 2, 'shelf', -1, 3, 'shelf' } },
  water = { { 0, -1, 'valve1', 1, -1, 'pipe' }, { 3, -1, 'pipe', 4, -1, 'valve1' }, { -1, 2, 'pipe', -1, 3, 'locker' } },
  kitchen = { { 0, -1, 'pipe', 1, -1, 'shelf' }, { 3, -1, 'shelf', 4, -1, 'shelf' }, { -1, 2, 'poster', -1, 3, 'shelf' } },
}
local FACES = {}
for k, g in pairs(GEAR) do FACES[#FACES + 1] = WALLS[k]; for _, t in ipairs(g) do for n = 3, #t, 3 do FACES[#FACES + 1] = WALLS[k] .. '+' .. t[n] end end end
local function lived(k) return G.S.base.mods[k][1] > 0 end
local function face(m, i, here) -- a wall looks like the room from which it is seen
  local x, y, room = (i - 1) % m.w, (i - 1) // m.w, nil
  if m.ent[i] or m.cell[i] ~= 1 then return end
  for d = 1, 4 do
    local q = i + P.DX[d] + P.DY[d] * m.w
    if m.cell[q] == 0 and m.floor[q] ~= 'rail' then local r = m.room[q]; if r == here then room = r; break end; room = room or r end
  end
  local k = room and NAME[room]
  if not k then return 'tile' elseif not lived(k) then return 'conc' end
  x, y = x - AT[k][1], y - AT[k][2]
  for n, t in ipairs(GEAR[k]) do if B.has(k, n) then for j = 1, #t, 3 do if t[j] == x and t[j + 1] == y then return WALLS[k] .. '+' .. t[j + 2] end end end end
  return WALLS[k]
end
local ROOM = { a = 'radio', b = 'library', c = 'clinic', d = 'power', e = 'shop', f = 'water', g = 'kitchen' }
local ents = {
  Y = { exit = 'base', label = { 'К делам', 'To work' } }, n = { prop = 'trolley', floor = 'rail', front = 1, text = { 'Ручная дрезина. До Складской и дальше, если рычаг качать вдвоём.', 'A handcar. It will reach Skladskaya and beyond if two people work the lever.' } }, p = { prop = 'bench' }, t = { prop = 'table' },
}
for c, q in pairs(THING) do ents[c] = { room = q[1], at = q[2], label = { 'Осмотреть', 'Look' }, act = function() return L.look(q[1], q[2]) end } end
for c in ('abcdefghijklm'):gmatch('.') do ents[c] = { npc = 'folk', when = function() return false end } end -- L.ready puts people here
local FOLK = { 'folk', 'folk2' }
local NOTHING = { '«Тише. Кто-то читает».', '"Hush. Someone is reading."' }
local SAYS = { -- what those without a name say: the first reason that is true
  { function(b) return b.food < B.mouths() // 2 end, { '«Кормят через раз. Дети делают вид, что сыты».', '"We eat every other time. The children pretend they are full."' } },
  { function(b) return b.water < B.mouths() // 2 end, { '«Воды на два глотка. Я считал».', '"Two gulps of water left. I counted."' } },
  { function(b) return b.mood < 30 end, { '«Ещё неделя такого, и я уйду по шпалам. Хоть куда».', '"One more week of this and I walk off down the track. Anywhere."' } },
  { function() return B.output('power') < .3 end, { '«Лампы мигают. Я уже не вздрагиваю, вот что страшно».', '"The lamps flicker. I no longer flinch, that is the scary part."' } },
  { function() return B.has('library', 3) end, { '«Вчера заснула в том кресле. Меня укрыли, и никто не признаётся».', '"I fell asleep in that armchair last night. Someone covered me and nobody admits it."' } },
  { function() return B.has('water', 3) end, { '«Душ! Ты понимаешь? Тёплый!»', '"A shower! Do you understand? A warm one!"' } },
  { function() return B.has('kitchen', 3) end, { '«Грибы свои. Шампиньоны, говорят. Я ем и не спрашиваю».', '"Our own mushrooms. Champignons, they say. I eat and ask nothing."' } },
}
function L.crowd()
  local t = {}
  for _, e in ipairs(SAYS) do if e[1](G.S.base) then t[#t + 1] = e[2] end end
  local s = t[1] and t[(P.m.crowd or 0) % #t + 1] or NOTHING
  P.m.crowd = (P.m.crowd or 0) + 1
  return { t = s, who = 'folk', o = { { t = { 'Понимаю', 'I see' } } } }
end
function L.look(k, i)
  local q, has = B.ITEM[k][i], B.has(k, i)
  local c = B.cost(k)
  local o = {}
  if has and k == 'library' and i == 3 then o[1] = { t = { 'Посидеть', 'Sit for a while' }, c = function() return G.S.fl.sat ~= G.S.day end, f = function() G.S.fl.sat = G.S.day; G.rested(); G.say { 'Полчаса с книгой. До завтра всё даётся легче', 'Half an hour with a book. Everything is easier until tomorrow' } end } end
  if not has and c then o[1] = { t = L.price(c), c = function() return G.S.base.time > 0 and B.can(c) end, f = function() B.build(k, i); L.ready() end, to = function() return L.look(k, i) end } end
  o[#o + 1] = { t = { 'Дальше', 'Go on' } }
  return { t = has and { '{a}. {b}.', '{a}. {b}.', p = { a = q[1], b = q[2] } } or { 'На полу мелом обведено место. Можно построить: «{a}». {b}.', 'A place is outlined in chalk on the floor. You can build: "{a}". {b}.', p = { a = q[1], b = q[2] } }, o = o }
end
function L.price(c) return { 'Построить: дет. {p}, эл. {e}', 'Build: parts {p}, elec {e}', p = { p = c.parts, e = c.elec } } end
function L.ready(m) -- before the walk: things and people are put where they are now
  m = m or P.m
  for c, q in pairs(THING) do local on = B.has(q[1], q[2]); ents[c].prop = on and 'it_' .. q[1] .. q[2] or 'it_none'; ents[c].label = on and { 'Осмотреть', 'Look' } or { 'Построить', 'Build' } end
  if not m.own then -- once: what stands beside the things
    m.own = true
    for k, at in pairs(AT) do for n, d in ipairs(BESIDE) do
      m.ent[(at[2] + d[2]) * m.w + at[1] + d[1] + 1] = { c = k .. n, d = { room = k, at = n, beside = true, prop = 'it_' .. k .. n .. 'b', label = { 'Осмотреть', 'Look' }, when = here(k, n), act = function() return L.look(k, n) end } }
    end
      for y = 2, 3 do m.ent[(at[2] + y) * m.w + at[1] + 1].front = 4 end -- the third thing stands with its back to the wall on the west
    end
  end
  for i, r in pairs(m.room) do local k = NAME[r]; if k and m.cell[i] == 0 and m.floor[i] ~= 'rail' then m.floor[i] = lived(k) and FLOORS[k] or 'conc' end end
  local free = {}
  for _, id in ipairs(B.list()) do if not G.S.base.folk[id].post then free[#free + 1] = id end end
  local function person(c, id) ents[c] = ents[c] or {}; local e = ents[c]; e.npc = id or 'folk'; e.when = function() return id ~= nil end; e.talk = function() return (id == 'folk' or id == 'folk2') and L.crowd() or B.chat(id) end end
  for c, k in pairs(ROOM) do person(c, B.worker(k)) end
  local n = 0
  for _, c in ipairs { 'h', 'i', 'j', 'k', 'l', 'm' } do
    local id = table.remove(free, 1)
    if not id and n < math.min(2, G.S.base.pop) then n = n + 1; id = FOLK[n] end
    person(c, id)
  end
end
return {
  name = { 'Библиотечная', 'Bibliotechnaya' }, peace = true, home = true, verticalRail = true, walls = { 'tile', 'conc', 'metal' }, ceil = 'vault', start = 'Y', ready = L.ready, face = face, faces = FACES,
  about = { 'Твоя станция.', 'Your station.' },
  goal = { 'Это дом. Подойди к людям и вещам. Выход у платформы, на юге', 'This is home. Walk up to people and things. The way out is by the platform, in the south' },
  rooms = { B.MOD.radio[1], B.MOD.library[1], B.MOD.clinic[1], B.MOD.power[1], { 'Общий зал', 'The hall' }, B.MOD.shop[1], B.MOD.water[1], B.MOD.kitchen[1], { 'Платформа', 'The platform' } },
  plan = [[
#######################
#_A_B_#_D_E_#"I"J"#.=,#
#__1_____2___""3""#.=,#
#C__a_#G__b_#K""c"#.=,#
#_____#_____#"""""#.=,#
###_#####_#####"###.=,#
#:M:N:#o...o#:P:Q:#.=,#
#::4::...5...::6::#.=,#
#O::d:#h.t.i#R::e:#.=,#
#:::::#o.j.o#:::::#.=,#
###:#####.#####:###.=,#
#"S"U"#"W"X"#.......=,#
#""7"""""8"""..9....=,#
#V""f"#Z""g"#..kl...n,#
#"""""#"""""#.m...p.=,#
###############Y#######
]],
  zone = function(x, y) return math.min(2, y // 5) * 3 + math.min(2, x // 6) + 1 end, -- the rooms have no doors, so their borders are given
  ents = ents,
}
