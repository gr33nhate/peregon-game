-- The view from the eyes, put together from pieces of walls, floors and cut-out pictures. The pieces are made by art/blocks.py;
-- the widths of a cell at the depth lines are multiples of 16, so walls lie on whole bytes and are copied, not computed.
-- The list of the pictures is too long for the code and for the memory. It lies in the data, cut into short lines by the sum of the
-- letters of a name, and pics.lua only knows where every line starts. (A test without a package gives the whole list as one string.)
local ctx
local V = { stats = { read = 0, ms = 0, collections = 0, hits = 0 } }
local dir, known = require('pics'), 0
local list, open_line, last = type(dir) == 'string' and '\n' .. dir, nil, nil
local function V_line(at) -- the number of a file and the byte where a line starts
  local t=ctx.clock:millis()
  local r = assert(ctx.package:open_text(('q%02d.txt'):format(at >> 20), { max_line_bytes = 65536 }))
  assert(r:seek(at & 0xFFFFF))
  local s = assert(r:read_line())
  r:close()
  V.stats.read=V.stats.read+1
  V.stats.ms=V.stats.ms+((ctx.clock:millis()-t)&0x7FFFFFFF)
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
local MID, ROW = 208, 60
local WID, HALF = { 336, 144, 96, 64, 48, 32 }, { [0] = 208, 145, 62, 41, 28, 20, 14 }
local NEAR = { 34, 16, 10, 7, 5 } -- how far a step aside moves a thing, in bytes, at every distance
local R = .431
local sub, byte, char, unpack, pack, concat, floor, min, max = string.sub, string.byte, string.char, string.unpack, string.pack, table.concat, math.floor, math.min, math.max
local layer, small, fresh, least, slack
local frames,capacity,next_frame={},0,0
local unpack_rows = table.unpack
-- Two shelves. 'ready': pictures and parts of walls as they are drawn. 'tight': what was read from the card, still compressed, three times smaller.
-- A view of a street needs 300 KB of whole walls: with one shelf they pushed each other out and every step read 100 KB from the card (0.14 - 0.16).
local ready, tight, now = {}, {}, 0
local function empty(shelf, limit) shelf.at, shelf.used, shelf.held, shelf.limit = {}, {}, 0, limit or shelf.limit end
local function keep(shelf, name, s) -- what was not asked for the longest goes first
  local at, used = shelf.at, shelf.used
  while shelf.held + #s > shelf.limit do
    local old, when
    for k, t in pairs(used) do if not when or t < when then old, when = k, t end end
    if not old then break end
    shelf.held = shelf.held - #at[old]; at[old], used[old] = nil, nil
  end
  now = now + 1; at[name], used[name], shelf.held = s, now, shelf.held + #s
  return s
end
local function kept(shelf, name) local s = shelf.at[name]; if s then now = now + 1; shelf.used[name] = now end; return s end

function V.open(c)
  ctx, layer, small, fresh, least = c, nil, nil, 0, 0
  -- Measure spare space once with the original bounded allocation probe.
  -- A tight heap keeps no snapshots. Larger heaps reuse the strips we
  -- already pass to set_bits. Leave space for story modules and saves.
  local spare=0
  pcall(function()
    local t={}
    for i=1,36 do t[i]=('\0'):rep(50000); spare=i end
  end)
  if spare>=36 then
    slack,capacity=670000,10
    empty(ready,210000); empty(tight,235000)
  elseif spare>=22 then
    slack,capacity=205000,4
    empty(ready,90000); empty(tight,52000)
  else
    slack,capacity=135000,0
    empty(ready,60000); empty(tight,38000)
  end
  frames,next_frame={},0
  ctx.gc:collect()
end
local function fetch(name, n) -- the compressed picture, or part n of it: from the memory or from the card
  local key = n and n .. name or name
  local s = kept(tight, key)
  if s then return s end
  V.tidy()
  local at = index[name]
  if not at then error('no picture ' .. tostring(name)) end
  local t = ctx.clock:millis()
  local r = assert(ctx.package:open_text(at[1], { max_line_bytes = 65536 }))
  local from = at[2]
  if n then -- five figures for every part: where its line starts
    local head = kept(tight, name)
    if not head then assert(r:seek(from)); head = keep(tight, name, assert(r:read_line())); V.stats.read=V.stats.read+1 end
    from = from + tonumber(sub(head, n * 5 - 4, n * 5))
  end
  assert(r:seek(from))
  s = assert(ctx.base64:decode(assert(r:read_line())))
  r:close()
  fresh = fresh + #s * 7 // 3
  V.stats.read, V.stats.ms = V.stats.read + 1, V.stats.ms + ((ctx.clock:millis() - t) & 0x7FFFFFFF)
  return keep(tight, key, s)
end
function V.load(name)
  local s = kept(ready, name)
  if s then return s end
  s = assert(ctx.zlib:decompress(fetch(name)))
  fresh = fresh + #s
  return keep(ready, name, s)
end
-- a part of a wall or of a floor: each is compressed alone and is read alone
local function part(name, n, from, size)
  from, size = from or (n - 1) * 12480, size or 12480
  if list then return sub(V.load(name), from + 1, from + size) end -- a test without a package
  local key = n .. name
  local s = kept(ready, key)
  if s then return s end
  s = assert(ctx.zlib:decompress(fetch(name, n)))
  assert(#s == size)
  fresh = fresh + #s
  return keep(ready, key, s)
end
function V.room() return capacity>0 and '+' or '-' end -- snapshots available?
function V.drop() frames,next_frame={},0;empty(ready); empty(tight); ctx.gc:collect(); fresh, least = 0, ctx.gc:count() end
function V.tidy() -- called before heavy work: free memory must never run out in the middle of a picture
  -- long strings made by the host or by table.concat are not in the count of Lua 5.5 and do not hurry its collector, so what is read is counted here
  -- In the first stations the story modules take less room. Keep the
  -- extra allowance only while the last collection confirmed it is free.
  local room=capacity==4 and min(390000,max(slack,1730000-least)) or slack
  if fresh > min(300000,room) or ctx.gc:count() > least + room then
    ctx.gc:collect()
    V.stats.collections=V.stats.collections+1
    fresh,least=0,ctx.gc:count()
  end
end
-- rows -> a layer, 16 at a time. Joined with '..' and not with table.concat: see V.tidy
local function put(to, t, n, snapshot)
  for y = 0, n - 1, 16 do
    local a, b, c, d, e, f, g, h = unpack_rows(t, y + 1, y + 8)
    local i, j, k, l, m, o, p, q = unpack_rows(t, y + 9, y + 16)
    local strip=a .. b .. c .. d .. e .. f .. g .. h .. i .. j .. k .. l .. m .. o .. p .. q
    if snapshot then snapshot[y//16+1]=strip end
    assert(to:set_bits(strip,y))
  end
end
function V.has(name) return index[name] ~= nil end

-- where every piece starts in the string of a face, for walls one and three cells high
local function shape(tall)
  local p, n, front, sides = 0, 5, {}, {}
  for i = 1, 5 do
    local up = min(208, HALF[i] * tall)
    local size = WID[i] // 8 * (up + HALF[i])
    front[i] = { p, WID[i] // 8, up, HALF[i], size }
    p = p + size
  end
  for f = 0, 4 do for k = 1, 5 do
    local a = f == 0 and 240 or min(240, floor((k - .5) * WID[f])); local b = floor((k - .5) * WID[f + 1])
    if b < 240 then
      local up, dn, w = min(208, math.ceil(a / (k - .5) * R * tall)), min(208, math.ceil(a / (k - .5) * R)), (a - b) // 8
      local size = (w + 2) * (up + dn)
      sides[f * 8 + k] = { p, w, up, dn, a // 8, size, n + 1 } -- the last: the number of the part, the next one is the right side
      p = p + size * 2; n = n + 2
    end
  end end
  return { front = front, sides = sides, size = p }
end
local SHAPE = { shape(1), nil, shape(3) }
V.TALL = { house = 3, entry = 3, entry1 = 3 }
local kinds = {}
local function tall(name)
  local t = kinds[name]
  if not t then t = name:sub(1,5)=="hall_" and 3 or V.TALL[name:match('^[^+]+')] or 1; kinds[name] = t end
  return t
end

local rows, cf, cs = {}, {}, {}
local lim = {} -- how high over the middle a column may still be drawn: a roof in front hides what is taller
local cap = {} -- the limits of the columns that are being drawn now
-- the free columns from a on, whose limits only grow or only fall: drawn in one go, a row at a time
local function free(a, stop)
  local b, dir, last = a, 0, lim[a] or 208
  local most, least = last, last
  while b < stop and not cf[b] do
    local l = lim[b] or 208
    if l ~= last then
      local g = l > last and 1 or -1
      if dir == 0 then dir = g elseif dir ~= g then break end
      if l > most then most = l elseif l < least then least = l end
      last = l
    end
    cap[b] = l; b = b + 1
  end
  return b, dir, most, least
end
local function put_front(name, i, s)
  local q, left = SHAPE[tall(name)].front[i], 30 + s * WID[i] // 8 - WID[i] // 16
  local w, d = q[2]
  local a, stop = max(0, left), min(ROW, left + w)
  while a < stop do
    if cf[a] then a = a + 1
    else
      local b, dir, most, least = free(a, stop)
      for c = a, b - 1 do cf[c] = i - .5; cs[c] = s end
      d = d or part(name, i, q[1], q[5])
      local up = most < q[3] and most or q[3]
      local p, y = 1 + (q[3] - up) * w, MID - up + 1
      if up > least then -- the edge of a roof runs across: fewer columns in the upper rows
        local lo, hi = a, b
        if dir > 0 then lo = b - 1 else hi = a + 1 end
        while y <= MID - least do
          local t = MID - y + 1
          if dir > 0 then while lo > a and cap[lo - 1] >= t do lo = lo - 1 end else while hi < b and cap[hi] >= t do hi = hi + 1 end end
          local r = rows[y]
          rows[y] = sub(r, 1, lo) .. sub(d, p + lo - left, p + hi - left - 1) .. sub(r, hi + 1)
          p, y = p + w, y + 1
        end
      end
      local x0, x1, tail = a - left, b - left - 1, b + 1
      for y = y, MID + q[4] do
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
      local stop, dir, most, least = free(a, left + w)
      local from = a
      for c = a, stop - 1 do cf[c] = f; cs[c] = k end
      d = d or part(name, right and q[7] + 1 or q[7], right and q[1] + q[6] or q[1], q[6])
      local up = most < q[3] and most or q[3]
      local p, b = 1 + (q[3] - up) * step, stop
      local slope = up > least
      if slope then if dir > 0 then a = b - 1 else b = a + 1 end end
      local x0, x1 = a - left, b - left
      for y = MID - up + 1, MID + q[4] do
        if slope then
          local t = MID - y + 1
          if dir > 0 then while a > from and cap[a - 1] >= t do a = a - 1 end; x0 = a - left
          else while b < stop and cap[b] >= t do b = b + 1 end; x1 = b - left end
          slope = t > least
        end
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
      a = stop
    end
  end
end

-- the part of a tall wall over a low one, or over a way in: the same pictures, only what is higher than one cell
local function over_front(name, i, s)
  local q, left = SHAPE[3].front[i], 30 + s * WID[i] // 8 - WID[i] // 16
  local w, h, d = q[2], HALF[i]
  local a, stop = max(0, left), min(ROW, left + w)
  while a < stop do
    if cf[a] then a = a + 1
    else
      local b, top = a, lim[a]
      while b < stop and not cf[b] and lim[b] == top do lim[b] = min(top or 208, h); b = b + 1 end
      local up = top and top < q[3] and top or q[3]
      if up > h then
        d = d or part(name, i, q[1], q[5])
        local p = 1 + (q[3] - up) * w
        for y = MID - up + 1, MID - h do
          local r = rows[y]
          rows[y] = sub(r, 1, a) .. sub(d, p + a - left, p + b - left - 1) .. sub(r, b + 1)
          p = p + w
        end
      end
      a = b
    end
  end
end
local function over_side(name, f, s)
  local k = s < 0 and -s or s
  local q = SHAPE[3].sides[f * 8 + k]
  if not q then return end
  local w, right = q[2], s > 0
  local left, step = right and 30 + q[5] - w or 30 - q[5], w + 2
  local a, d = left, nil
  while a < left + w do
    if cf[a] then a = a + 1
    else
      local stop, dir, most, least = free(a, left + w)
      local from = a
      for c = a, stop - 1 do lim[c] = min(cap[c], floor((right and c * 8 - 240 or 232 - c * 8) / (k - .5) * R) + 1) end -- the lower end of the column
      d = d or part(name, right and q[7] + 1 or q[7], right and q[1] + q[6] or q[1], q[6])
      local up = most < q[3] and most or q[3]
      local p, b = 1 + (q[3] - up) * step, stop
      local slope = up > least
      if slope then if dir > 0 then a = b - 1 else b = a + 1 end end
      local x0, x1 = a - left, b - left
      for y = MID - up + 1, MID - floor(R * WID[f + 1]) do
        if slope then
          local t = MID - y + 1
          if dir > 0 then while a > from and cap[a - 1] >= t do a = a - 1 end; x0 = a - left
          else while b < stop and cap[b] >= t do b = b + 1 end; x1 = b - left end
          slope = t > least
        end
        local old, c, m = rows[y], byte(d, p, p + 1)
        local cut = (MID - y + .5) / R * (k - .5) -- where the lower edge of this part crosses the row
        if right then
          if c < x0 then c, m = x0, 255 end
          if c < x1 then
            local at = left + c + 1
            local r = sub(old, 1, at - 1) .. char(byte(old, at) & ~m & 255 | byte(d, p + 2 + c) & m) .. sub(d, p + 3 + c, p + 1 + x1) .. sub(old, b + 1)
            local e = floor(240 + cut)
            if e < b * 8 then
              local n, z = e >> 3, 255 >> (e & 7)
              r = n < a and old or sub(r, 1, n) .. char(byte(r, n + 1) & ~z & 255 | byte(old, n + 1) & z) .. sub(old, n + 2)
            end
            rows[y] = r
          end
        elseif c >= x0 and m > 0 then
          if c >= x1 then c, m = x1 - 1, 255 end
          local at = left + c + 1
          local r = sub(old, 1, a) .. sub(d, p + 2 + x0, p + 1 + c) .. char(byte(old, at) & ~m & 255 | byte(d, p + 2 + c) & m) .. sub(old, at + 1)
          local e = floor(240 - cut)
          if e > a * 8 then
            local n, z = e >> 3, 255 >> (e & 7)
            r = n >= b and old or sub(old, 1, n) .. char(byte(old, n + 1) & ~z & 255 | byte(r, n + 1) & z) .. sub(r, n + 2)
          end
          rows[y] = r
        end
        p = p + step
      end
      a = stop
    end
  end
end

-- cut-out pictures: four bytes per row (start, solid run from, to, end), then the mask, then the ink
local FORMAT = { '<I1', '<I2', '<I3', '<I4' }
local function blend(r, at, s, m, ink, n)
  -- Most outlines fit in one byte. Avoid an output table and concat per edge.
  if n==1 then return char(byte(r,at) & ~byte(s,m) | byte(s,ink)) end
  if n<=4 then
    local fm=FORMAT[n]
    return pack(fm,unpack(fm,r,at) & ~unpack(fm,s,m) | unpack(fm,s,ink))
  end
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
      if from==lo+1 and hi==to+1 then
        -- A silhouette with one mixed byte at either edge.
        local x=left+lo
        rows[top+y+1]=sub(r,1,x)..char(byte(r,x+1)&~byte(s,mk+lo)|byte(s,ink+lo))
          ..sub(s,ink+from,ink+to-1)..char(byte(r,left+hi)&~byte(s,mk+to)|byte(s,ink+to))..sub(r,left+hi+1)
      else
      rows[top + y + 1] = sub(r, 1, left + lo) .. (from > lo and blend(r, left + lo + 1, s, mk + lo, ink + lo, from - lo) or '') .. sub(s, ink + from, ink + to - 1)
        .. (hi > to and blend(r, left + to + 1, s, mk + to, ink + to, hi - to) or '') .. sub(r, left + hi + 1)
      end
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
  if at then
    lay(e[1], left, at, at + best, e[5])
    if e.scratched then
      local nick=index['scratch'..f]
      local x=left+(m[3]-nick[3])//2
      local a,b=max(0,left+at-x),min(nick[3],left+at+best-x)
      if b>a then lay('scratch'..f,x,a,b,m[6]+m[4]//2-208) end
    end
  end
  return at ~= nil
end

-- look: { wall = function(ahead, aside) -> face or nil, floor; ceil = name; along = the player looks along x; marks, list; hand }
-- The cache key describes what can actually be seen, including open
-- doors, stains, injuries and weapon pose. Camera position alone is unsafe.
local function frameKey(look,wall,floors)
  local key={look.ceil,look.along and 'x' or 'y',look.verticalRail and 'v' or 'h',look.hand or '-'}
  for f=0,5 do
    for i=f*16-f-2,f*16+f+2 do
      key[#key+1]=wall[i] or '.'..(floors[i] or '-')
    end
  end
  for _,group in ipairs({look.marks or {},look.list}) do
    key[#key+1]=':'
    for _,e in ipairs(group) do
      key[#key+1]=e[1]; key[#key+1]=e[2]; key[#key+1]=e[3]
      key[#key+1]=e[5] or 0; key[#key+1]=e.scratched and 'nick' or e.side and 'side' or '-'
    end
  end
  return concat(key,'|')
end
function V.show(look)
  V.tidy()
  local wall, floors = {}, {}
  for f = 0, 5 do
    for s = -f - 2, f + 2 do
      local w,ground=look.wall(f,s)
      if look.hall and w and w~='house' and w:sub(1,5)~='train' then w='hall_'..w end
      wall[f*16+s],floors[f*16+s]=w,ground
    end
  end
  local key
  if capacity>0 and not look.roof and not look.transient and not list then
    key=frameKey(look,wall,floors)
    for _,snapshot in ipairs(frames) do
      if snapshot.key==key then
        V.stats.hits=V.stats.hits+1
        for i=1,26 do assert(layer:set_bits(snapshot[i],(i-1)*16)) end
        return
      end
    end
  end
  local up = V.load('ceil:' .. look.ceil)
  for y = 1, MID do rows[y] = sub(up, y * 60 - 59, y * 60) end
  for i = 0, 59 do cf[i], lim[i] = nil, nil end
  -- places with a sky and roofs side by side: every cell has a ceiling of its own
  local roof, LOW = look.roof and {}, { fence = true, rubble = true, train = true }
  if roof then
    for f = 0, 5 do for s = -f - 2, f + 2 do if not wall[f * 16 + s] then roof[f * 16 + s] = look.roof(f, s) or look.ceil end end end
    for f = 0, 5 do
      V.tidy()
      local run, n, one = {}, 0, true
      for s = -f - 2, f + 2 do
        local k = roof[f * 16 + s]
        if k and (n == 0 or run[n][2] ~= k) then n = n + 1; run[n] = { s - .5, k, V.load('ceil:' .. k) } end
      end
      if n > 1 or n == 1 and run[1][2] ~= look.ceil then
        for y = MID - HALF[f] + 1, MID - (f == 5 and 0 or HALF[f + 1]) do
          local p = y * 60
          local r = sub(run[1][3], p - 59, p)
          for i = 2, n do
            local c = floor(240 + (MID - y + .5) / R * run[i][1])
            if c < 480 then
              if c < 0 then c = 0 end
              local at, m = c >> 3, 255 >> (c & 7)
              local d = run[i][3]
              r = sub(r, 1, at) .. char(byte(r, at + 1) & ~m & 255 | byte(d, p - 59 + at) & m) .. sub(d, p - 58 + at, p)
            end
          end
          rows[y] = r
        end
      end
    end
  end
  local function above(f, s, w) -- what stands over a low wall under the sky
    return not w and look.lintel(f, s) or w and tall(w) == 1 and not LOW[w:match('^[^+_]+')] and 'house' or nil
  end
  local function inner(w) return tall(w) == 3 and look.within or w end -- a house seen from under its roof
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
      run[i][3] = part('floor:' .. k, (k == 'rail' or k == 'wood') and (k == 'rail' and not look.verticalRail) == look.along and 2 or 1)
    end
    local d = run[1][3]
    for y = y0, y1 do local p = (y - MID) * 60; rows[y] = sub(d, p - 59, p) end
    for i = 2, n do
      local x, d = run[i][1], run[i][3]
      for y = y0, y1 do
        local c = floor(240 + (y - MID - .5) / R * x)
        if c < 480 then
          if c < 0 then c = 0 end
          local at, r, p = c >> 3, rows[y], (y - MID - 1) * 60
          local m = 255 >> (c & 7)
          rows[y] = sub(r, 1, at) .. char(byte(r, at + 1) & ~m & 255 | byte(d, p + at + 1) & m) .. sub(d, p + at + 2, p + 60)
        end
      end
    end
  end
  local dark = look.ceil == 'sky' and ('\x55'):rep(60) or ('\xff'):rep(60)
  if roof then -- far away it is light only under the sky
    dark = ''
    for i = 0, 59 do local k = roof[80 + (i + 2) // 4 - 7]; dark = dark .. ((k or look.ceil) == 'sky' and '\x55' or '\xff') end
  end
  for y = MID + 1, MID + 14 do rows[y] = dark end
  for f = 0, 5 do
    V.tidy()
    if f > 0 then
      for s = -f - 1, f + 1 do
        local w = wall[f * 16 + s]
        if w and not wall[(f - 1) * 16 + s] and math.abs(s) <= f + 1 then
          if w == 'train_cab' and not look.along then w = 'train' end
          if roof then
            if roof[(f - 1) * 16 + s] ~= 'sky' then w = inner(w)
            else local up = above(f, s, w); if up then over_front(up, f, s) end end
          end
          put_front(w, f, s)
        elseif roof and not w and roof[(f - 1) * 16 + s] then
          local a, b = roof[(f - 1) * 16 + s] == 'sky', roof[f * 16 + s] == 'sky'
          if a and not b then over_front(above(f, s), f, s)
          elseif b and not a then
            local left = 30 + s * WID[f] // 8 - WID[f] // 16
            for i = max(0, left), min(59, left + WID[f] // 8 - 1) do if not cf[i] then lim[i] = min(lim[i] or 208, HALF[f]) end end
          end
        end
      end
    end
    if f < 5 then
      for k = 1, f + 2 do
        for s = -k, k, 2 * k do
          local w = wall[f * 16 + s]
          if w and not wall[f * 16 + s + (s > 0 and -1 or 1)] then
            if w == 'train_cab' and look.along then w = 'train' end
            if roof then
              if roof[f * 16 + s + (s > 0 and -1 or 1)] ~= 'sky' then w = inner(w)
              else local up = above(f, s, w); if up then over_side(up, f, s) end end
            end
            put_side(w, f, s)
          elseif roof and not w and roof[f * 16 + s] ~= 'sky' and roof[f * 16 + s + (s > 0 and -1 or 1)] == 'sky' then over_side(above(f, s), f, s) end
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
  for i,e in ipairs(look.list) do if i%4==1 then V.tidy() end; e.seen = place(e) end
  if look.hand then local m = index[look.hand]; lay(look.hand, m[5], max(0, -m[5]), min(m[3], ROW - m[5])) end
  layer = layer or assert(ctx.layers:create(480, 416))
  local snapshot
  if key then
    next_frame=next_frame%capacity+1
    snapshot=frames[next_frame] or {}
    snapshot.key=key;frames[next_frame]=snapshot
  end
  put(layer,rows,416,snapshot)
end
function V.layer() return layer end
function V.post(name) layer = layer or assert(ctx.layers:create(480, 416)); if index[name] then assert(layer:set_bits(V.load(name), 0)); return true end end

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
function V.gallery(list) -- portraits side by side, three in a row, each 160 x 208 cut from its strip
  local key = table.concat(list, ' ')
  small = small or assert(ctx.layers:create(480, 480))
  if shown ~= key then
    local void = ('\xff'):rep(20)
    for r = 0, 1 do
      local a, b, c = list[r * 3 + 1], list[r * 3 + 2], list[r * 3 + 3]
      a, b, c = a and V.load(a), b and V.load(b), c and V.load(c)
      for y = 0, 207 do
        local i = y * 60 + 3
        rows[r * 208 + y + 1] = (a and sub(a, i, i + 19) or void) .. (b and sub(b, i, i + 19) or void) .. (c and sub(c, i, i + 19) or void)
      end
    end
    put(small, rows, 416)
    shown, tall = key, 416
  end
  return small
end
local sheets = {}
function V.icons(name) -- 'sheet': things and letters, 'arms': weapons from the side
  name = name or 'sheet'
  local icons = sheets[name]
  if not icons then -- the sheet is big: it goes to the layer line by line and is not kept in the memory of Lua
    local m = index[name]
    icons = assert(ctx.layers:create(m[3] * 8, m[4]))
    local r = assert(ctx.package:open_text(m[1], { max_line_bytes = 65536 }))
    assert(r:seek(m[2]))
    local rest, y = '', 0
    for _ = 1, m[7] do
      V.tidy()
      local z = assert(r:read_line()); fresh = fresh + #z * 2
      rest = rest .. assert(ctx.zlib:decompress(assert(ctx.base64:decode(z))))
      local n = #rest // m[3]
      assert(icons:set_bits(sub(rest, 1, n * m[3]), y)); fresh = fresh + #rest * 2
      rest, y = sub(rest, n * m[3] + 1), y + n
    end
    r:close()
    sheets[name] = icons
  end
  return icons
end
return V
