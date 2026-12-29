-- The view from the eyes, put together from pieces of walls, floors and cut-out pictures. The pieces are made by art/blocks.py;
-- the widths of a cell at the depth lines are multiples of 16, so walls lie on whole bytes and are copied, not computed.
-- The list of the pictures is too long for the code and for the memory. It lies in the data, cut into short lines by the sum of the
-- letters of a name, and pics.lua only knows where every line starts. (A test without a package gives the whole list as one string.)
local ctx
local dir, known = require('pics'), 0
local list, open_line, last = type(dir) == 'string' and '\n' .. dir, nil, nil
local function V_line(at) -- the number of a file and the byte where a line starts
  local r = assert(ctx.package:open_text(('q%02d.txt'):format(at >> 20), { max_line_bytes = 65536 }))
  assert(r:seek(at & 0xFFFFF))
  local s = assert(r:read_line())
  r:close()
  return s
end
local function find(name)
  if list then
    local _, at = list:find('\n' .. name .. ' ', 1, true)
    if at then return list:match('^(%S+) (%d+) (%d+) (%d+) (%-?%d+) (%-?%d+) (%d+)', at + 1) end
    return
  end
  local h = 0
  for i = 1, #name:match('^(.-)%d*$') do h = (h * 31 + name:byte(i)) & 0xFFFF end
  local at = dir[h % #dir + 1]
  if last ~= at then open_line, last = V_line(at), at end
  local _, q = open_line:find(';' .. name .. ' ', 1, true)
  if not q then return end
  local n, a, b, c, d, e, f = open_line:match('^(%d+) (%d+) (%d+) (%d+) (%-?%d+) (%-?%d+) (%d+)', q + 1)
  return ('p%02d.txt'):format(tonumber(n)), a, b, c, d, e, f
end
local index = setmetatable({}, { __index = function(t, name) -- a line of the list becomes a table when the picture is asked for
  local file, from, w, h, x, y, n = find(name)
  if not file then return end
  if known >= 160 then known = 0; for k in pairs(t) do t[k] = nil end end
  local m = { file, tonumber(from), tonumber(w), tonumber(h), tonumber(x), tonumber(y), tonumber(n) }
  known = known + 1; rawset(t, name, m)
  return m
end })
local V = { stats = { read = 0, ms = 0 } }
local MID, ROW = 208, 60
local WID, HALF = { 336, 144, 96, 64, 48, 32 }, { [0] = 208, 145, 62, 41, 28, 20, 14 }
local NEAR = { 25, 14, 10, 7, 5 } -- how far a step aside moves a thing, in bytes, at every distance
local R = .431
local sub, byte, char, unpack, pack, concat, floor, min, max = string.sub, string.byte, string.char, string.unpack, string.pack, table.concat, math.floor, math.min, math.max
local layer, small, cache, order, held, fresh, least, slack
local unpack_rows = table.unpack
local LIMIT = 270000 -- bytes of pictures kept: the whole heap is promised to be only 2 MB, and the code takes up to a third of it

function V.open(c)
  ctx, layer, small, cache, order, held, fresh, least = c, nil, nil, {}, {}, 0, 0, 0
  -- is there much more than the promised 2 MB? Then rubbish may wait longer, and steps are quicker
  slack = pcall(function() local t = {}; for i = 1, 30 do t[i] = ('\0'):rep(50000) end end) and 600000 or 160000
  ctx.gc:collect()
end
function V.load(name)
  local s = cache[name]
  if s then return s end
  V.tidy()
  local at = index[name]
  if not at then error('no picture ' .. tostring(name)) end
  local t = ctx.clock:millis()
  local r = assert(ctx.package:open_text(at[1], { max_line_bytes = 65536 }))
  assert(r:seek(at[2]))
  s = ''
  for _ = 1, at[7] or 1 do local z = assert(r:read_line()); fresh = fresh + #z * 2; s = s .. assert(ctx.zlib:decompress(assert(ctx.base64:decode(z)))) end
  r:close()
  fresh = fresh + #s
  while #order > 0 and held + #s > LIMIT do local k = table.remove(order, 1); held = held - #cache[k]; cache[k] = nil end
  cache[name], order[#order + 1], held = s, name, held + #s
  V.stats.read, V.stats.ms = V.stats.read + 1, V.stats.ms + ((ctx.clock:millis() - t) & 0x7FFFFFFF)
  return s
end
function V.tidy() -- called before heavy work: free memory must never run out in the middle of a picture
  -- long strings made by the host or by table.concat are not in the count of Lua 5.5 and do not hurry its collector, so what is read is counted here
  if fresh > 150000 or ctx.gc:count() > least + slack then ctx.gc:collect(); fresh, least = 0, ctx.gc:count() end
end
-- rows -> a layer, 16 at a time. Joined with '..' and not with table.concat: see V.tidy
local function put(to, t, n)
  for y = 0, n - 1, 16 do
    local a, b, c, d, e, f, g, h = unpack_rows(t, y + 1, y + 8)
    local i, j, k, l, m, o, p, q = unpack_rows(t, y + 9, y + 16)
    assert(to:set_bits(a .. b .. c .. d .. e .. f .. g .. h .. i .. j .. k .. l .. m .. o .. p .. q, y))
  end
end
function V.has(name) return index[name] ~= nil end
function V.cached(name) return cache[name] ~= nil end

-- where every piece starts in the string of a face, for walls one and three cells high
local function shape(tall)
  local p, front, sides = 0, {}, {}
  for i = 1, 5 do
    local up = min(208, HALF[i] * tall)
    front[i] = { p, WID[i] // 8, up, HALF[i] }
    p = p + WID[i] // 8 * (up + HALF[i])
  end
  for f = 0, 4 do for k = 1, 5 do
    local a = f == 0 and 240 or min(240, floor((k - .5) * WID[f])); local b = floor((k - .5) * WID[f + 1])
    if b < 240 then
      local up, dn, w = min(208, math.ceil(a / (k - .5) * R * tall)), min(208, math.ceil(a / (k - .5) * R)), (a - b) // 8
      local size = (w + 2) * (up + dn)
      sides[f * 8 + k] = { p, w, up, dn, a // 8, size }
      p = p + size * 2
    end
  end end
  return { front = front, sides = sides, size = p }
end
local SHAPE = { shape(1), nil, shape(3) }
V.TALL = { house = 3 }
local kinds = {}
local function tall(name)
  local t = kinds[name]
  if not t then t = V.TALL[name:match('^[^+]+')] or 1; kinds[name] = t end
  return t
end

local rows, cf, cs = {}, {}, {}
local function put_front(name, i, s)
  local q, left = SHAPE[tall(name)].front[i], 30 + s * WID[i] // 8 - WID[i] // 16
  local w, d = q[2]
  local a, stop = max(0, left), min(ROW, left + w)
  while a < stop do
    if cf[a] then a = a + 1
    else
      local b = a
      while b < stop and not cf[b] do cf[b] = i - .5; cs[b] = s; b = b + 1 end
      d = d or V.load(name)
      local p, x0, x1, tail = q[1] + 1, a - left, b - left - 1, b + 1
      for y = MID - q[3] + 1, MID + q[4] do
        local r = rows[y]
        rows[y] = sub(r, 1, a) .. sub(d, p + x0, p + x1) .. sub(r, tail)
        p = p + w
      end
      a = b
    end
  end
end
local function put_side(name, f, s)
  local k = s < 0 and -s or s
  local q = SHAPE[tall(name)].sides[f * 8 + k]
  if not q then return end
  local w, right = q[2], s > 0
  local left = right and 30 + q[5] - w or 30 - q[5]
  local a, d, step = left, nil, w + 2
  while a < left + w do
    if cf[a] then a = a + 1
    else
      local b = a
      while b < left + w and not cf[b] do cf[b] = f; cs[b] = k; b = b + 1 end
      d = d or V.load(name)
      local p, x0, x1 = q[1] + (right and q[6] or 0) + 1, a - left, b - left
      for y = MID - q[3] + 1, MID + q[4] do
        local c, m = byte(d, p, p + 1)
        local r = rows[y]
        if right then
          if c < x1 then
            if c >= x0 and m ~= 255 then
              local at = left + c + 1
              rows[y] = sub(r, 1, at - 1) .. char(byte(r, at) & ~m & 255 | byte(d, p + 2 + c)) .. sub(d, p + 3 + c, p + 1 + x1) .. sub(r, b + 1)
            else
              if c < x0 then c = x0 end
              rows[y] = sub(r, 1, left + c) .. sub(d, p + 2 + c, p + 1 + x1) .. sub(r, b + 1)
            end
          end
        elseif c >= x0 and m > 0 then
          if c < x1 and m ~= 255 then
            local at = left + c + 1
            rows[y] = sub(r, 1, a) .. sub(d, p + 2 + x0, p + 1 + c) .. char(byte(r, at) & ~m & 255 | byte(d, p + 2 + c)) .. sub(r, at + 1)
          else
            if c >= x1 then c = x1 - 1 end
            rows[y] = sub(r, 1, a) .. sub(d, p + 2 + x0, p + 2 + c) .. sub(r, left + c + 2)
          end
        end
        p = p + step
      end
      a = b
    end
  end
end

-- cut-out pictures: four bytes per row (start, solid run from, to, end), then the mask, then the ink
local FORMAT = { '<I1', '<I2', '<I3', '<I4' }
local function blend(r, at, s, m, ink, n)
  local out, i = {}, 0
  while n > 0 do
    local k = n < 4 and n or 4
    local fm = FORMAT[k]
    local mask = unpack(fm, s, m)
    i = i + 1
    if mask == 0 then out[i] = sub(r, at, at + k - 1)
    else out[i] = pack(fm, unpack(fm, r, at) & ~mask & (k < 4 and (1 << k * 8) - 1 or -1) | unpack(fm, s, ink)) end
    at, m, ink, n = at + k, m + k, ink + k, n - k
  end
  return concat(out)
end
local high = 416 -- how many rows are being filled
local function lay(name, left, a, b, dy)
  local m = index[name]
  local s, w, h, top = V.load(name), m[3], m[4], m[6] + (dy or 0)
  local y0, y1 = max(0, -top), min(h, high - top)
  for y = y0, y1 - 1 do
    local lo, from, to, hi = byte(s, y * 4 + 1, y * 4 + 4)
    if lo < a then lo = a end
    if hi > b then hi = b end
    if lo < hi then
      if from < lo then from = lo elseif from > hi then from = hi end
      if to > hi then to = hi elseif to < from then to = from end
      local r, mk = rows[top + y + 1], h * 4 + y * w + 1
      local ink = mk + w * h
      rows[top + y + 1] = sub(r, 1, left + lo) .. (from > lo and blend(r, left + lo + 1, s, mk + lo, ink + lo, from - lo) or '') .. sub(s, ink + from, ink + to - 1)
        .. (hi > to and blend(r, left + to + 1, s, mk + to, ink + to, hi - to) or '') .. sub(r, left + hi + 1)
    end
  end
end
-- e: { picture, ahead, aside, on the wall?, dy }
local function place(e)
  local m, f, s = index[e[1]], e[2], e[3]
  if not m then error('no picture ' .. e[1]) end
  local left = m[5] + (e[4] and s * WID[f] // 8 or s * NEAR[f])
  local k = s < 0 and -s or s
  if e.side then
    local q=SHAPE[1].sides[f*8+k]
    if not q then return end
    local center=q[5]-q[2]//2
    left=30+(s>0 and center or -center)-m[3]//2
  end
  local a, b, best, at = max(0, -left), min(m[3], ROW - left), 0, nil
  local i = a
  while i < b do -- the widest part not hidden by a wall
    local c = cf[left + i]
    local free
    if e.side then free = c == f and cs[left+i] == k elseif e[4] then free = c == f - .5 and cs[left + i] == s else free = not c or c > f or c == f and cs[left + i] > k end
    if free then
      local j = i + 1
      while j < b do
        c = cf[left + j]
        if e.side and c == f and cs[left+j] == k or not e.side and e[4] and (c == f - .5 and cs[left + j] == s) or not e[4] and (not c or c > f or c == f and cs[left + j] > k) then j = j + 1 else break end
      end
      if j - i > best then best, at = j - i, i end
      i = j
    else i = i + 1 end
  end
  if at then lay(e[1], left, at, at + best, e[5]) end
  return at ~= nil
end

-- look: { wall = function(ahead, aside) -> face or nil, floor; ceil = name; along = the player looks along x; marks, list; hand }
function V.show(look)
  V.tidy()
  local up = V.load('ceil:' .. look.ceil)
  for y = 1, MID do rows[y] = sub(up, y * 60 - 59, y * 60) end
  local wall, floors = {}, {}
  for f = 0, 5 do
    for s = -f - 2, f + 2 do wall[f * 16 + s], floors[f * 16 + s] = look.wall(f, s) end
  end
  for f = 0, 5 do -- the floor, band by band
    V.tidy()
    local y0, y1, run, n = MID + (HALF[f + 1] or 14) + 1, MID + HALF[f], {}, 0
    if f == 5 then y0 = MID + 14 + 1 end
    for s = -f - 2, f + 2 do
      local k = not wall[f * 16 + s] and floors[f * 16 + s]
      if k and (n == 0 or run[n][2] ~= k) then n = n + 1; run[n] = { s - .5, k } end
    end
    if n == 0 then n = 1; run[1] = { 0, 'conc' } end
    for i = 1, n do
      local k = run[i][2]
      run[i][3], run[i][4] = V.load('floor:' .. k), (k == 'rail' or k == 'wood') and (k == 'rail') == look.along and 12480 or 0
    end
    local d, o = run[1][3], run[1][4]
    for y = y0, y1 do local p = o + (y - MID) * 60; rows[y] = sub(d, p - 59, p) end
    for i = 2, n do
      local x, d, o = run[i][1], run[i][3], run[i][4]
      for y = y0, y1 do
        local c = floor(240 + (y - MID - .5) / R * x)
        if c < 480 then
          if c < 0 then c = 0 end
          local at, r, p = c >> 3, rows[y], o + (y - MID - 1) * 60
          local m = 255 >> (c & 7)
          rows[y] = sub(r, 1, at) .. char(byte(r, at + 1) & ~m & 255 | byte(d, p + at + 1) & m) .. sub(d, p + at + 2, p + 60)
        end
      end
    end
  end
  local dark = look.ceil == 'sky' and ('\x55'):rep(60) or ('\xff'):rep(60)
  for y = MID + 1, MID + 14 do rows[y] = dark end
  for i = 0, 59 do cf[i] = nil end
  for f = 0, 5 do
    V.tidy()
    if f > 0 then
      for s = -f - 1, f + 1 do
        local w = wall[f * 16 + s]
        if w and not wall[(f - 1) * 16 + s] and math.abs(s) <= f + 1 then
          if w == 'train_cab' and not look.along then w = 'train' end
          put_front(w, f, s)
        end
      end
    end
    if f < 5 then
      for k = 1, f + 2 do
        for s = -k, k, 2 * k do
          local w = wall[f * 16 + s]
          if w and not wall[f * 16 + s + (s > 0 and -1 or 1)] then
            if w == 'train_cab' and look.along then w = 'train' end
            put_side(w, f, s)
          end
        end
      end
    end
  end
  for _, e in ipairs(look.marks or {}) do place(e) end
  table.sort(look.list, function(a, b)
    if a[2] ~= b[2] then return a[2] > b[2] end
    if a.pool or b.pool then return a.pool == true and not b.pool end
    return a.ground == true and not b.ground
  end)
  for _, e in ipairs(look.list) do V.tidy(); e.seen = place(e) end
  if look.hand then local m = index[look.hand]; lay(look.hand, m[5], max(0, -m[5]), min(m[3], ROW - m[5])) end
  layer = layer or assert(ctx.layers:create(480, 416))
  put(layer, rows, 416)
end
function V.layer() return layer end

-- whole pictures (comics, the base): opaque, 480 dots wide; the second layer is as big as the biggest of them
local shown, tall -- while the same picture is shown nothing is read: this is also called when a frame is drawn
function V.picture(name, patches) -- patches: { cut-out picture, bytes to the right, dots down }, from the far ones to the near ones
  local key = name .. (patches and patches.key or '')
  small = small or assert(ctx.layers:create(480, 480))
  if shown ~= key then
    local d, m = V.load(name), index[name]
    if patches and #patches > 0 then
      local h = m[4]
      for y = 0, h - 1 do rows[y + 1] = sub(d, y * 60 + 1, y * 60 + 60) end
      high = h
      for i, q in ipairs(patches) do
        if i % 8 == 0 then V.tidy() end
        local left = index[q[1]][5] + (q[2] or 0)
        lay(q[1], left, max(0, -left), min(index[q[1]][3], ROW - left), q[3])
      end
      high = 416
      put(small, rows, h)
      for y = 417, h do rows[y] = nil end
    else assert(small:set_bits(d, 0)) end
    shown, tall = key, m[4]
  end
  return small, tall
end
local icons
function V.icons() -- weapons and things seen from the side: one sheet
  if not icons then local m = index['sheet']; icons = assert(ctx.layers:create(m[3] * 8, m[4])); assert(icons:set_bits(V.load('sheet'), 0)) end
  return icons
end
return V
