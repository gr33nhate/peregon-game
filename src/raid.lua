-- A walk through a station: steps, shots, things in the way, enemies. One call of R.play is one action of the player.
local G, P, B = require('game'), require('place'), require('base')
local R = {}
local DX, DY, K = P.DX, P.DY, P.K
local min, max, abs, floor = math.min, math.max, math.abs, math.floor
local S, st, m, p
-- p: { id, x, y, d } - where the hero is; kept in S.raid
R.FOES = {
  dog = { { 'Пёс', 'Dog' }, dmg = 2, steps = 1, acc = 80, xp = 3 }, rats = { { 'Крысы', 'Rats' }, dmg = 1, steps = 2, smell = 3, doors = 'under', acc = 85, xp = 2 },
  listener = { { 'Слухач', 'Listener' }, dmg = 4, steps = 1, hear = 3, slow = true, acc = 85, xp = 7 },
  guard = { { 'Постовой', 'Sentry' }, dmg = 3, steps = 1, doors = 'open', gun = true, acc = 75, xp = 6, man = true, pic = 'man_guard', side = 'mil' },
  raider = { { 'Мародёр', 'Raider' }, dmg = 2, steps = 1, doors = 'open', gun = true, acc = 62, xp = 5, man = true, pic = 'man_raider' },
  shram = { { 'Шрам', 'Scar' }, dmg = 3, steps = 1, doors = 'open', gun = true, acc = 78, xp = 12, man = true, pic = 'man_shram' },
}
local names = {
  mole = {'Крот','Mole'}, bat = {'Нетопырь','Bat'}, lizard = {'Ящер','Lizard'},
  beetle = {'Жук','Beetle'}, spider = {'Паук','Spider'}, boar = {'Кабан','Boar'},
  mastiff = {'Мастиф','Mastiff'}, albino = {'Альбинос','Albino'}, fungus = {'Споровик','Spore carrier'},
}
local crouch = { sniper = true, shield = true, ranger = true, bandit = true }
R.INTENT = { aim = { 'целится', 'takes aim' }, near = { 'рядом', 'close' }, hunt = { 'идёт к тебе', 'comes for you' }, calm = { 'не видит тебя', 'has not noticed you' }, reel = { 'сбит с толку', 'staggers' },
  many = { aim = { 'сейчас прыгнут', 'are about to leap' }, near = { 'рядом', 'are close' }, hunt = { 'бегут к тебе', 'come for you' }, calm = { 'не видят тебя', 'have not noticed you' }, reel = { 'сбиты с толку', 'stagger' } } }
-- what may lie in a box: weight, thing, from, to
R.LOOT = {
  junk = { { 44, 'parts', 2, 4 }, { 10, 'rag', 1, 1 }, { 10, 'a9', 2, 5 }, { 11, 'food', 1, 1 }, { 9, 'token', 1, 4 }, { 13, 'elec', 1, 2 }, { 5, 'pick', 1, 1 }, { 10 } },
  food = { { 45, 'food', 2, 3 }, { 35, 'water', 1, 2 }, { 8, 'tea', 1, 1 }, { 12 } },
  med = { { 30, 'bandage', 1, 2 }, { 26, 'meds', 1, 2 }, { 14, 'medkit', 1, 1 }, { 10 } },
  arms = { { 34, 'a9', 4, 9 }, { 26, 'a12', 2, 5 }, { 14, 'a7', 2, 4 }, { 16, 'rag', 1, 2 }, { 10, 'parts', 1, 3 } },
  tech = { { 22, 'parts', 1, 4 }, { 40, 'elec', 1, 2 }, { 10, 'pick', 1, 2 }, { 8, 'filter', 1, 1 }, { 10 } },
  locker = { { 15, 'token', 2, 6 }, { 14, 'parts', 1, 3 }, { 7, 'elec', 1, 1 }, { 14, 'bandage', 1, 1 }, { 14, 'food', 1, 1 }, { 12, 'rag', 1, 1 }, { 8, 'tea', 1, 1 }, { 10, 'a9', 2, 6 }, { 6, 'pick', 1, 1 }, { 6, 'filter', 1, 1 }, { 14 } },
  street = { { 24, 'food', 1, 2 }, { 18, 'elec', 1, 2 }, { 16, 'meds', 1, 2 }, { 12, 'token', 3, 8 }, { 12, 'filter', 1, 1 }, { 12 } },
}

function R.bind()
  S = G.S; p = S.raid
  if p then
    m = P.enter(p.id); st = P.st
    -- A save can be on a doorway or floor tile changed in a newer plan.
    local i=P.i(p.x,p.y)
    if P.block(i) then
      for d=1,4 do
        local x,y=p.x+DX[d],p.y+DY[d]
        if P.inside(x,y) and not P.block(P.i(x,y)) and not P.foe(P.i(x,y)) then
          p.x,p.y=x,y; break
        end
      end
    end
    P.look(p.x, p.y, p.d)
  else
    m,st=nil,nil; P.release()
  end
  R.p = p
end
function R.go(id, at) -- arrive at a station; at: the letter of the gate we come from
  S = G.S
  local home = P.build(id).d.home
  local first = not home and not S.fl['been_' .. id]
  if not home then S.fl['been_' .. id] = true end
  S.raid = { id = id, x = 1, y = 1, d = 1 }
  p = S.raid; m = P.enter(id); st = P.st
  local i = m.at[at or m.d.start]
  local x, y = P.xy(i)
  local e = m.ent[i].d
  if e.exit then -- stand in front of the gate, back to it
    for d = 1, 4 do local u, v = x + DX[d], y + DY[d]; if (at~='stairs' or d==require('surface').stairs[id][3]) and P.inside(u, v) and not P.block(P.i(u, v)) then p.x, p.y, p.d = u, v, d; break end end
  else p.x, p.y, p.d = x, y, e.face or 1 end
  P.look(p.x, p.y, p.d)
  R.p = p
  if home then return end
  if not m.d.parent and at~='stairs' then G.count('raids') end
  if first and id ~= 'intro' and not m.d.outside and B.has('radio', 3) then for i = 1, m.w * m.h do P.seen[i] = true end end -- the map of the tunnels in the radio room
  if first and m.d.first then m.d.first() end
  return first
end
function R.leave()
  local id = S.raid.id
  if not m.d.home then S.share = S.share or {}; S.share[id] = P.share() end
  P.keep()
  if not m.d.home then P.store(id, st) end
  S.st[id], S.raid = nil, nil
  R.bind()
end

local function me() return P.i(p.x, p.y) end
R.me = me
function R.ahead(n) local x, y = p.x + DX[p.d] * n, p.y + DY[p.d] * n; if P.inside(x, y) then return P.i(x, y) end end
function R.room() local n = m.room[me()]; return n and m.rooms[n].name or m.d.name, n end
local ev -- what has happened in this action: for the screen
local wake
function R.outside() return m.d.outside end
function R.goal() local g = m.d.goal; return type(g) == 'function' and g() or g end
function R.peace() return m.d.peace end
function R.noise(n) ev = ev or {}; wake(me(), n or 99) end

-- ---- the target ----
function R.aim() -- the first enemy in the line of fire: enemy, steps
  for n = 1, 5 do
    local i = R.ahead(n)
    if not i or P.wall(i) then return end
    local f = P.foe(i)
    if f then return f, n end
    local e = P.ent(i)
    if P.cover(i,e) or e and e.npc then return end
  end
end
function R.accuracy(n, aimed)
  local h, id = S.hero, S.hero.hand
  local g, gun = G.GUNS[id], G.gun(id)
  local a = g.acc[n]
  if not a then return 0 end
  a = a + 4 * (gun and h.shoot or h.force) + (gun and G.perk('steady') and 8 or 0) + (G.gift(gun and 'shoot' or 'force') < 0 and -6 or 0) + (aimed and 25 or 0)
  if gun and gun[2] < 50 then a = a - floor(50 - gun[2]) // 2 end
  return floor(G.clamp(a, 5, 98))
end

function wake(i, reach, who) -- a noise: a closed door stops it
  local far = P.paths(i, nil, reach > 20 and 40 or reach)
  for _, f in ipairs(st.foes) do if f.hp > 0 and far[f.i] then f.al = max(f.al, 9); f.to = i end end
end
local function loot(e, i)
  local t, n = e.loot, 0
  if type(t) == 'function' then t = t() end
  local got = {}
  local function add(id, k, c)
    if G.GUNS[id] and G.own(id) then id, k = 'parts', 4 end
    local left = G.give(id, k, c)
    if left > 0 then
      local key = K[i]
      st.left = st.left or {}; st.left[key] = st.left[key] or {}
      table.insert(st.left[key], id .. ':' .. (G.GUNS[id] and k or left) .. ':' .. floor(c or 60))
    end
    if left < k or G.GUNS[id] and left == 0 then got[#got + 1] = G.L(G.name(id)) .. (not G.GUNS[id] and k - left > 1 and ' ×' .. k - left or '') end
    if left > 0 then ev.full = true end
  end
  if type(t) == 'string' then
    if t == 'tech' then add('parts', 1 + G.rnd(2) + (G.perk('scrap') and 1 or 0)) end -- a box of tools never lets you down
    for _ = 1, G.rnd(2) + (e.rich or 0) do
      local w = {}
      for _, q in ipairs(R.LOOT[t]) do w[#w + 1] = { q[1], q } end
      local q = G.weighted(w)
      if q and q[2] then local k = q[3] + G.rnd(q[4] - q[3] + 1) - 1; if q[2] == 'parts' and G.perk('scrap') then k = k + 1 end; add(q[2], k) end
    end
  elseif t then for _, q in ipairs(t) do add(q[1], q[2] or 1, q[3]) end end
  if e.get then e.get() end
  G.count('searched')
  if #got > 0 then G.say({ 'Найдено: {x}', 'Found: {x}' }, { x = table.concat(got, ', ') }) elseif not ev.full and not e.get then G.say { 'Пусто', 'Empty' } end
  if ev.full then G.say { 'Рюкзак полон, остальное лежит здесь', 'The backpack is full, the rest stays here' } end
end
local function relief(i) -- things that did not fit are picked up later
  local key = K[i]
  local l = st.left and st.left[key]
  if not l then return end
  local got, keep = {}, {}
  for _, q in ipairs(l) do
    local id, n, c = q:match('([^:]+):(%d+):(%d+)'); n, c = tonumber(n), tonumber(c)
    local left = G.give(id, n, c)
    if G.GUNS[id] and left > 0 then keep[#keep + 1] = q
    else
      if left < n or G.GUNS[id] then got[#got + 1] = G.L(G.name(id)) end
      if left > 0 then keep[#keep + 1] = id .. ':' .. left .. ':60' end
    end
  end
  st.left[key] = #keep > 0 and keep or nil
  if #got > 0 then G.say({ 'Найдено: {x}', 'Found: {x}' }, { x = table.concat(got, ', ') }) else G.say { 'Рюкзак полон', 'The backpack is full' } end
  return true
end

local function craft() return ev and ev.melee and 'force' or 'shoot' end -- what a fight teaches: a knife strength, a gun shooting
local function die(f, how) -- an enemy is out of the way
  f.hp = 0; f.am = nil
  local F = R.FOES[f.k]
  if how == 'kill' then
    G.count('kills'); if F.man then G.count('killmen'); if F.side then G.rep(F.side, -8) end else end
    G.xp(craft(), F.xp); ev.kill = f.k; ev.killName = names[f.skin]
    f.down = p.d
  end
  local e
  for _, q in pairs(m.ent) do if q.c == f.c and q.d.foe then e = q.d end end
  if how ~= 'gone' and F.man then -- what he carried
    if how == 'spare' then f.spared = true end
    if not P.wall(f.i) then st.drop = st.drop or {}; st.drop[K[f.i]] = f.k end
  end
  if e and e.fall then e.fall(how) end
end
R.die = function(f, how) ev = ev or {}; die(f, how) end
function R.peaceful(f) local s = R.FOES[f.k].side; return s ~= nil and not f.mad and not st.war and (m.d.truce or G.rep(s) >= 20) end
-- One short history per station, independent of where the wounded move.
local function bleed(i)
  local trail = st.blood or {}
  st.blood = trail
  local dir
  local x,y = P.xy(i)
  for a=0,3 do
    local d = (p.d-1+a)%4+1
    local u,v = x+DX[d],y+DY[d]
    if P.inside(u,v) and P.wall(P.i(u,v)) then dir=d; break end
  end
  for j=#trail,1,-1 do
    if trail[j][1]==i then table.remove(trail,j); break end
  end
  if #trail >= 24 then table.remove(trail,1) end
  trail[#trail+1] = {i,dir}
end
local function wound(f, n)
  if n>0 then bleed(f.i) end
  local side = R.FOES[f.k].side
  if R.peaceful(f) then st.war = true; G.rep(side, -20); G.count('cruel'); G.say { 'Они не хотели драться. Теперь хотят', 'They did not want a fight. Now they do' } end
  f.hp = f.hp - n; f.al = 9; f.to = me(); ev.hit = f.k; ev.dmg = (ev.dmg or 0) + n
  G.count('hits'); G.xp(craft(), 1)
  if f.hp <= 0 then die(f, 'kill'); return end
  local F = R.FOES[f.k]
  if F.man and G.perk('fear') and f.hp * 3 <= P.hp(f.k) and G.luck(50) then die(f, 'spare'); G.count('spared'); G.say { 'Враг бросает оружие и уходит', 'He drops the gun and walks away' } end
end
local function hurt_me(n, f)
  if G.perk('thick') then n = max(1, n - 1) end
  if n >= S.hero.hp and G.perk('second') and S.fl.second ~= S.day then S.fl.second = S.day; n = S.hero.hp - 1; G.say { 'Второе дыхание: ты ещё стоишь', 'Second wind: you are still standing' } end
  G.hurt(n); ev.loss = (ev.loss or 0) + n; ev.by = f and f.k
  if S.hero.hp == 0 then ev.dead = true end
end
-- Damage belongs to a cell, never to a shared map definition or its loot flag.
local function damage(i, amount, from)
  st.damage = st.damage or {}
  local stage = min(2, P.damage(i) + amount)
  local kind = m.ent[i].d.prop
  if stage == 2 and (kind == 'bin' or kind == 'lamp' or kind == 'extinguisher') and from then
    st.fall = st.fall or {}
    st.fall[K[i]] = from
  end
  if stage==2 then m.revision=(m.revision or 0)+1 end
  st.damage[K[i]] = stage
  return stage
end
local function blast(i) -- a barrel
  damage(i,2); st.gone[K[i]] = true; ev.blast = true
  local x, y = P.xy(i)
  G.say { 'Бочка взрывается!', 'The barrel blows up!' }
  for a = -1, 1 do for b = -1, 1 do
    local q = P.inside(x + a, y + b) and P.i(x + a, y + b)
    if q then
      local f = P.foe(q); if f then wound(f, 10) end
      if q == me() then hurt_me(5) end
      if m.cell[q] == 4 and not st.open[K[q]] then st.open[K[q]] = true; G.count('secrets') end
      local e = P.ent(q)
      if P.cover(q,e) then
        if e.prop == 'barrel' then blast(q)
        else damage(q,2, a~=0 and (a>0 and 2 or 4) or (b>0 and 3 or 1)); if e.prop == 'crate' then st.gone[K[q]] = true end end
      end
    end
  end end
  wake(i, 99)
end
local function trace(i, g, w) -- a mark on the wall or the wall breaks
  local key = K[i] .. '_' .. p.d
  local l = st.marks[key] or ''
  if #l < 6 then
    if not st.marks[key] then st.nm = (st.nm or 0) + 1; if st.nm > 40 then for k in pairs(st.marks) do if k ~= key then st.marks[k] = nil; break end end end end
    st.marks[key] = l .. (g.trace == 'scratch' and 'x' or g.trace:sub(1, 1))
  end
  ev.wall = g.trace
  if m.cell[i] == 4 and w > 0 then
    st.weak = st.weak or {}
    local n = (st.weak[K[i]] or 0) + w
    st.weak[K[i]] = n
    if n >= 4 then st.open[K[i]] = true; st.weak[K[i]] = nil; ev.broke = true; G.count('secrets'); G.say { 'Стена рушится! За ней проход', 'The wall comes down! There is a way behind it' }
    else G.say { 'Трещина пошла дальше', 'The crack grows' } end
  end
end
local soft = { tree=true, pine=true, birch=true, shrub=true, plants=true,
  crate=true, table=true, chair=true, bench=true }
local function scratch(i)
  st.scuff=st.scuff or {}; st.scuff[K[i]]=true
  ev.wall='scratch'
  G.say{'Осталась царапина','Only a scratch'}
end
local function fire(aimed,hammer)
  local h, id = S.hero, S.hero.hand
  local g, gun = G.GUNS[id], G.gun(id)
  local part = 1 -- a burst with too few cartridges is weaker
  if gun then
    local n = min(g.burst or 1, gun[3])
    part = n / (g.burst or 1)
    gun[3] = gun[3] - n; G.count('shots')
    local wear = g.wear * (1 - .08 * h.shoot) * (G.perk('saver') and .5 or 1)
    gun[2] = max(0, floor((gun[2] - wear) * 10 + .5) / 10)
    if gun[2] < 50 and G.luck(floor((50 - gun[2]) * (G.perk('calm') and .23 or .7))) then ev.jam = true; G.say { 'Осечка! Оружие пора чинить', 'Misfire! The weapon needs repair' }; return end
    ev.gun = id
    wake(me(), id == 'pistol' and G.perk('quiet') and 2 or g.noise)
  else ev.gun = hammer and 'hammer' or id; ev.melee = not hammer end
  local reach = #g.dmg
  for n = 1, reach == 1 and 1 or 6 do
    local i = R.ahead(n)
    if not i then return end
    local f = P.foe(i)
    if f then
      local a = R.accuracy(min(n, 5), aimed)
      if f.al == 0 and (G.perk('hunter') or true) then a = a + (G.perk('hunter') and 100 or 15) end
      if G.luck(a) then
        local d = max(1, floor((g.dmg[min(n, reach)] or 1) * part + .5)) + (gun and h.shoot // 2 or (h.force + 1) // 2)
        if f.al == 0 then d = d + d // 2 + 1; if not gun and G.perk('blade') then d = d * 2 end; ev.sneak = true end
        if aimed then d = G.perk('vital') and d * 2 or d + max(1, d // 3) end
        wound(f, d)
        if g.push and f.hp > 0 then
          local q = R.ahead(n + 1)
          if q and not P.block(q) and not P.foe(q) then f.i = q end
          f.am = nil; f.reel = true
        end
        if not g.pierce then return end
      else ev.miss = true end
    end
    local e = P.ent(i)
    if P.cover(i,e) then
      local prop = e.prop
      if not gun and not hammer and not g.heavy and not soft[prop] then scratch(i); return end
      ev.wall = g.trace
      if damage(i, (hammer and soft[prop] or soft[prop] and not gun and (g.chop or G.perk('breaker'))) and 2 or 1, p.d) < 2 then
        if prop == 'crate' then G.say { 'Доски трещат', 'The planks crack' } end
        return
      end
      if prop == 'barrel' and gun then blast(i); return end
      if prop == 'crate' then
        st.gone[K[i]] = true; ev.crate = true; G.count('crates'); loot(e, i)
      end
      if not g.pierce then return end
    elseif e and e.npc then G.say { 'Ты что, стрелять?! Опусти оружие', 'Are you mad? Lower that gun' }; G.count('cruel'); return end
    if P.wall(i) then if n <= 5 then trace(i, g, n <= 3 and (hammer and 2 or g.wall) or 0) end; return end
  end
end
function R.can_load(id)
  id = id or S.hero.hand
  local g, gun = G.GUNS[id], G.gun(id)
  return gun ~= nil and gun[3] < g.mag and G.has(g.ammo, 1)
end
function R.can_hammer()
  if m.d.peace or not G.has('hammer',1) then return false end
  local i=R.ahead(1)
  return i and not P.foe(i) and (P.cover(i,P.ent(i)) or m.cell[i]==4 and P.wall(i))
end
function R.trigger() -- what the big button does now: fire, load, hit
  local gun = G.gun(S.hero.hand)
  if not gun then return 'hit' end
  if gun[3] > 0 then return 'fire' end
  return R.can_load() and 'load' or 'hit'
end

-- ---- enemies ----
local function near4(i) local a, b = P.xy(i); return abs(a - p.x) + abs(b - p.y) == 1 end
local function step(f, far, open)
  local best, to, dir = far[f.i] or 999, nil, nil
  for k = 1, 4 do
    local q = f.i + DX[k] + DY[k] * m.w
    if q ~= me() and far[q] and far[q] < best and not P.foe(q) then best, to, dir = far[q], q, k end
  end
  if not to then return end
  if P.wall(to) then if open == 'open' then st.open[K[to]] = true; ev.door = true elseif open ~= 'under' then return end end
  f.i, f.front = to, (dir+1)%4+1
  return true
end
local function strike(f, F, far_off)
  local a = F.acc - (far_off and 6 * max(0, far_off - 2) or 0) - (S.fl.dogpal and 5 or 0)
  if G.luck(a) then hurt_me(F.dmg, f) else ev.dodge = f.k end
end
local function enemies(stepped)
  local here, near, any = me()
  for _, f in ipairs(st.foes) do
    if f.hp > 0 and not ev.dead then
      local F = R.FOES[f.k]
      if not R.peaceful(f) then
        -- A path cannot be shorter than the Manhattan distance. Dormant
        -- enemies outside their senses need no flood fill on this turn.
        local a, b = P.xy(f.i)
        local dx,dy = abs(a-p.x),abs(b-p.y)
        local sense = F.smell or (F.hear and stepped and F.hear + (m.floor[here]=='water' and 3 or 0))
        local sees = not F.smell and not F.hear and max(dx,dy)<=6 and P.clear(f.i,here,false)
        local far
        if sees or f.al>0 or (sense and dx+dy<=sense) then
          if F.doors then any = any or P.paths(here, true, 14); far = any
          else near = near or P.paths(here, nil, 14); far = near end
          if sense then sees = (far[f.i] or 999)<=sense end
        end
        if sees then if f.al == 0 then ev.spotted = f.k end; f.al = 9 elseif f.al > 0 then f.al = f.al - 1 end
        if f.reel then f.reel = nil
        elseif f.al > 0 then
          if F.slow and f.rest then f.rest = nil
          elseif F.gun then
            local line, cover = P.clear(f.i, here, true)
            local dist = max(abs(a - p.x), abs(b - p.y))
            if line and dist <= 6 then
              if f.am then f.am = nil; ev.shotby = f.k; strike(f, F, dist) else f.am = true end
            elseif f.am and cover then
              f.am = nil; ev.shotby = f.k
              local cx,cy = P.xy(cover)
              local dir = abs(cx-a) > abs(cy-b) and (cx>a and 2 or 4) or (cy>b and 3 or 1)
              if damage(cover,1,dir) == 2 then
                local prop = P.ent(cover).prop
                if prop == 'barrel' then blast(cover)
                elseif prop == 'crate' then st.gone[K[cover]] = true; G.say { 'Выстрел разносит ящик перед тобой', 'A shot smashes the crate in front of you' } end
              end
            else f.am = nil; step(f, far, 'open') end
          else
            for _ = 1, F.steps do
              if near4(f.i) and (P.clear(f.i, here)) then strike(f, F); if F.slow then f.rest = true end; break end
              if not step(f, far, F.doors) then break end
              if F.slow then f.rest = true end
            end
          end
        end
      end
    end
  end
end
local function pass(stepped) -- the end of a turn
  G.count('turns')
  if m.d.outside then
    local h = S.hero
    if h.air > 0 then h.air = h.air - 1; if h.air == 20 then G.say { 'Фильтр скоро кончится', 'The filter is almost spent' } end
    elseif G.cnt('turns') % 2 == 0 then hurt_me(1); G.say { 'Нечем дышать! Смени фильтр', 'You cannot breathe! Change the filter' } end
  end
  enemies(stepped)
end

-- ---- what can be done with the thing in front: a label and a function; the function may return a talk ----
local function door_talk(i, e)
  local hard = e and e.hard or 1
  local name = e and e.name or { 'Дверь заперта', 'The door is locked' }
  local function open() st.open[K[i]] = true; ev = ev or {}; G.count('locks') end
  local o = {}
  if e and e.key and G.is(e.key) then o[#o + 1] = { t = { 'Открыть ключом', 'Use the key' }, f = open } end
  o[#o + 1] = { t = { 'Вскрыть отмычкой', 'Pick the lock' }, c = function() return G.has('pick', 1) end, k = { 'mech', hard }, f = function() open(); if not G.perk('locks') and G.luck(30) then G.take('pick'); G.say { 'Отмычка сломалась', 'The lockpick broke' } end end,
    no = { t = { 'Замок не поддался, отмычка сломалась.', 'The lock held and the pick broke.' }, f = function() if not G.perk('locks') then G.take('pick') end end } }
  if G.own('crowbar') then o[#o + 1] = { t = { 'Отжать монтировкой', 'Prise it with the crowbar' }, k = { 'force', max(0, hard - 2), 10 }, f = function() open(); G.count('forced') end,
    no = { t = { 'Монтировка соскользнула. Дверь держится.', 'The crowbar slips. The door holds.' }, f = function() wake(me(), 6) end } } end
  o[#o + 1] = { t = { 'Выбить плечом (шум)', 'Force it (noise)' }, k = { 'force', hard, 10 }, f = function() open(); G.count('forced'); wake(me(), 99) end, no = { t = { 'Дверь стоит. Плечо болит, а грохот слышала вся станция.', 'The door stands. Your shoulder hurts and the whole station heard it.' }, f = function() G.hurt(1); wake(me(), 99) end } }
  local gun, Kit = G.gun(S.hero.hand), require('kit')
  if gun then
    local can, why = Kit.able('shoot', hard + 1)
    o[#o + 1] = { t = { 'Отстрелить замок (патрон, шум)', 'Shoot the lock off (a round, noise)' }, c = function() return can() and gun[3] > 0 end, why = can() and { 'оружие не заряжено', 'the weapon is not loaded' } or why, f = function() gun[3] = gun[3] - 1; G.count('shots'); open(); G.count('forced'); wake(me(), 99) end }
  end
  o[#o + 1] = { t = { 'Отойти', 'Step back' } }
  return { t = e and e.text or name, o = o, icon = 'lock' }
end
local PARLEY = {
  t = { 'Он держит тебя на мушке, но не стреляет. Есть несколько секунд.', 'He has you in his sights but does not fire. You have a few seconds.' },
}
local function parley(f)
  local F = R.FOES[f.k]
  local extra = floor(G.trait('mercy') / 5) + (F.side and floor(G.rep(F.side) / 4) or 0)
  local function away(kind) die(f, 'spare'); G.count('spared'); if kind then G.count(kind) end end
  return { who = f.k, pic = f.skin and 'face_' .. f.skin, t = PARLEY.t, o = {
    { t = { 'Разойдёмся. Мне нужны припасы, а не ты', 'Let us part ways. I need supplies, not you' }, k = { 'talk', f.k == 'shram' and 3 or 1, extra }, f = function() away('truth') end, to = { t = { 'Он опускает ствол и уходит в темноту.', 'He lowers the barrel and walks off into the dark.' } }, no = { t = { 'Не верит. Палец на спуске.', 'He does not buy it. Finger on the trigger.' }, f = function() f.am = true; f.mad = true end } },
    { t = { 'Ещё шаг, и стреляю', 'One more step and I shoot' }, k = { 'shoot', f.k == 'shram' and 4 or 2, floor(-G.trait('mercy') / 5) + (G.cnt('killmen') > 2 and 10 or 0) }, f = function() away('threats') end, to = { t = { 'Он верит. Слышно, как быстро удаляются шаги.', 'He believes you. Quick steps fade away.' } }, no = { t = { 'Он только усмехается.', 'He just smirks.' }, f = function() f.am = true; f.mad = true end } },
    { t = { 'Отдать 6 талонов', 'Hand over 6 tokens' }, c = function() return G.has('token', 6) end, f = function() G.take('token', 6); away() end, to = { t = { 'Талоны исчезают в кармане. Он исчезает следом.', 'The tokens vanish into a pocket. So does he.' } } },
    { t = { 'Стрелять', 'Shoot' }, f = function() f.mad = true; f.al = 9 end } } }
end
R.parley = parley
function R.act()
  local i = R.ahead(1)
  if not i then return end
  local e, c = P.ent(i)
  local cell = m.cell[i]
  local f, n = R.aim()
  if f and n <= 3 and R.FOES[f.k].man and not f.mad then return { 'Говорить', 'Talk' }, function()
    if R.peaceful(f) then return { who = 'guard', pic = f.skin and 'face_' .. f.skin, t = { '«Проходи, не задерживайся. И ствол опусти».', '"Move along. And lower that barrel."' }, o = { { t = { 'Хорошо', 'All right' } } } } end
    return parley(f)
  end end
  if f and f.k == 'dog' and n <= 2 and G.has('food', 1) then
    return { 'Дать еды', 'Offer food' }, function()
      G.take('food'); ev = { turn = true }
      if G.check('talk', 1, 15 + floor(G.trait('mercy') / 5)) then
        die(f, 'gone'); G.count('tamed'); G.xp('talk', 3); 
        if not G.is('dogpal') then G.set('dogpal'); G.diary('dog'); return { t = { 'Пёс ест, косится, снова ест. Потом идёт следом. На базе его назовут Гайкой.', 'The dog eats, eyes you, eats again. Then it follows. At home they will call it Rivet.' }, pic = 'dog', o = { { t = { 'Пошли', 'Come on' } } } } end
        G.say { 'Пёс наелся и ушёл', 'The dog eats and trots off' }
      else G.say { 'Пёс хватает еду и рычит', 'The dog grabs the food and growls' }; f.al = 9 end
    end
  end
  if st.left and st.left[K[i]] then return { 'Забрать', 'Take' }, function() ev = { turn = true }; relief(i) end end
  if st.drop and st.drop[K[i]] then
    return { 'Обыскать', 'Search' }, function()
      local k = st.drop[K[i]]; st.drop[K[i]] = nil; ev = { turn = true }
      loot({ loot = k == 'guard' and { { 'a7', 2 + G.rnd(3) }, { 'food', 1 }, { 'token', G.rnd(4) } } or { { 'a9', 3 + G.rnd(4) }, { 'token', 1 + G.rnd(5) } } }, i)
      if G.gun('pistol') == nil and k == 'raider' then G.give('pistol', 2, 35 + 6 * S.hero.shoot) end
    end
  end
  if cell == 2 then
    if st.open[K[i]] then return { 'Закрыть', 'Close' }, function() if P.foe(i) then return end; st.open[K[i]] = nil; ev = { turn = true, door = true } end end
    return { 'Открыть', 'Open' }, function() st.open[K[i]] = true; ev = { turn = true, door = true } end
  end
  if cell == 3 and not st.open[K[i]] then return e and e.label or { 'Замок', 'Lock' }, function() if e and e.act then return e.act(i) end; return door_talk(i, e) end end
  if cell == 4 and not st.open[K[i]] then return { 'Осмотреть', 'Look' }, function() G.say { 'Кирпич ходит под рукой. Дробовик бы его взял', 'The bricks shift under your hand. A shotgun would do it' } end end
  if not e then return end
  if e.exit then return e.label or e.exit == 'home' and { 'Домой', 'Home' } or { 'Дальше', 'Go on' }, function()
    if e.need and not e.need() then
      local no = type(e.no) == 'function' and e.no() or e.no
      if not e.ways then G.say(no); return end
      local o = {}
      for _, w in ipairs(e.ways) do o[#o + 1] = w end
      o[#o + 1] = { t = { 'Отойти', 'Step back' } }
      return { t = no, icon = 'lock', o = o }
    end
    return { exit = e }
  end end
  if e.npc then return { 'Говорить', 'Talk' }, function() local t = e.talk; if type(t) == 'function' then t = t() end; return t end end
  local done = st.used[K[i]]
  if e.act then
    if e.once and done then return end
    return e.label or { 'Действие', 'Use' }, function() ev = { turn = true }; if e.once then st.used[K[i]] = true end; return e.act(i) end
  end
  if e.text then return { 'Читать', 'Read' }, function() if not done then st.used[K[i]] = true; G.count('notes') end; return { t = e.text, pic = e.pic, o = { { t = { 'Дальше', 'Go on' } } } } end end
  if e.item or e.gun then return { 'Взять', 'Take' }, function() ev = { turn = true }; st.gone[K[i]] = true; loot({ loot = { { e.item or e.gun, e.n or (e.gun and G.GUNS[e.gun].mag) or 1, e.c } }, get = e.get }, i) end end
  if e.prop == 'crate' then return { 'Вскрыть', 'Pry open' }, function() ev = { turn = true }; damage(i,2); st.gone[K[i]] = true; G.count('crates'); loot(e, i) end end
  if e.loot and not (done and done ~= 0) then return e.label or { 'Обыскать', 'Search' }, function()
    ev = { turn = true }; st.used[K[i]] = true
    if e.wall == 'books' then
      local b, own = G.a_book(); ev.book = b
      G.give('book', 1); G.count('books'); G.xp('talk', 1)
      G.say({ 'Книжная полка. Берёшь «{t}»', 'A bookshelf. You take "{t}"' }, { t = b[1] })
      if not own then return end
    end
    loot(e, i)
  end end
end

-- ---- one action ----
function R.play(what)
  ev = {}; G.got = nil
  local h = S.hero
  local extra
  if what == 'left' then p.d = (p.d + 2) % 4 + 1; ev.turned = true; ev.turn = false
  elseif what == 'right' then p.d = p.d % 4 + 1; ev.turned = true; ev.turn = false
  elseif what == 'up' or what == 'down' then
    local k = what == 'up' and 1 or -1
    local x, y = p.x + DX[p.d] * k, p.y + DY[p.d] * k
    local i = P.inside(x, y) and P.i(x, y)
    if not i or P.block(i) or P.foe(i) then ev.bump = true; return ev end
    p.x, p.y = x, y; ev.turn = true; ev.moved = true; G.count('steps')
    local e = P.ent(i)
    if e and (e.item or e.gun) then st.gone[K[i]] = true; loot({ loot = { { e.item or e.gun, e.n or (e.gun and G.GUNS[e.gun].mag) or 1, e.c } }, get = e.get }, i)
    elseif e and e.step then st.gone[K[i]] = true; extra = e.step() end
    if st.left and st.left[K[i]] then relief(i) end
  elseif what == 'fire' then ev.turn = true; fire(false)
  elseif what == 'aimed' then ev.turn = true; pass(false); if not ev.dead then ev.aimed = true; fire(true) end -- aiming takes a turn of its own
  elseif what == 'hammer' then
    if not R.can_hammer() then return ev end
    ev.turn=true
    local hand=h.hand; h.hand='knife'; fire(false,true); h.hand=hand
  elseif what == 'hit' then
    ev.turn = true
    local hand = h.hand
    if G.GUNS[hand].ammo then h.hand = 'knife' end
    fire(false); h.hand = hand; if ev.kill and G.perk('swift') then ev.turn = false end
  elseif what == 'load' then
    if not R.can_load() then return ev end
    local g, gun = G.GUNS[h.hand], G.gun(h.hand)
    local n = min(g.mag - gun[3], G.has(g.ammo)); G.take(g.ammo, n); gun[3] = gun[3] + n; ev.loaded = true; ev.turn = not G.perk('quick')
  elseif what == 'wait' then ev.turn = true
  elseif what == 'act' then
    local label, fn = R.act()
    if not fn then ev.bump = true; return ev end
    local keep = ev
    extra = fn()
    if ev ~= keep then ev = ev or {} end
  end
  if ev.turn and not (extra and extra.exit) then
    if m.d.turn then extra = m.d.turn(ev) or extra end
    pass(ev.moved)
  end
  P.look(p.x, p.y, p.d)
  ev.talk = extra
  return ev
end
function R.after(e) ev = e or {}; if S.raid then P.look(p.x, p.y, p.d) end end -- a talk may change the station

function R.status() -- the nearest visible enemy: name, steps, what it is about to do
  local best, dist
  for _, f in ipairs(st.foes) do
    if f.hp > 0 then
      local a, b = P.xy(f.i)
      local n = max(abs(a - p.x), abs(b - p.y))
      if n <= 6 and (not dist or n < dist) and P.clear(me(), f.i) then best, dist = f, n end
    end
  end
  if not best then return end
  local F = R.FOES[best.k]
  local peace = R.peaceful(best)
  return best, dist, names[best.skin] or F[1], peace and { 'пропускает тебя', 'lets you pass' } or (best.k == 'rats' and not best.skin and R.INTENT.many or R.INTENT)[best.reel and 'reel' or best.am and 'aim' or best.al == 0 and 'calm' or dist <= 1 and 'near' or 'hunt']
end

-- ---- what the player sees, for view.lua ----
local TRACE = { h = 'hole', s = 'spread', c = 'chip', x = 'scratch' }
local SPOT = { { 0, 0 }, { -3, -26 }, { 4, 18 }, { 3, -40 }, { -5, 24 }, { -1, -8 } }
local function fallen(k, facing, d, f, s)
  local turn = (d - facing) % 4
  local angle = turn == 0 and 'front' or turn == 2 and 'back' or 'side'
  return { 'down_' .. k .. '_' .. angle .. f, f, s, ground = true }
end
local function angle(d,front)
  local turn = (d-(front or 1))%4
  return turn==0 and '' or turn==2 and '_rear' or turn==1 and '_left' or '_side'
end
function R.view()
  local bodies, bags = {}, {}
  for _, q in ipairs(st.foes) do
    if q.down then bodies[q.i] = q elseif q.spared then bags[q.i] = true end
  end
  local list, marks, pools, stains, sides = {}, {}, {}, {}, {}
  for _,spot in ipairs(st.blood or {}) do
    local i,dir=spot[1],spot[2]
    pools[i]=i%2+1
    if dir then
      local wall=i+DX[dir]+DY[dir]*m.w
      local turn=(dir-p.d)%4
      if turn==0 then stains[wall]=pools[i]
      elseif turn~=2 then sides[wall]=turn==1 and pools[i] or -pools[i] end
    end
  end
  local x, y, d = p.x, p.y, p.d
  local dx,dy,W,H=DX[d],DY[d],m.w,m.h
  local function at(f,s)
    local u,v=x+f*dx-s*dy,y+f*dy+s*dx
    if u>=0 and u<W and v>=0 and v<H then return v*W+u+1 end
  end
  for f = 1, 5 do
    for s = -f - 1, f + 1 do
      local i = at(f, s)
      if i and not P.wall(i) then
        if pools[i] then list[#list+1]={'pool'..pools[i]..'_'..f,f,s,ground=true,pool=true} end
        local e = P.ent(i)
        if not e and P.damage(i) == 2 and st.gone[K[i]] then e = m.ent[i].d end
        if e then
          local view = angle(d,st.fall and st.fall[K[i]] or m.ent[i].front)
          if e.npc then
            local close = f==1 and s==0 -- people look at the one who comes; only enemies can be met from behind
            list[#list + 1] = { (close and 'near_' or '') .. 'man_' .. e.npc .. (e.pose or '') .. f, f, s }
          elseif e.prop then
            local level = P.damage(i)
            local prop = e.prop
            if P.destructible(prop) then
              prop = prop .. view .. (level == 0 and '' or level == 1 and '_hit' or '_ruin')
            elseif prop:sub(1,3)=='it_' and prop~='it_none' then prop=prop..view end
            list[#list + 1] = { prop .. f, f, s, ground = level == 2,
              scratched = level<2 and f<=3 and st.scuff and st.scuff[K[i]] }
          elseif e.item or e.gun then list[#list + 1] = { (e.gun and 'gun_' .. e.gun or (e.item == 'medkit' and 'medkit' or 'bag') .. view) .. f, f, s } elseif e.text then list[#list + 1] = { 'note' .. view .. f, f, s } elseif e.body then list[#list + 1] = fallen('human', e.facing or 1, d, f, s) end
        end
        if st.left and st.left[K[i]] and not (e and e.prop and P.damage(i) < 2) then list[#list + 1] = { 'bag' .. angle(d,1) .. f, f, s } end
        local body, drop = bodies[i], st.drop and st.drop[K[i]]
        if body then
          list[#list + 1] = fallen(body.skin or body.k, body.down, d, f, s)
        elseif drop then
          -- Older saves only recorded loot, without facing.
          list[#list + 1] = bags[i] and { 'bag' .. angle(d,1) .. f, f, s } or fallen(drop, d + 1, d, f, s)
        end
      elseif i then
        if sides[i] and sides[i]*s>0 and f<5 then
          marks[#marks+1]={'stain'..abs(sides[i])..'_'..f,f,s,true,side=true}
        end
        if stains[i] then marks[#marks+1]={'stain'..stains[i]..'_'..f,f,s,true} end
        if f <= 3 then
          local l, w = st.marks[K[i] .. '_' .. d], st.weak and st.weak[K[i]]
          if l and #l >= 2 and l:find('[^x]') and not w then
            marks[#marks + 1] = { 'fracture' .. f, f, s, true }
          end
          if w then marks[#marks + 1] = { (w >= 2 and 'crack2' or 'crack1') .. f, f, s, true } end
          if l and s >= -1 and s <= 1 then
            for q = 1, #l do local c = l:sub(q, q); marks[#marks + 1] = { (c == 's' and 'spread' or c == 'h' and 'hole' or c == 'c' and 'chip' or 'scratch') .. f, f, s, true, SPOT[(q + i) % 6 + 1][2] * (f == 1 and 2 or 1) // f } end
          end
        end
      end
    end
  end
  for _, q in ipairs(st.foes) do
    if q.hp > 0 then
      local a, b = P.xy(q.i)
      local f, s = (a - x) * DX[d] + (b - y) * DY[d], (b - y) * DX[d] - (a - x) * DY[d]
      if f >= 1 and f <= 5 and abs(s) <= f + 1 then
        local k = q.skin or R.FOES[q.k].pic or q.k
        local view = angle(d,q.front)
        if q.al>0 and abs(s)<=f or R.peaceful(q) then view='' end
        if q.am or not R.FOES[q.k].gun and f==1 and s==0 and q.al>0 then
          k = k .. (crouch[k] and f>=3 and '_low' or '_b')
        elseif q.reel or q.hp*2<=P.hp(q.k) or q.al==0 and q.pose=='_duck' then
          k = k .. '_duck' .. view
        else k = k .. view end
        list[#list + 1] = { k .. f, f, s, foe = q }
      end
    end
  end
  local here=m.room[me()]
  local hall=P.hall(m,me())
  local over = type(m.d.ceil) == 'function' and m.d.ceil -- a street and rooms: every cell knows what is over it
  local function cell(f, s) return x + f * DX[d] - s * DY[d], y + f * DY[d] + s * DX[d] end
  return { hall=hall, roof = over and function(f, s) local u, v = cell(f, s); return P.inside(u, v) and over(u, v) or 'sky' end,
    lintel = function(f, s) return m.d.lintel and m.d.lintel(cell(f, s)) or 'house' end, within = m.d.within or 'brick', ceil = hall and 'high' or type(m.d.ceil) == 'function' and m.d.ceil(x, y) or m.d.ceil, along = d % 2 == 0, verticalRail = m.d.verticalRail, list = list, marks = marks, hand = not m.d.peace and 'hand_' .. S.hero.hand or nil,
    wall = function(f, s) local i = at(f, s); if not i then return m.d.outside and 'house' or m.d.walls[1] end; if P.wall(i) then return P.face(i, here) end; return nil, m.floor[i] end }
end
return R
