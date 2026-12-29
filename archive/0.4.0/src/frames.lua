-- The pictures. Every view of the map is drawn on a computer beforehand (art/render.py); the reader only
-- unpacks one: a line of base64 -> zlib -> 24960 bytes of a 480x416 black and white picture -> layer:set_bits.
local index = require('frames_index')
local F = { W = 480, H = 416, SIZE = 24960, KEEP = 8, stats = { read = 0, hit = 0, ms = 0 } }
local ctx, layer, timer
local cache, order = {}, {}
local arms
local sprites, used = {}, {}

function F.open(c)
  ctx = c
  cache, order, sprites, used = {}, {}, {}, {}
  layer, arms = assert(c.layers:create(F.W, F.H)), nil
end
local function line(file, at)
  local r = assert(ctx.package:open_text(file, { max_line_bytes = 65536 }))
  assert(r:seek(at))
  local s, err = r:read_line()
  r:close()
  return assert(s, err)
end

-- the name of a view: the variant with the most open doors among those that are open now
function F.name(p, solid_free)
  local cell = index.views[p.x .. '_' .. p.y]
  if not cell then return end
  local mode = p.power and 'p' or p.lamp and 't' or 'd'
  local a, b = p.door_a, p.door_b
  for _, tag in ipairs(a and b and { 'ab', 'a', 'b', '' } or a and { 'a', '' } or b and { 'b', '' } or { '' }) do
    local at = cell:match(' ' .. p.d .. tag .. mode .. ':(%d+)')
    if at then return 'v_' .. p.x .. '_' .. p.y .. '.txt', tonumber(at) end
  end
end
local function load(file, at)
  local key = file .. at
  if cache[key] then F.stats.hit = F.stats.hit + 1; return cache[key] end
  local t = ctx.clock:millis()
  local bits = assert(ctx.zlib:decompress(assert(ctx.base64:decode(line(file, at)))))
  assert(#bits == F.SIZE, 'a damaged picture')
  F.stats.read, F.stats.ms = F.stats.read + 1, (ctx.clock:millis() - t) & 0x7FFFFFFF
  cache[key] = bits
  order[#order + 1] = key
  if #order > F.KEEP then cache[table.remove(order, 1)] = nil end
  return bits
end

-- cut-out pictures of dogs and things: a mask and ink of the same size, laid over the view word by word.
-- (ctx.image:decode could do it, but the preview of Studio has no such thing.)
local unpack, pack = string.unpack, string.pack
local function sprite(name)
  local s = sprites[name]
  if not s then
    s = assert(ctx.zlib:decompress(assert(ctx.base64:decode(line('sprites.txt', index.sprites[name][1])))))
    sprites[name] = s
    used[#used + 1] = name
    if #used > 8 then sprites[table.remove(used, 1)] = nil end
  end
  return s
end
-- its width in bytes, height, left byte when it stands in the middle, top row
function F.size(name) local m = index.sprites[name]; return m[2], m[3], m[4], m[5] end
-- e: { name, left byte on the screen, first and last visible byte of the picture + 1 }
-- Each row of a picture begins with four bytes: start, solid run from, to, end. The solid run is copied as it is, only the ragged
-- edges go through the mask.
local ROW = F.W // 8
local FORMAT = { '<I1', '<I2', '<I3', '<I4' }
local function blend(bits, at, s, m, ink, n) -- n bytes through the mask
  if n <= 4 then
    local f = FORMAT[n]
    return pack(f, unpack(f, bits, at) & ~unpack(f, s, m) & (n < 4 and (1 << n * 8) - 1 or -1) | unpack(f, s, ink))
  end
  local out = {}
  while n > 0 do
    local k = n < 4 and n or 4
    local f = FORMAT[k]
    local mask = unpack(f, s, m)
    if mask == 0 then out[#out + 1] = bits:sub(at, at + k - 1)
    else out[#out + 1] = pack(f, unpack(f, bits, at) & ~mask & (k < 4 and (1 << k * 8) - 1 or -1) | unpack(f, s, ink)) end
    at, m, ink, n = at + k, m + k, ink + k, n - k
  end
  return table.concat(out)
end
local function lay(bits, e)
  local s, w, h, _, top = sprite(e[1]), F.size(e[1])
  local a, b = math.max(e[3], -e[2]), math.min(e[4], ROW - e[2])
  local y0, y1 = math.max(0, -top), math.min(h, F.H - top)
  local out, n, done = {}, 0, 1 -- done: the first byte of the view not copied yet
  for y = y0, y1 - 1 do
    local lo, from, to, hi = s:byte(y * 4 + 1, y * 4 + 4)
    if lo < a then lo = a end
    if hi > b then hi = b end
    if lo < hi then
      if from < lo then from = lo elseif from > hi then from = hi end
      if to > hi then to = hi elseif to < from then to = from end
      local at, m = (top + y) * ROW + e[2] + 1, h * 4 + y * w + 1
      local ink = m + w * h
      out[n + 1] = bits:sub(done, at + lo - 1)
      n = n + 1
      if from > lo then n = n + 1; out[n] = blend(bits, at + lo, s, m + lo, ink + lo, from - lo) end
      if to > from then n = n + 1; out[n] = s:sub(ink + from, ink + to - 1) end
      if hi > to then n = n + 1; out[n] = blend(bits, at + to, s, m + to, ink + to, hi - to) end
      done = at + hi
    end
  end
  out[n + 1] = bits:sub(done)
  return table.concat(out)
end

function F.show(p, list) -- the view and the pictures on it, the far ones first
  local file, at = F.name(p)
  local bits = load(assert(file, 'no picture for this place'), at)
  for _, e in ipairs(list or {}) do bits = lay(bits, e) end
  assert(layer:set_bits(bits, 0))
end
function F.cover() assert(layer:set_bits(load('cover.txt', 0), 0)) end
function F.layer() return layer end
function F.arms() -- the weapons from the side, one under another, 256x64 each
  if not arms then
    arms = assert(ctx.layers:create(256, 320))
    assert(arms:set_bits(assert(ctx.zlib:decompress(assert(ctx.base64:decode(line('arms.txt', 0))))), 0))
  end
  return arms
end
function F.hand(id) -- the weapon in hand, whole
  local name = 'hand_' .. id
  local w, _, left = F.size(name)
  return { name, left, 0, w }
end

function F.stop() if timer then timer:cancel(); timer = nil end end
-- reads the likely next pictures while the player looks at this one, one per callback
function F.ahead(list)
  F.stop()
  local i = 0
  local function step()
    timer = nil
    i = i + 1
    if not list[i] then return end
    local file, at = F.name(list[i])
    if file then load(file, at) end
    if list[i + 1] then timer = ctx:after(30, step) end
  end
  timer = ctx:after(120, step)
end

return F
