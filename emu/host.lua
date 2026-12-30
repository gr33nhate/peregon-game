-- A stand-in for the reader: the part of ctx the game uses, strict about arguments and limits.
-- py: functions of emu/emu.py. Returns the control functions for Python.
local py, WIDTH, HEIGHT = ...
local H = { problems = {}, layers = 0, fonts = {}, font_n = 0, saves = 0, quit = false }
local now, timers, in_draw, dirty = 0, {}, false, false
local function bad(s) H.problems[#H.problems + 1] = s end
local function int(v, what) if math.type(v) ~= 'integer' then bad(what .. ' is not an integer: ' .. tostring(v)); return math.floor(tonumber(v) or 0) end return v end

local Font = {}; Font.__index = Font
-- signs of Chinese and Japanese: a line may end after any of them, except by the rules of "Text box" in the docs
local NOT_FIRST, NOT_LAST = {}, {}
for _, c in utf8.codes(',.:;!?)]}、。，．：；！？」』”’）】》〉〕］｝〗〙〛ー々') do NOT_FIRST[c] = true end
for _, c in utf8.codes('([{"‘“「『（【《〈〔〖〘〚［｛') do NOT_LAST[c] = true end
local function wrap_cjk(font, para, w) -- -> { { text, the byte it ends at }, ... }
  local cs, at = {}, {}
  for p, c in utf8.codes(para) do cs[#cs + 1] = c; at[#at + 1] = p end
  at[#at + 1] = #para + 1
  local function can(i) -- a break between the signs i - 1 and i
    local a, b = cs[i - 1], cs[i]
    return (a == 32 or a >= 0x2E80 or b >= 0x2E80) and b ~= 32
  end
  local out, first = {}, 1
  while first <= #cs do
    while cs[first] == 32 do first = first + 1 end
    if first > #cs then break end
    local last, i = nil, first + 1
    while i <= #cs + 1 do
      if font:measure((para:sub(at[first], at[i] - 1):gsub(' +$', ''))) > w then break end
      if i == #cs + 1 or can(i) then last = i end
      i = i + 1
    end
    if not last then bad('a word wider than its box: ' .. para); last = math.max(first + 1, i - 1) end
    if last <= #cs then
      local k = last
      for _ = 0, 8 do
        if k <= first then break end
        if can(k) and not NOT_FIRST[cs[k]] and not NOT_LAST[cs[k - 1]] then last = k; break end
        k = k - 1
      end
    end
    out[#out + 1] = { (para:sub(at[first], at[last] - 1):gsub(' +$', '')), at[last] - 1 }
    first = last
  end
  return out
end
function Font:measure(s, o) return s == '' and 0 or py.measure(self.px, s) + (o and o.bold and 1 or 0) end
function Font:lines(s, w, o)
  local out, bold = {}, o and o.bold and 1 or 0
  w = w - bold
  local pos = 1
  while pos <= #s + 1 do
    local e = s:find('\n', pos, true) or #s + 1
    local para = s:sub(pos, e - 1)
    if o.wrap == 'none' or para == '' then out[#out + 1] = { para, e }
    elseif para:find('[\xE2-\xEF][\xBA-\xBF\x80-\xBF][\x80-\xBF]') and para:find('[\xE3-\xEF]') then
      local L = wrap_cjk(self, para, w)
      for i, l in ipairs(L) do out[#out + 1] = { l[1], i == #L and e or pos + l[2] - 1 } end
    else
      local cur, cur_end, at = nil, 0, 1
      while true do
        local a, b = para:find('[^ ]+', at)
        if not a then break end
        local word = para:sub(a, b)
        local try = cur and cur .. ' ' .. word or word
        if cur and self:measure(try) > w then out[#out + 1] = { cur, pos + cur_end - 1 }; cur = word else cur = try end
        if self:measure(cur) > w and not cur:find(' ') then bad('a word wider than its box: ' .. cur) end
        cur_end, at = b, b + 1
      end
      out[#out + 1] = { cur or '', e }
    end
    pos = e + 1
  end
  return out
end
function Font:layout(s, w, h, o)
  local L, gap = self:lines(s, w, o or {}), o and o.line_gap or 0
  local n = math.min(#L, (h + gap) // (self.line_height + gap))
  return n, n * self.line_height + math.max(0, n - 1) * gap, n == 0 and 0 or n == #L and #s or L[n][2]
end

local ops, count
local g = {}
local function op(...) count = count + 1; if count > 1024 then bad('more than 1024 commands in a frame') end; ops[#ops + 1] = { ... } end
function g:size() return WIDTH, HEIGHT end
function g:clear(c) ops = {}; op('clear', c or 0) end
function g:rect(x, y, w, h, o) o = o or {}; op('rect', int(x, 'rect x'), int(y, 'rect y'), int(w, 'rect w'), int(h, 'rect h'), o.color or 15, o.fill and 1 or 0, int(o.line_width or 1, 'line_width'), int(o.radius or 0, 'radius')) end
function g:circle(x, y, r, o) op('circle', int(x, 'circle x'), int(y, 'circle y'), int(r, 'circle r'), o.color or 15) end
function g:polygon(t, o)
  if #t < 6 or #t > 256 or #t % 2 == 1 then bad('polygon of ' .. #t .. ' numbers') end
  for i = 1, #t do int(t[i], 'polygon point') end
  op('polygon', o.color or 15, table.unpack(t))
end
function g:text_box(x, y, w, h, s, o)
  local f = o.font
  int(x, 'text x'); int(y, 'text y'); int(w, 'text w'); int(h, 'text h')
  if getmetatable(f) ~= Font then bad('no font'); return end
  if not utf8.len(s) then bad('a broken string') end
  local L, gap, clipped = f:lines(s, w, o), o.line_gap or 0, false
  local n = math.min(#L, (h + gap) // (f.line_height + gap))
  if n < #L then clipped = true end
  local top = o.valign == 'middle' and y + (h - (n * f.line_height + (n - 1) * gap)) // 2 or y
  for i = 1, n do
    local line = L[i][1]
    local lw = f:measure(line, o)
    if lw > w then clipped = true end
    local lx = o.align == 'center' and x + (w - lw) // 2 or o.align == 'right' and x + w - lw or x
    op('text', lx, top + (i - 1) * (f.line_height + gap), f.px, o.color or 15, o.bold and 1 or 0, line)
  end
  if clipped then bad('text does not fit: ' .. s:sub(1, 60)) end
end
function g:image(img, x, y, o)
  o = o or {}
  if not img or img.released then bad('a released image'); return end
  local s = o.src or { x = 0, y = 0, w = img.width, h = img.height }
  if s.x < 0 or s.y < 0 or s.w < 1 or s.h < 1 or s.x + s.w > img.width or s.y + s.h > img.height then bad('src outside the image') end
  for _, k in ipairs { 'x', 'y', 'w', 'h' } do int(s[k], 'src') end
  op('image', img.id, int(x, 'image x'), int(y, 'image y'), s.x, s.y, s.w, s.h, o.w or s.w, o.h or s.h, o.invert and 1 or 0)
end
function g:pattern(x, y, w, h, o)
  o = o or {}
  if o.kind and o.kind ~= 'dot' and o.kind ~= 'line' and o.kind ~= 'cross' then bad('pattern kind') end
  op('pattern', int(x, 'pattern x'), int(y, 'pattern y'), int(w, 'pattern w'), int(h, 'pattern h'), o.kind or 'dot', int(o.density or 50, 'density'), o.color or 15)
end

local keys = { up = true, down = true, back = true }
local ctx = { state = {}, api = { major = 2, minor = 42 }, capabilities = { reader = true, pattern = true }, screen = { width = WIDTH, height = HEIGHT, gray_levels = 2 } }
ctx.input = { keys = keys, pointer = true }
ctx.fonts = {}
function ctx.fonts:size(px, sample)
  if int(px, 'font size') < 8 or px > 96 then bad('font size ' .. px) end
  local k = px .. '|' .. tostring(sample)
  if not H.fonts[k] then H.fonts[k] = true; H.font_n = H.font_n + 1; if H.font_n > 32 then bad('more than 32 fonts') end end
  return setmetatable({ px = px, line_height = px * 13 // 10, ascent = px }, Font)
end
ctx.layers = {}
function ctx.layers:create(w, h)
  local most = math.max(WIDTH, HEIGHT, 800) -- section 11; both readers are 480 x 800, the smaller screens of the tests are not real
  if int(w, 'layer w') < 1 or w > most or int(h, 'layer h') < 1 or h > most then bad('a layer of ' .. w .. ' x ' .. h); return nil, 'invalid_argument' end
  if w > WIDTH and WIDTH >= 480 then bad('a layer wider than the screen: the preview of Studio spoils what is to the right of it') end
  H.layers = H.layers + 1
  if H.layers > 4 then return nil, 'limit_exceeded' end
  local L = { id = py.layer(w, h), width = w, height = h }
  function L:set_bits(b, y)
    if in_draw then return nil, 'busy' end
    if type(b) ~= 'string' or #b == 0 or #b % ((w + 7) // 8) ~= 0 then return nil, 'invalid_argument' end
    y = y or 0
    if math.type(y) ~= 'integer' or y < 0 or y + #b // ((w + 7) // 8) > h then return nil, 'invalid_argument' end
    py.set_bits(L.id, b, y); return true
  end
  return L
end
ctx.zlib = {}; function ctx.zlib:decompress(b) return py.inflate(b) end
ctx.base64 = {}; function ctx.base64:decode(s) return py.unbase64(s) end
ctx.package = {}
function ctx.package:open_text(name, o)
  if in_draw then bad('a file read in on_draw') end
  local size = py.file_size(name)
  if not size then return nil, 'not_found' end
  if size > 1048576 then return nil, 'limit_exceeded' end
  local r, at = {}, 0
  function r:seek(n) if n < 0 or n > size then return nil, 'invalid_argument' end; at = int(n, 'seek'); return true end
  function r:read_line()
    local s = py.line(name, at)
    if not s then return nil end
    if #s > o.max_line_bytes then return nil, 'limit_exceeded' end
    at = at + #s + 1; return s
  end
  function r:close() return true end
  return r
end
ctx.gc = {}; local gc = collectgarbage; H.peak = 0
function ctx.gc:count() local n = gc('count') * 1024 // 1 | 0; if n > H.peak then H.peak = n end; return n end
function ctx.gc:collect() gc() end
ctx.clock = {}; function ctx.clock:millis() return now end
function ctx.clock:now() return { valid = true, epoch_sec = H.seed or 1, revision = 1 } end
ctx.i18n = { locale = 'ru' }
-- private files and JSON, as strict as sections 9 and 10 of the docs
local function name_ok(n) return type(n) == 'string' and #n >= 1 and #n <= 64 and not n:find('[^a-z0-9._-]') and n:sub(1, 1) ~= '.' and n:sub(-1) ~= '.' end
ctx.storage = {}
function ctx.storage:read(n) if in_draw then bad('a file read in on_draw') end; if not name_ok(n) then bad('file name ' .. tostring(n)); return nil, 'invalid_argument' end; H.reads = (H.reads or 0) + 1; local s = py.disk_get(n); if not s then return nil, 'not_found' end return s end
function ctx.storage:write(n, s) if in_draw then bad('a file written in on_draw') end; if not name_ok(n) then bad('file name ' .. tostring(n)); return nil, 'invalid_argument' end; if #s > 262144 then bad('a big file'); return nil, 'limit_exceeded' end; H.writes = (H.writes or 0) + 1; H.biggest = math.max(H.biggest or 0, #s); py.disk_put(n, s); return true end
function ctx.storage:remove(n) py.disk_put(n, nil); return true end
function ctx.storage:exists(n) return py.disk_get(n) ~= nil end
local function enc(v, depth)
  local t = type(v)
  if depth > 32 then error('deep') end
  if t == 'table' then
    local n, out = 0, {}
    for k in pairs(v) do n = n + 1 end
    if n == #v then for i = 1, n do out[i] = enc(v[i], depth + 1) end; return '[' .. table.concat(out, ',') .. ']' end
    for k, x in pairs(v) do if type(k) ~= 'string' then error('mixed keys: ' .. tostring(k)) end; out[#out + 1] = py.quote(k) .. ':' .. enc(x, depth + 1) end
    table.sort(out); return '{' .. table.concat(out, ',') .. '}'
  elseif t == 'string' then return py.quote(v) elseif t == 'boolean' then return tostring(v)
  elseif t == 'number' then if v ~= v or v == math.huge or v == -math.huge then error('not a number') end return tostring(v) end
  error('a ' .. t)
end
ctx.json = { null = {} }
function ctx.json:encode(v) local ok, s = pcall(enc, v, 1); if not ok then bad('json: ' .. tostring(s)); return nil, 'invalid_argument' end return s end
function ctx.json:decode(s) return py.decode(s) end
-- the player's library
ctx.reader = { list = {} }
function ctx.reader:library(q) local out = {}; for i, b in ipairs(ctx.reader.list) do if i <= (q.limit or 20) then out[i] = b end end; return { total = #ctx.reader.list, books = out } end
ctx.system = {}
function ctx.system:can_open() return true end
function ctx.system:open(k, o) H.opened = o.id; return true end
H.budget = 0; ctx.budget = {}; function ctx.budget:extend() return true end
function ctx:invalidate() dirty = true end
function ctx:defer_full_refresh(ms) int(ms, 'defer') end
function ctx:after(ms, fn)
  local t = { at = now + int(ms, 'after'), fn = fn }
  timers[#timers + 1] = t
  function t:cancel() t.dead = true end
  return t
end
function ctx:save_state() H.saves = H.saves + 1; return py.save(H.dump(ctx.state)) end
function ctx:quit() H.quit = true end

function H.dump(v, depth) -- JSON, as strict as the reader: depth and kinds of values
  depth = depth or 0
  local t = type(v)
  if t == 'table' then
    if depth > 5 then bad('the save is deeper than 6 tables') end
    local out = {}
    if #v > 0 or next(v) == nil then for i = 1, #v do out[i] = H.dump(v[i], depth + 1) end; return '[' .. table.concat(out, ',') .. ']' end
    for k, x in pairs(v) do out[#out + 1] = string.format('"%s":%s', k, H.dump(x, depth + 1)) end
    table.sort(out); return '{' .. table.concat(out, ',') .. '}'
  elseif t == 'string' then return py.quote(v)
  elseif t == 'number' or t == 'boolean' then return tostring(v) end
  bad('the save holds a ' .. t); return 'null'
end

-- the sandbox of the docs: no io, os, load, debug, collectgarbage
local env, loaded = { assert = assert, error = error, ipairs = ipairs, next = next, pairs = pairs, pcall = pcall, xpcall = xpcall, select = select, tonumber = tonumber, tostring = tostring, type = type,
  setmetatable = setmetatable, getmetatable = getmetatable, rawget = rawget, rawset = rawset, rawequal = rawequal, rawlen = rawlen, math = math, string = string, table = table, utf8 = utf8, coroutine = coroutine, print = print }, {}
env._G = env
setmetatable(env, { __index = function(_, k) bad('an unknown global ' .. tostring(k)) end })
function env.require(n)
  if loaded[n] == nil then loaded[n] = assert(load(py.code(n), '=' .. n .. '.lua', 't', env))() or true end
  return loaded[n]
end
local steps = 0
local function call(name, ...)
  local fn = rawget(env, name)
  steps = 0
  debug.sethook(function() steps = steps + 100 end, '', 100)
  local ok, r = xpcall(fn, debug.traceback, ctx, ...)
  debug.sethook()
  if not ok then error(r, 0) end
  return r, steps
end
function H.start(state, books)
  if books == false then ctx.reader, ctx.capabilities.reader = nil, false elseif books then ctx.reader.list = books end
  ctx.state = state or {}
  assert(load(py.code('index'), '=index.lua', 't', env))()
  local _, n = call('on_load'); return n
end
function H.input(ev) local r, n = call('on_input', ev); return r, n end
function H.draw() in_draw = true; count = 0; local _, n = call('on_draw', g); in_draw = false; dirty = false; return ops, n, count end
function H.wait(ms) -- lets the time pass, running the timers
  local till, worst = now + ms, 0
  while true do
    local best
    for i, t in ipairs(timers) do if not t.dead and t.at <= till and (not best or t.at < timers[best].at) then best = i end end
    if not best then break end
    local t = table.remove(timers, best)
    now = math.max(now, t.at)
    env.__timer = function(c) t.fn(c) end
    local _, n = call('__timer'); worst = math.max(worst, n)
  end
  now = till
  return dirty, worst
end
H.ctx, H.env, H.keys = ctx, env, keys
function H.module(n) return env.require(n) end
return H
