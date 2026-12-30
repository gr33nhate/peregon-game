-- Where to go: plates over the doors that are seen, and the way to the aim. Counted once a step, not in every frame.
local G, P = require('game'), require('place')
local S = {}
local DX, DY = P.DX, P.DY
-- the thing, the person, the way out (a letter of the plan) or the place (its number) that the aim of a station is about
local AIM = {
  intro = function() return 'X' end,
  sklad = function() return (P.used('S') or P.st.way) and 'E' or P.used('Q') and 'S' or 'Q' end,
  rechnaya = function() return G.is('anna') and 'E' or P.st.dry and 'N' or P.used('W') and 'U' or 'W' end,
  uzlovaya = function() return not G.is('pass') and (not G.has('key', 1) and P.st.foma and 'V' or 'f') or (G.is('done_klinika') or G.is('done_kazarma')) and 'E' or 'K' end,
  klinika = function() return not G.is('klin_in') and 'J' or not P.used('Q') and 'Q' or not G.is('pact_med') and (G.has('serum', 1) and 'J' or 'E') or nil end,
  botanika = function() return G.is('moss') and 'A' or G.is('matvey') and (P.used('W') and 'V' or 'W') or 'M' end,
  kazarma = function() return not G.is('pact_mil') and (G.is('kaz') and not G.has('orders', 1) and 'E' or 'K') or nil end,
  arsenal = function() return G.has('orders', 1) and 'A' or not G.is('pact_mil') and (P.is_open('D') and 'C' or 'D') or nil end,
  zarechnaya = function() return not G.is('rubble') and 5 or not P.st.way and (not P.used('Q') and 'Q' or not P.used('S') and 'S') or G.has('mask', 1) and 'E' or 'A' end,
  depo = function() return G.is('trolley') and (not P.used('S') and 'S' or not P.used('W') and 'W') or 'D' end,
  konechnaya = function() return P.st.met and not P.used('Q') and 'Q' or 'V' end,
  prospekt = function() return not G.is('depo_key') and not P.is_open('D') and P.st.gate and 'C' or 'E' end,
}
local far, key, revision
local function aim()
  local m = P.m
  local f = AIM[m.id]
  local a = f and f()
  local i = a and (type(a) == 'number' and m.rooms[a] and m.rooms[a].at or m.at[a])
  if not i then far = nil; return end
  if m.route == far and far and key == i and revision==m.revision then return i end
  revision=m.revision
  key, far = i, { [i] = 0 }
  m.route=far
  local list, n, step = { i }, 1, { 1, -1, m.w, -m.w }
  while list[n] do -- through all the doors, the locked ones too: it is they that the aim is about
    local q = list[n]
    for k = 1, 4 do
      local z = q + step[k]
      local c = m.cell[z]
      if not far[z] and (c == 0 or c == 2 or c == 3) then
        far[z] = far[q] + 1
        local e = P.ent(z)
        if e and (e.prop or e.npc) and P.block(z) then far[z]=nil else list[#list + 1]=z end
      end
    end
    n = n + 1
  end
  return i
end
function S.at() return aim() end
-- the next step to the aim: 1 ahead, 2 to the right, 3 back, 4 to the left; the first door on the way
function S.way(x, y, d)
  if not aim() then return end
  local W, i = P.m.w, P.i(x, y)
  local at, turn, door = i, nil, nil
  if not far[i] or far[i] == 0 then return end
  for _ = 1, 60 do
    local best, to = far[at], nil
    for k = 0, 3 do -- straight on, if it is not longer
      local a = (d - 1 + k) % 4 + 1
      local q = at + DX[a] + DY[a] * W
      if far[q] and far[q] < best then best, to = far[q], a end
    end
    if not to then break end
    at = at + DX[to] + DY[to] * W
    turn = turn or (to - d) % 4 + 1
    if P.m.cell[at] ~= 0 then door = at; break end
    if best == 0 then break end
  end
  return turn, door
end
local HALF, WID = { 145, 62, 41, 28 }, { 336, 144, 96, 64 }
function S.plates(x, y, d) -- { x, y, name, on the way?, arrow }; dots of the view
  local m, out = P.m, {}
  if m.d.home then return out end
  local here = P.i(x, y)
  local mine = m.room[here]
  local way, goal = S.way(x, y, d)
  local dx,dy,W,H=DX[d],DY[d],m.w,m.h
  local function cell(f, s)
    local u,v=x+f*dx-s*dy,y+f*dy+s*dx
    if u>=0 and u<W and v>=0 and v<H then return v*W+u+1 end
  end
  local function named(i, a, from) -- what is behind a door that is entered in the direction a
    local e = m.ent[i]
    if e and e.d.exit then
      if e.d.stairs then return { 'Наверх', 'Outside' } end
      return e.d.exit == 'home' and { 'Домой', 'Home' } or e.d.exit == 'gates' and { 'За ворота', 'Inside' } or G.NAMES and G.NAMES[e.d.exit]
    end
    if m.cell[i] ~= 2 and m.cell[i] ~= 3 then return end
    local r = m.room[i + DX[a] + DY[a] * m.w]
    return r and r ~= from and m.rooms[r] and m.rooms[r].name
  end
  local function add(px, py, i, name, arrow) out[#out + 1] = { px, py, name, i == goal or i == key and far ~= nil, arrow } end
  for f = 0, 4 do
    for s = -2, 2 do
      local i = cell(f, s)
      if i and m.cell[i]~=2 and m.cell[i]~=3 and not (m.ent[i] and m.ent[i].d.exit) then i=nil end
      if i and f > 0 and (f > 1 or s >= -1 and s <= 1) then -- a door ahead
        local b = cell(f - 1, s)
        if b and not P.wall(b) then
          local n = named(i, d, m.room[b])
          if n and P.clear(here,b) then add(240 + s * (f == 1 and 200 or WID[f]), 208 - HALF[f] * 9 // 10, i, n) end
        end
      end
      if s ~= 0 and i and f < 4 then -- a door at the side
        local e = s > 0 and 1 or -1
        local b = cell(f, s - e)
        if b and not P.wall(b) then
          local n = named(i, (d - 1 + e) % 4 + 1, m.room[b])
          if n and not P.clear(here,b) then n=nil end
          local z = f * 100 + 23 -- how far its middle is, in hundredths of a cell
          local px = 240 + e * (s * e * 2 - 1) * 12300 // z
          if n and (f == 0 or px < 6 or px > 474) then if f < 2 then add(s > 0 and 480 or 0, 190, i, n, s) end
          elseif n then add(px, 208 - 8480 // z, i, n) end
        end
      end
    end
  end
  for f = 1, 5 do -- another place straight ahead, without a door
    local i = cell(f, 0)
    if not i or P.wall(i) or m.cell[i] ~= 0 then break end
    local r = m.room[i]
    if r and mine and r ~= mine then add(240, 118, i, m.rooms[r].name, 0); break end
  end
  return out,way
end
return S
