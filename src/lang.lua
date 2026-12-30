-- Languages. Russian and English stand in the code as pairs; every other language is lang/<code>.tsv, "English<TAB>translation".
-- tools/build.py packs it into data/t_<code>.txt: 64 lines, and in a line entries "<TAB><six hex figures of the sum of the English text><translation>".
-- So a language takes only its own text from the memory, and nothing at all when it is not chosen.
local G, U = require('game'), require('ui')
local X = { list = require('langs') } -- { code, its own name, letters a font must have, file }
local bins, said, count = {}, {}, 0

function G.word(s) -- a text that is not translated stays English
  local w = said[s]
  if w then return w end
  local h = 0
  for i = 1, #s do h = (h * 31 + s:byte(i)) & 0xFFFFFF end
  local bin = bins[h % 64 + 1] or ''
  local _, at = bin:find(('\t%06x'):format(h), 1, true)
  if at then w = bin:sub(at + 1, (bin:find('\t', at + 1, true) or 0) - 1):gsub('\\n', '\n') else w = s; if G.miss then G.miss(s) end end
  if count >= 300 then said, count = {}, 0 end
  said[s], count = w, count + 1
  return w
end

local function read(ctx, file)
  local r = ctx.package:open_text(file, { max_line_bytes = 65536 })
  if not r then return end
  local t = {}
  for i = 1, 64 do t[i] = r:read_line() end
  r:close()
  return #t == 64 and t or nil
end
function X.set(ctx, code) -- not while a frame is drawn: the data is read
  local n = 2
  for i, q in ipairs(X.list) do if q[1] == code then n = i end end
  bins, said, count = {}, {}, 0
  if X.list[n][4] then bins = read(ctx, X.list[n][4]); if not bins then bins, n = {}, 2 end end
  G.lang = n
  U.speak(X.list[n][3])
  return X.list[n][1]
end
function X.name() return X.list[G.lang][2] end
function X.guess(locale) -- the language of the reader, or the nearest one there is
  locale = tostring(locale or 'ru')
  if ('uk be kk'):find(locale:sub(1, 2), 1, true) then return 'ru' end
  for _, q in ipairs(X.list) do if q[1] == locale then return q[1] end end
  for _, q in ipairs(X.list) do if q[1]:sub(1, 2) == locale:sub(1, 2) then return q[1] end end
  return 'en'
end
return X
