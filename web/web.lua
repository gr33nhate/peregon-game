-- Between emu/host.lua and web/host.js: starts the stand-in of the reader inside a browser and hands plain strings over.
local py, w, h, locale, seed, saved = ...
local H = assert(load(py.host(), '=host.lua'))(py, w, h)
local W = {}

-- JSON -> tables. In a save (nums) keys that look like numbers become numbers, as in emu/emu.py
local ESC = { b = '\b', f = '\f', n = '\n', r = '\r', t = '\t' }
local function parse(s, nums)
  local at, value = 1, nil
  local function skip() at = s:find('[^ \t\r\n]', at) or #s + 1; return s:sub(at, at) end
  local function str()
    local out = {}; at = at + 1
    while true do
      local e = s:find('["\\]', at) or error('json: a string without an end')
      out[#out + 1] = s:sub(at, e - 1)
      if s:sub(e, e) == '"' then at = e + 1; return table.concat(out) end
      local c = s:sub(e + 1, e + 1); at = e + 2
      if c == 'u' then
        local n = tonumber(s:sub(at, at + 3), 16); at = at + 4
        if n >= 0xD800 and n < 0xDC00 and s:sub(at, at + 1) == '\\u' then n = 0x10000 + ((n - 0xD800) << 10) + tonumber(s:sub(at + 2, at + 5), 16) - 0xDC00; at = at + 6 end
        out[#out + 1] = utf8.char(n)
      else out[#out + 1] = ESC[c] or c end
    end
  end
  function value()
    local c = skip()
    if c == '"' then return str() end
    if c == '{' then
      local t = {}; at = at + 1
      if skip() == '}' then at = at + 1; return t end
      while true do
        skip(); local k = str(); if nums and k:find('^%-?%d+$') then k = math.tointeger(tonumber(k)) end
        assert(skip() == ':', 'json: no colon'); at = at + 1; t[k] = value()
        c = skip(); at = at + 1
        if c == '}' then return t elseif c ~= ',' then error('json: a broken object') end
      end
    end
    if c == '[' then
      local t, n = {}, 0; at = at + 1
      if skip() == ']' then at = at + 1; return t end
      while true do
        n = n + 1; t[n] = value(); c = skip(); at = at + 1
        if c == ']' then return t elseif c ~= ',' then error('json: a broken list') end
      end
    end
    local word = s:match('^[%w%.%+%-]+', at) or error('json: what is this?'); at = at + #word
    if word == 'true' then return true elseif word == 'false' then return false elseif word == 'null' then return nil end
    return tonumber(word) or error('json: ' .. word)
  end
  return value()
end
function py.decode(s) local ok, v = pcall(parse, s, false); if ok then return v end return nil, 'invalid_argument' end

function W.start()
  H.seed, H.ctx.i18n.locale = seed, locale
  local ok, state = pcall(parse, saved or '{}', true)
  return H.start(ok and state or nil, false) -- the library of the reader is not here
end
function W.wait(ms) return (H.wait(ms)) end
function W.draw() -- fields and commands are parted by bytes that no text of the game holds
  local ops, out = H.draw(), {}
  for i, o in ipairs(ops) do out[i] = table.concat(o, '\31') end
  return table.concat(out, '\30')
end
function W.pointer(phase, x, y, dx, dy, gesture) return H.input { type = 'pointer', phase = phase, x = x, y = y, down_x = dx, down_y = dy, gesture = gesture } end
function W.key(k, extra) -- extra: a key the reader itself does not have (arrows of a keyboard)
  H.keys.left = extra or nil
  H.input { type = 'key', key = k, phase = 'down' }
  local r = H.input { type = 'key', key = k, phase = 'up' }
  H.keys.left = nil
  return r
end
function W.press(cmd) -- a button of the screen by its command; false if it is not there
  local u = H.env.require 'ui'
  for i = #u.hot, 1, -1 do local b = u.hot[i]
    if b[5] == cmd then
      local x, y = (b[1] + b[3] / 2) * u.scale + u.ox, (b[2] + b[4] / 2) * u.scale + u.oy
      x, y = x // 1 | 0, y // 1 | 0
      W.pointer('down', x, y, x, y); W.pointer('up', x, y, x, y, 'tap'); return true
    end
  end
  return false
end
function W.leave() local f = rawget(H.env, 'on_leave'); if f then f(H.ctx) end end
function W.over() return H.quit end
function W.problems() return table.concat(H.problems, '\n') end
return W
