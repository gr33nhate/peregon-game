-- A station: its plan drawn with letters, what has changed on it, what can be seen and walked.
local G = require('game')
local P = { DX = { 0, 1, 0, -1 }, DY = { -1, 0, 1, 0 } }
local DX, DY = P.DX, P.DY
local FLOOR = { ['.'] = 'slab', [','] = 'conc', ['_'] = 'wood', ['~'] = 'water', ['='] = 'rail', [':'] = 'grate', [';'] = 'soil', ['-'] = 'road', ['"'] = 'check' }
local WALL = { ['#'] = 1, ['%'] = 2, ['&'] = 3, T = 'train', ['$'] = 'rubble', H = 'house', F = 'fence', ['!'] = 'weak', ['+'] = 'door', L = 'locked' }
P.FLOOR = FLOOR
-- the look of things on walls after they were used
local AFTER = { books = 'books0', locker = 'locker0', shelf = 'shelf0', med = 'med0', switch = 'switch1', valve = 'valve1' }
P.AFTER = AFTER
-- letters that mean the same at every station
local COMMON = {
  ['('] = { prop='van',loot='street',front=2 }, [')'] = { prop='jeep',loot='street',front=1 },
  ['/'] = { prop='wagon',loot='street',front=4 }, ['{'] = { prop='birch' }, ['}'] = { prop='pine' },
  ['<'] = { prop='shrub' }, ['>'] = { prop='railguard' },
  ['?'] = { prop = 'bin' }, ['@'] = { prop = 'tv' }, ['^'] = { prop = 'fan' },
  ['*'] = { prop = 'chair' }, ['|'] = { prop = 'extinguisher' },
  o = { prop = 'column' }, c = { prop = 'crate', loot = 'junk' }, b = { prop = 'barrel' }, h = { prop = 'bench' }, i = { prop = 'lamp' }, u = { prop = 'table', loot = 'junk' }, q = { prop = 'bed', loot = 'locker' },
  k = { wall = 'locker', loot = 'locker' }, y = { wall = 'books', loot = 'junk' }, s = { wall = 'shelf', loot = 'food' }, x = { wall = 'med', loot = 'med' }, j = { wall = 'poster' }, w = { wall = 'window' }, p = { wall = 'pipe' }, z = { wall = 'graffiti' }, n = { wall = 'name' },
  d = { foe = 'dog' }, r = { foe = 'rats' }, l = { foe = 'listener' }, g = { foe = 'guard' }, m = { foe = 'raider' }, t = { prop = 'tree' }, a = { prop = 'car', loot = 'street' }, v = { prop = 'plants' },
}
P.SOLID = setmetatable({ van=true, jeep=true, wagon=true, birch=true, pine=true, shrub=true, railguard=true,  bin = true, tv = true, fan = true, chair = true, extinguisher = true,  crate = true, barrel = true, column = true, table = true, bed = true, genset = true, bench = true, car = true, tree = true, trolley = true, plants = true, lamp = true }, { __index = function(_, k) return k:sub(1, 3) == 'it_' and k ~= 'it_none' end })

local yards = require('surface')
local built = {}
function P.hall(m,i)
  local room=m.d.home and m.room[i] or m.area[i]
  if m.d.home then return room==5 or room==9 end
  if m.id=='intro' then return false end
  return not m.d.outside and (room==1 or (m.id=='depo' or m.id=='botanika') and room==5)
end
-- plan -> cells: { solid, face, floor, thing, room }
-- Sculptures in the walls: every place has its own, so that places can be told apart. They stand opposite doors first, then at even steps.
local function carve(m)
  local d, W, plain, taken = m.d, m.w, {}, {}
  m.rel = {}
  for k = 1, 3 do plain[d.walls[k]] = k < 3 or d.walls[k] ~= 'train' end
  local function near(i, r) for q, _ in pairs(taken) do if math.abs((q - 1) % W - (i - 1) % W) + math.abs((q - 1) // W - (i - 1) // W) < r then return true end end end
  for pass = 1, 2 do
    for i = 1, W * m.h do
      if m.cell[i] == 1 and not m.ent[i] and plain[m.face[i]] and not taken[i] then
        for k = 1, 4 do
          local s = DX[k] + DY[k] * W
          local q = i + s
          local name = m.cell[q] == 0 and not m.ent[q] and d.rel[m.room[q]]
          if name and (i - 1) % W + DX[k] >= 0 then
            local a, n = q, 0
            while m.cell[a] == 0 do a, n = a + s, n + 1 end
            local good = pass == 1 and (m.cell[a] == 2 or m.cell[a] == 3) and n >= 2 or pass == 2 and ((i - 1) % W + (i - 1) // W * 2) % 4 == 1
            if good and not near(i, pass == 1 and 3 or 4) then m.rel[i] = { [m.room[q]] = 'stone+rel_' .. name }; taken[i] = true; break end
          end
        end
      end
    end
  end
end
function P.build(id)
  if built[id] then return built[id] end
  local d = type(id) == 'table' and id or id:sub(1,5)=='yard_' and yards.plan(id:sub(6)) or require('st_' .. id)
  local m = { id = id, d = d, cell = {}, floor = {}, face = {}, ent = {}, at = {}, rooms = {}, room = {}, seeds = {} }
  local rows = {}
  for l in d.plan:gmatch('[^\n]+') do rows[#rows + 1] = l end
  m.h, m.w = #rows, #rows[1]
  local W = m.w
  for y = 0, m.h - 1 do
    assert(#rows[y + 1] == W, id .. ': row ' .. y .. ' is ' .. #rows[y + 1] .. ' long, not ' .. W)
    local last = 'conc'
    for x = 0, W - 1 do
      local c, i = rows[y + 1]:sub(x + 1, x + 1), y * W + x + 1
      local e = d.ents[c] or COMMON[c]
      if FLOOR[c] then m.cell[i], m.floor[i] = 0, FLOOR[c]; last = FLOOR[c]
      elseif WALL[c] then
        local w = WALL[c]
        m.cell[i], m.face[i] = c == '+' and 2 or c == 'L' and 3 or c == '!' and 4 or 1, type(w) == 'number' and d.walls[w] or w
        if c == 'T' then
          local before = rows[y + 1]:sub(1,x):match('T*$')
          local offset = #before
          if offset == 0 or rows[y + 1]:sub(x+2,x+2) ~= 'T' then m.face[i] = 'train_cab'
          elseif offset % 4 == 2 then m.face[i] = 'train_door'
          elseif offset % 4 == 3 then m.face[i] = 'train_glass' end
        end
        m.floor[i] = last
      elseif c:match('%d') then m.cell[i], m.floor[i] = 0, last; m.seeds[#m.seeds + 1] = { tonumber(c), i }
      elseif e then
        m.at[c] = i
        m.ent[i] = { c = c, d = e }
        if e.door then m.cell[i], m.face[i], m.floor[i] = 3, e.look or 'locked', last
        elseif e.wall or e.exit then
          m.cell[i], m.floor[i] = 1, last
          if e.exit then m.face[i] = e.look or 'gate'
          else -- a thing hangs on the same wall as its neighbours
            local n = WALL[rows[y + 1]:sub(x, x)] or WALL[rows[y + 1]:sub(x + 2, x + 2)] or y > 0 and WALL[rows[y]:sub(x + 1, x + 1)] or 1
            m.face[i] = e.on or type(n) == 'number' and d.walls[n] or d.walls[1]
          end
        else m.cell[i], m.floor[i] = 0, e.floor or last end
      else error(id .. ': an unknown letter ' .. c) end
    end
  end
  -- Direction from which the front is seen. Put the back against a wall.
  for i,e in pairs(m.ent) do
    if e.d.prop or e.d.npc or e.d.foe or e.d.item or e.d.gun or e.d.text then
      e.front = e.d.front or (e.d.prop == 'car' and 2 or 1)
      if not e.d.front then
        for d=1,4 do
          local delta = DX[d] + DY[d]*W
          if m.cell[i+delta] == 1 and m.cell[i-delta] == 0 then e.front = d; break end
        end
      end
    end
  end
  -- a room is what is nearer to its number than to the others, up to the doors; an area is all of it together: it has one ceiling
  m.area = {}
  local list, n = {}, 1
  for _, s in ipairs(m.seeds) do
    m.rooms[s[1]] = { at = s[2], name = d.rooms[s[1] == 0 and 10 or s[1]] }
    m.room[s[2]] = s[1]; list[#list + 1] = s[2]
  end
  while list[n] do
    for k = 1, 4 do
      local q = list[n] + DX[k] + DY[k] * W
      if m.cell[q] == 0 and not m.room[q] then m.room[q] = m.room[list[n]]; list[#list + 1] = q end
    end
    n = n + 1
  end
  for _, s in ipairs(m.seeds) do if not m.area[s[2]] then
    m.area[s[2]] = s[1]; list, n = { s[2] }, 1
    while list[n] do
      for k = 1, 4 do
        local q = list[n] + DX[k] + DY[k] * W
        if m.cell[q] == 0 and not m.area[q] then m.area[q] = s[1]; list[#list + 1] = q end
      end
      n = n + 1
    end
  end end
  if d.zone then for i in pairs(m.cell) do m.room[i] = d.zone((i - 1) % W, (i - 1) // W) end end
  yards.add(m)
  if d.rel then carve(m) end
  built = { [id] = m }
  return m
end

local K = {} -- keys of the save: a table with keys of numbers would not survive JSON
for i = 1, 1200 do K[i] = 'c' .. i end
P.K = K
function P.letter(c) return P.m.at[c] end
function P.open(c) for i, e in pairs(P.m.ent) do if e.c == c then P.st.open[K[i]] = true end end end
function P.is_open(c) return P.st.open[K[P.m.at[c]]] end
function P.used(c, v) local k = K[P.m.at[c]]; if v ~= nil then P.st.used[k] = v or nil end return P.st.used[k] end
function P.remove(c) for i, e in pairs(P.m.ent) do if e.c == c then P.st.gone[K[i]] = true end end end
P.fetch, P.store = function() end, function() end -- index.lua keeps the stations left behind in files
-- Variants follow the original spawn order, independent of movement and RNG.
local looks = {
  arsenal = { raider = {'veil', 'hose', 'hazmat'} },
  uzlovaya = { raider = {'bandit', 'ranger'} },
  prospekt = { raider = {'sniper'} }, kazarma = { guard = {'shield'} },
  botanika = { listener = {'fungus'}, rats = {'beetle', 'spider'}, dog = {'mastiff'} },
  rechnaya = { listener = {'lizard'}, rats = {'albino'} },
  zarechnaya = { listener = {'bat'}, rats = {'mole'} },
  depo = { listener = {'boar'} },
}
function P.enter(id)
  local S = G.S
  local m = P.build(id)
  if m.d.ready then m.d.ready(m) end
  local st = S.st[id] or P.fetch(id)
  S.st[id] = st
  if not st then
    st = { open = {}, used = {}, gone = {}, marks = {}, foes = {}, seen = '', first = S.day }
    S.st[id] = st
    for i, e in pairs(m.ent) do -- enemies come alive once
      if e.d.foe and (not e.d.when or e.d.when()) then st.foes[#st.foes + 1] = { k = e.d.foe, i = i, hp = P.hp(e.d.foe), al = 0, c = e.c, front = e.front, pose = e.d.pose } end
    end
    table.sort(st.foes, function(a, b) return a.i < b.i end)
  end
  if looks[id] then
    local counts = {}
    for _, foe in ipairs(st.foes) do
      local k = foe.k
      counts[k] = (counts[k] or 0) + 1
      if looks[id][k] then foe.skin = foe.skin or looks[id][k][counts[k]] end
    end
  end
  P.m, P.st = m, st
  P.seen = {}
  for i = 1, #st.seen do
    local v = tonumber(st.seen:sub(i, i), 16)
    for b = 0, 3 do if v & (1 << b) ~= 0 then P.seen[(i - 1) * 4 + b + 1] = true end end
  end
  return m
end
function P.keep() -- what has been seen, four cells in a letter
  if not P.m then return end
  local out, seen = {}, P.seen
  for i = 1, P.m.w * P.m.h, 4 do
    out[#out + 1] = ('0123456789abcdef'):sub((seen[i] and 1 or 0) + (seen[i + 1] and 2 or 0) + (seen[i + 2] and 4 or 0) + (seen[i + 3] and 8 or 0) + 1):sub(1, 1)
  end
  P.st.seen = table.concat(out)
end
P.HP = { dog = 6, rats = 4, listener = 14, guard = 11, raider = 9, shram = 18 }
function P.hp(k) return P.HP[k] end

function P.i(x, y) return y * P.m.w + x + 1 end
function P.xy(i) return (i - 1) % P.m.w, (i - 1) // P.m.w end
function P.inside(x, y) return x >= 0 and y >= 0 and x < P.m.w and y < P.m.h end
-- the thing in a cell, unless it is gone or its time has not come
function P.ent(i)
  local e = P.m.ent[i]
  if not e or e.d.foe or P.st.gone[K[i]] or e.d.when and not e.d.when() then return end
  return e.d, e.c
end
function P.wall(i) -- does it stop a step and the eye
  local c = P.m.cell[i]
  if c == 0 then return false end
  if c == nil then return true end
  if P.st.open[K[i]] then return false end
  return true
end
function P.damage(i) return P.st.damage and P.st.damage[K[i]] or 0 end
function P.destructible(k) return k and P.SOLID[k] and k:sub(1,3) ~= 'it_' end
function P.cover(i,e)
  return e and P.destructible(e.prop) and P.damage(i) < 2
end
function P.block(i) -- does it stop a step: walls and big things
  if P.wall(i) then return true end
  local e = P.ent(i)
  return e ~= nil and (e.npc ~= nil or e.prop ~= nil and P.SOLID[e.prop] == true and (P.damage(i) < 2 or e.prop == 'car' or e.prop == 'jeep' or e.prop == 'van' or e.prop == 'wagon' or e.prop == 'trolley' or e.prop == 'genset'))
end
function P.share() -- how much of the place has been seen, in hundredths
  local n, all = 0, 0
  for i in pairs(P.m.room) do all = all + 1; if P.seen[i] then n = n + 1 end end
  return n * 100 // math.max(1, all)
end
function P.face(i, here) -- here: the room from which one looks
  if P.m.d.face then local f = P.m.d.face(P.m, i, here); if f then return f end end
  local f, e = P.m.face[i], P.m.ent[i]
  local rel = P.m.rel and P.m.rel[i]
  if rel and rel[here] then return rel[here] end
  if e and e.d.wall and not (e.d.when and not e.d.when()) then local w = e.d.wall; if P.st.used[K[i]] and AFTER[w] then w = AFTER[w] end; return f .. '+' .. w end
  return f
end
function P.foe(i) for _, d in ipairs(P.st.foes) do if d.i == i and d.hp > 0 then return d end end end

-- every face the station can show, for the build
function P.faces(id)
  local m, out = P.build(id), {}
  for _, f in ipairs(m.d.faces or {}) do out[f] = true end
  for i, f in pairs(m.face) do
    local e = m.ent[i]
    if f == 'train_cab' then out.train = true end
    if e and e.d.wall then out[f .. '+' .. e.d.wall] = true; if AFTER[e.d.wall] then out[f .. '+' .. AFTER[e.d.wall]] = true end; if e.d.when then out[f] = true end else out[f] = true end
  end
  if not m.d.outside then
    local high={}
    out[m.d.walls[1]]=true
    for name in pairs(out) do
      if name~='house' and name:sub(1,5)~='train' then high['hall_'..name]=true end
    end
    for name in pairs(high) do out[name]=true end
  end
  for i, r in pairs(m.rel or {}) do for room, name in pairs(r) do out[(P.hall(m, m.rooms[room].at) and 'hall_' or '') .. name] = true end end
  return out
end

-- ---- distances: from a cell over the floor; mode 'under' passes closed doors ----
function P.paths(from, mode, limit)
  local far, list, n, W = { [from] = 0 }, { from }, 1, P.m.w
  local cell, open, step = P.m.cell, P.st.open, { 1, -1, W, -W }
  limit = limit or 14
  while list[n] do
    local i = list[n]
    local f = far[i] + 1
    if f > limit then break end
    for k = 1, 4 do
      local q = i + step[k]
      if not far[q] then
        local c = cell[q]
        if c == 0 or c and (open[K[q]] or mode and c == 2) then
          local e = P.m.ent[q]
          if not e or not P.block(q) then far[q] = f; list[#list + 1] = q end
        end
      end
    end
    n = n + 1
  end
  return far
end
function P.clear(a, b, things) -- a straight line of sight between two cells
  local x, y = P.xy(a); local u, v = P.xy(b)
  local dx, dy = u - x, v - y
  local n = math.max(math.abs(dx), math.abs(dy)) * 2
  for q = 1, n - 1 do
    local i = P.i(math.floor(x + dx * q / n + .5), math.floor(y + dy * q / n + .5))
    if i ~= a and i ~= b then
      if P.wall(i) then return false end
      if things then local e = P.ent(i); if P.cover(i,e) then return false, i end end
    end
  end
  return true
end
function P.look(x, y, d) -- marks what the player sees now
  local seen, W = P.seen, P.m.w
  local me = P.i(x, y)
  for a = -1, 1 do for b = -1, 1 do if P.inside(x + a, y + b) then seen[me + a + b * W] = true end end end
  for f = 1, 6 do for s = -f, f do
    local u, v = x + f * DX[d] - s * DY[d], y + f * DY[d] + s * DX[d]
    if P.inside(u, v) then
      local i = P.i(u, v)
      if not seen[i] and P.clear(me, i) then
        seen[i] = true
        if not P.wall(i) then for a = -1, 1 do for b = -1, 1 do local q = i + a + b * W; if P.inside(u + a, v + b) and P.wall(q) then seen[q] = true end end end end
      end
    end
  end end
end
return P
