-- The rules: no drawing and no device calls here. A run is a plain table that ctx.state can keep.
local W = require('world')
local DX, DY = W.DX, W.DY
local R = { VERSION = 3, HP = 8, SIGHT = 5, DARK = 2, MEMORY = 6 }

-- the weapons: cartridges (1 pistol, 2 shotguns, 3 rifle), magazine, damage by distance, how far the shot is heard
R.GUNS = {
  { id = 'knife', mag = 0, dmg = { 2 } },
  { id = 'pistol', ammo = 1, mag = 6, dmg = { 2, 2, 2, 2, 2 }, noise = 6 },
  { id = 'double', ammo = 2, mag = 2, dmg = { 8, 6, 3, 2, 1 }, noise = 99 },
  { id = 'pump', ammo = 2, mag = 5, dmg = { 5, 4, 2, 1, 1 }, noise = 99, push = true },
  { id = 'rifle', ammo = 3, mag = 3, dmg = { 6, 6, 6, 6, 6 }, noise = 99, pierce = true },
}
-- the enemies: steps in a turn; smell and hear are distances along the corridors
R.FOES = {
  dog = { hp = 4, dmg = 1, steps = 1 },
  rats = { hp = 2, dmg = 1, steps = 2, smell = 3, doors = 'under' },
  listener = { hp = 8, dmg = 2, steps = 1, hear = 3, slow = true },
  guard = { hp = 6, dmg = 2, steps = 1, doors = 'open', gun = true },
}

R.DOORS = {}
for y = 0, W.h - 1 do for x = 0, W.w - 1 do
  if W.cell(x, y) == 'D' then R.DOORS[#R.DOORS + 1] = { x = x, y = y, id = #R.DOORS == 0 and 'a' or 'b' } end
end end

function R.door(x, y)
  for i = 1, #R.DOORS do local d = R.DOORS[i]; if d.x == x and d.y == y then return d end end
end
function R.solid(p, x, y)
  if x < 0 or y < 0 or x >= W.w or y >= W.h then return true end
  local c = W.open[y * W.w + x + 1]
  return not c or c == 'D' and not p['door_' .. R.door(x, y).id]
end
function R.ahead(p, f, s) -- f cells forward, s cells to the right
  local dx, dy = DX[p.d], DY[p.d]
  s = s or 0
  return p.x + f * dx - s * dy, p.y + f * dy + s * dx
end
function R.foe_at(p, x, y)
  for i = 1, #p.foes do local d = p.foes[i]; if d.hp > 0 and d.x == x and d.y == y then return d end end
end
function R.lit(p) return p.lamp or p.power end

-- the enemy in front of the player and how far it is
function R.aim(p)
  for i = 1, R.lit(p) and R.SIGHT or 1 do
    local x, y = R.ahead(p, i)
    if R.solid(p, x, y) then return end
    local d = R.foe_at(p, x, y)
    if d then return d, i end
  end
end

function R.look(p) -- marks what the player has seen: 1 seen, 2 walked
  for i = 0, R.lit(p) and 4 or 1 do
    local x, y = R.ahead(p, i)
    if W.cell(x, y) ~= '#' or x >= 0 and y >= 0 and x < W.w and y < W.h then
      local k = W.key(x, y)
      p.seen[k] = i == 0 and 2 or math.max(1, p.seen[k])
    end
    if R.solid(p, x, y) then break end
    for s = -1, 1, 2 do
      local a, b = R.ahead(p, i, s)
      if a >= 0 and b >= 0 and a < W.w and b < W.h then local k = W.key(a, b); p.seen[k] = math.max(p.seen[k], 1) end
    end
  end
end

local function join(p, list)
  for _, f in ipairs(list) do p.foes[#p.foes + 1] = { k = f[1], x = f[2], y = f[3], hp = R.FOES[f[1]].hp, alert = f[4] or 0 } end
end
function R.new()
  local p = { v = R.VERSION, x = W.start.x, y = W.start.y, d = W.start.d, lamp = true, hp = R.HP, n = 0, bites = 0, kills = 0,
    w = 2, own = { true, true, false, false, false }, mag = { 0, 6, 0, 0, 0 }, box = { 0, 0, 0 },
    power = false, call = false, done = false, got = {}, notes = {}, foes = {}, seen = {} }
  join(p, W.foes)
  for i = 1, W.w * W.h do p.seen[i] = 0 end
  R.look(p)
  return p
end
function R.valid(p)
  return type(p) == 'table' and p.v == R.VERSION and type(p.seen) == 'table' and #p.seen == W.w * W.h and type(p.foes) == 'table'
    and type(p.mag) == 'table' and #p.mag == #R.GUNS and type(p.box) == 'table' and #p.box == 3 and type(p.own) == 'table' and R.GUNS[p.w] ~= nil
    and type(p.x) == 'number' and type(p.hp) == 'number' and type(p.got) == 'table' and type(p.notes) == 'table'
end

-- what the big button does now
function R.can_load(p, w)
  local g = R.GUNS[w or p.w]
  return g.ammo and p.box[g.ammo] > 0 and p.mag[w or p.w] < g.mag
end
function R.action(p)
  local foe, far = R.aim(p)
  local empty = p.mag[p.w] == 0
  if foe then
    if not empty then return 'fire' end
    if R.can_load(p) then return 'load' end
    if far == 1 then return 'hit' end
  end
  local x, y = R.ahead(p, 1)
  local c = W.cell(x, y)
  if c == 'D' then return R.solid(p, x, y) and 'open' or 'close' end
  if c == 'G' then return 'phone' end
  local b = W.board
  if p.x == b.x and p.y == b.y and p.d == b.d and not p.power then return 'power' end
  return foe and 'far' or empty and R.can_load(p) and 'load' or 'examine'
end

local function straight(p, d) -- does the enemy have the player in a straight free line?
  local a, b = p.x - d.x, p.y - d.y
  if a ~= 0 and b ~= 0 then return false end
  local n = math.abs(a) + math.abs(b)
  if n > (R.lit(p) and R.SIGHT or R.DARK) then return false end
  for i = 1, n - 1 do if R.solid(p, d.x + a // n * i, d.y + b // n * i) then return false end end
  return true
end
-- steps from every cell to the player; closed doors are walls for those who cannot pass them
local SIDES = { -W.w, 1, W.w, -1 }
local function paths(p, through)
  local shut = {}
  if not through then for _, d in ipairs(R.DOORS) do if not p['door_' .. d.id] then shut[W.key(d.x, d.y)] = true end end end
  local start = W.key(p.x, p.y)
  local far, list, n, open = { [start] = 0 }, { start }, 1, W.open
  local i = 1
  while i <= n do
    local at = list[i]
    local f = far[at] + 1
    for k = 1, 4 do
      local to = at + SIDES[k] -- the map has a wall all around, so a step never leaves it
      if open[to] and not far[to] and not shut[to] then far[to] = f; n = n + 1; list[n] = to end
    end
    i = i + 1
  end
  return far
end
function R.noise(p, reach) -- a shot is not heard behind a closed door
  local far = paths(p)
  for _, d in ipairs(p.foes) do local n = far[W.key(d.x, d.y)]; if n and n <= reach then d.alert = R.MEMORY end end
end

local function hurt(p, ev, d)
  local n = R.FOES[d.k].dmg
  p.hp = math.max(0, p.hp - n); p.bites = p.bites + 1
  ev.bite, ev.loss = d.k, (ev.loss or 0) + n
  if p.hp == 0 then ev.dead = true end
end
local function walk(p, ev, d, far, how) -- one step closer to the player; false when there is no way
  local best, bx, by = far[W.key(d.x, d.y)] or 999
  for k = 1, 4 do
    local a, b = d.x + DX[k], d.y + DY[k]
    local f = (a ~= p.x or b ~= p.y) and far[W.key(a, b)]
    if f and f < best and not R.foe_at(p, a, b) then best, bx, by = f, a, b end
  end
  if not bx then return false end
  if R.solid(p, bx, by) then -- a closed door
    if how == 'open' then p['door_' .. R.door(bx, by).id] = true; ev.door = true; return false end
    local a, b = 2 * bx - d.x, 2 * by - d.y -- rats squeeze under it, they do not stay inside
    if a == p.x and b == p.y or R.solid(p, a, b) or R.foe_at(p, a, b) then return false end
    d.x, d.y = a, b
    return false
  end
  d.x, d.y = bx, by
  return true
end
local function foes(p, ev)
  local near, any
  for _, d in ipairs(p.foes) do
    if d.hp > 0 then
      local K = R.FOES[d.k]
      local far
      if K.doors then any = any or paths(p, true); far = any elseif K.hear or d.alert > 0 then near = near or paths(p); far = near end
      local n = far and far[W.key(d.x, d.y)] or 999
      local before, sees = d.alert, nil
      if K.smell then sees = n <= K.smell elseif K.hear then sees = ev.step and n <= K.hear else sees = straight(p, d) end
      if sees then d.alert = R.MEMORY end
      if d.alert > 0 then
        if not far then near = near or paths(p); far = near end
        if d.rest then d.rest = nil -- the blind one acts every other turn
        elseif K.gun and sees then
          if d.aim then d.aim = nil; hurt(p, ev, d); ev.shot = true else d.aim = true; ev.aim = true end
        elseif not K.gun and math.abs(p.x - d.x) + math.abs(p.y - d.y) == 1 then hurt(p, ev, d); d.rest = K.slow
        else
          d.aim = nil
          for _ = 1, K.steps do
            if math.abs(p.x - d.x) + math.abs(p.y - d.y) == 1 or not walk(p, ev, d, far, K.doors) then break end
          end
          d.rest = K.slow
        end
        if ev.dead then return end
        if not sees then d.alert = d.alert - 1 end
        if before == 0 then ev.noticed = d.k end
      else d.aim, d.rest = nil, nil end
    end
  end
end

local function pick(p, ev)
  for _, it in ipairs(W.items) do
    if it.x == p.x and it.y == p.y and not p.got[it.id] then
      if it.kind == 'medkit' and p.hp >= R.HP then ev.full = true
      else
        p.got[it.id] = true
        ev.item = it
        if it.kind == 'ammo' then p.box[it.a] = p.box[it.a] + it.n
        elseif it.kind == 'gun' then p.own[it.g] = true; p.mag[it.g] = R.GUNS[it.g].mag; p.w = it.g -- found loaded, taken in hand
        elseif it.kind == 'medkit' then p.hp = math.min(R.HP, p.hp + 4)
        else p.notes[#p.notes + 1] = it.n end
      end
    end
  end
end

local function strike(p, ev, d, n) -- damage to one enemy
  d.hp = math.max(0, d.hp - n); d.alert = R.MEMORY
  ev.foe, ev.dmg = d.k, n
  if d.hp == 0 then ev.kill = d.k; p.kills = p.kills + 1 end
end
local function fire(p, ev)
  local g = R.GUNS[p.w]
  p.mag[p.w] = p.mag[p.w] - 1
  ev.gun = p.w
  R.noise(p, g.noise)
  for i = 1, R.SIGHT do
    local x, y = R.ahead(p, i)
    if R.solid(p, x, y) then return end
    local d = R.foe_at(p, x, y)
    if d then
      strike(p, ev, d, g.dmg[i])
      if g.push and d.hp > 0 then -- buckshot throws it back and spoils its aim
        local a, b = R.ahead(p, i + 1)
        if not R.solid(p, a, b) and not R.foe_at(p, a, b) then d.x, d.y = a, b; ev.push = true end
        d.aim = nil
      end
      if not g.pierce then return end
    end
  end
end

-- One command of the player. Returns what happened; ev.turn is true when it took a turn.
function R.play(p, k)
  local ev = {}
  if p.hp <= 0 or p.done then return ev end
  if k == 'lamp' then p.lamp = not p.lamp; ev.lamp = true; R.look(p); return ev end -- the switch is free
  if type(k) == 'number' then if p.own[k] then p.w = k; ev.swap = true end; return ev end -- so is another weapon
  if k == 'left' then p.d = (p.d + 2) % 4 + 1
  elseif k == 'right' then p.d = p.d % 4 + 1
  elseif k == 'up' or k == 'down' then
    local x, y = R.ahead(p, k == 'up' and 1 or -1)
    local d = R.foe_at(p, x, y)
    if d then ev.blocked = d.k; return ev end
    if R.solid(p, x, y) then ev.blocked = W.cell(x, y) == 'D' and 'door' or W.cell(x, y) == 'G' and 'gate' or 'wall'; return ev end
    p.x, p.y = x, y
    ev.step = true
    pick(p, ev)
  elseif k == 'act' or k == 'load' then
    local a = k == 'load' and (R.can_load(p) and 'load' or 'full') or R.action(p)
    ev.act = a
    if a == 'fire' then fire(p, ev)
    elseif a == 'hit' then strike(p, ev, (R.aim(p)), p.w == 1 and 2 or 1) -- the butt is worse than the knife
    elseif a == 'load' then
      local g = R.GUNS[p.w]
      local n = math.min(g.mag - p.mag[p.w], p.box[g.ammo])
      p.mag[p.w] = p.mag[p.w] + n; p.box[g.ammo] = p.box[g.ammo] - n
    elseif a == 'open' or a == 'close' then
      p['door_' .. R.door(R.ahead(p, 1)).id] = a == 'open'
    elseif a == 'power' then p.power = true
    elseif a == 'phone' then
      if not p.power then ev.act = 'dead_line'; return ev end
      if p.call then ev.act = 'called'; return ev end
      p.call = true
      join(p, W.late) -- the way home is no longer empty
    else return ev end
  else return ev end
  ev.turn = true
  p.n = p.n + 1
  foes(p, ev)
  R.look(p)
  if p.call and p.hp > 0 and p.x == W.start.x and p.y == W.start.y then p.done = true; ev.done = true end
  return ev
end

function R.rank(p)
  if #p.notes == 3 and p.bites == 0 then return 'Начальник смены' end
  if p.bites == 0 then return 'Тихий ход' end
  if #p.notes == 3 then return 'Дежурный по депо' end
  if p.hp == 1 then return 'На последнем дыхании' end
  return 'Обходчик'
end
return R
