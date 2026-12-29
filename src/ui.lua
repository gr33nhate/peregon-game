-- Drawing helpers on a 480 x 800 sheet scaled to the screen, and buttons: a button drawn is a button that can be pressed.
local U = { hot = {}, scale = 1, ox = 0, oy = 0 }
local ctx, g, fonts
local scale = 1
local floor = math.floor
function U.open(c) ctx, fonts = c, {} end
local function px(n) return floor(n * scale + .5) end
U.px = px
function U.begin(canvas)
  g = canvas; U.g = canvas
  local w, h = g:size()
  local k = math.min(w / 480, h / 800)
  if k ~= scale then scale, fonts = k, {} end
  U.scale = scale
  U.ox, U.oy = (w - px(480)) // 2, (h - px(800)) // 2
  U.hot = {}
  g:clear(0)
end
local function font(n) -- one sample for every text: a session may open only 32 pairs of size and sample
  local f = fonts[n]
  if not f then f = ctx.fonts:size(px(n), 'Жя0'); fonts[n] = f end
  return f
end
function U.box(x, y, w, h, color, line, radius)
  g:rect(U.ox + px(x), U.oy + px(y), px(w), px(h), { color = color or 15, fill = not line, line_width = line and math.max(1, px(line)) or nil, radius = radius and px(radius) or nil })
end
local box = U.box
function U.poly(t, color)
  local q = {}
  for i = 1, #t, 2 do q[i], q[i + 1] = U.ox + px(t[i]), U.oy + px(t[i + 1]) end
  g:polygon(q, { fill = true, color = color or 15 })
end
local poly = U.poly
function U.line(x, y, u, v, w, color) -- a thin strip: the reader's own lines have no width on some versions
  local n = math.sqrt((u - x) ^ 2 + (v - y) ^ 2); if n < 1 then return end
  local a, b = (y - v) / n * w / 2, (u - x) / n * w / 2
  U.poly({ floor(x + a + .5), floor(y + b + .5), floor(u + a + .5), floor(v + b + .5), floor(u - a + .5), floor(v - b + .5), floor(x - a + .5), floor(y - b + .5) }, color)
end
function U.dot(x, y, r, color) g:circle(U.ox + px(x), U.oy + px(y), px(r), { fill = true, color = color or 15 }) end
function U.width(s, n, bold) return floor(font(n):measure(s, { bold = bold }) / scale + .5) end
local SIZES = { 52, 40, 34, 30, 26, 23, 20, 18 }
function U.label(x, y, w, s, n, align, color, bold) -- one line, its middle at y; smaller letters if it does not fit
  local f
  for _, k in ipairs(SIZES) do if k <= n then f = font(k); if f:measure(s, { bold = bold }) <= px(w) then break end end end
  local h = f.line_height + 4
  g:text_box(U.ox + px(x), U.oy + px(y) - h // 2, px(w), h, s, { font = f, color = color or 15, align = align or 'left', valign = 'middle', wrap = 'none', overflow = 'ellipsis', bold = bold })
end
local label = U.label
function U.text(x, y, w, h, s, n, align, valign, color) -- many lines; returns the height used
  local f, used
  for _, k in ipairs(SIZES) do
    if k <= n then
      f = font(k)
      local _, hh, fit = f:layout(s, px(w), px(h), { wrap = 'word', line_gap = px(3) })
      used = hh
      if fit >= #s then break end
    end
  end
  g:text_box(U.ox + px(x), U.oy + px(y), px(w), px(h), s, { font = f, color = color or 15, align = align or 'left', valign = valign or 'top', wrap = 'word', overflow = 'ellipsis', line_gap = px(3) })
  return used and floor(used / scale) or 0
end
function U.zone(x, y, w, h, cmd, arg, diamond) U.hot[#U.hot + 1] = { x, y, w, h, cmd, arg, diamond } end -- diamond: only the rhombus inside counts
-- style: nil a frame, 'dark' the main one, 'off' cannot be pressed
function U.button(x, y, w, h, s, cmd, style, arg, size)
  local dark = style == 'dark'
  box(x + 4, y + 4, w - 8, h - 8, 15, not dark and (style == 'off' and 1 or 3) or nil, 10)
  if s then label(x + 10, y + h / 2, w - 20, s, size or 26, 'center', dark and 0 or 15, style ~= 'off') end
  if cmd and style ~= 'off' then U.zone(x, y, w, h, cmd, arg) end
end
function U.head(s, back) -- the title of a screen and the way back
  label(16, 32, back and 340 or 448, s, 30, 'left', 15, true)
  if back then U.button(360, 2, 120, 60, back, 'back') end
  box(0, 64, 480, 2)
end
function U.bar(x, y, w, h, v, most) -- a gauge
  box(x, y, w, h, 15, 2, 4)
  local k = floor((w - 6) * math.max(0, math.min(v, most)) / most)
  if k > 0 then box(x + 3, y + 3, k, h - 6) end
end
function U.arrow(x, y, d, r, color) -- d as on the plan: 1 up, 2 right, 3 down, 4 left
  local a, b = ({ 0, 1, 0, -1 })[d] * r, ({ -1, 0, 1, 0 })[d] * r
  poly({ x + a, y + b, x - a * .6 - b * .85, y - b * .6 + a * .85, x - a * .25, y - b * .25, x - a * .6 + b * .85, y - b * .6 - a * .85 }, color)
end
function U.turn(x, y, s) -- a bent arrow: s is -1 to the left, 1 to the right
  poly({ x - s * 24, y + 24, x - s * 24, y - 12, x + s * 4, y - 12, x + s * 4, y - 28, x + s * 30, y - 5, x + s * 4, y + 18, x + s * 4, y + 2, x - s * 10, y + 2, x - s * 10, y + 24 })
end
function U.image(img, x, y, src, w, h)
  g:image(img, U.ox + px(x), U.oy + px(y), { src = src, w = scale ~= 1 and px(w or src.w) or nil, h = scale ~= 1 and px(h or src.h) or nil })
end
local function burst(x, y, r, n, color)
  local q = {}
  for i = 0, n * 2 - 1 do
    local a, e = i * math.pi / n + .2, i % 2 == 0 and r * (i % 4 == 0 and 1 or .78) or r * .42
    q[#q + 1] = x + math.cos(a) * e; q[#q + 1] = y + math.sin(a) * e
  end
  poly(q, color)
end
local MUZZLE = { pistol = { 286, 250, 70 }, double = { 260, 240, 150 }, pump = { 266, 236, 132 }, rifle = { 255, 240, 110 } }
function U.effect(fx, y) -- what flashes over the view for a moment
  local m = MUZZLE[fx]
  if m then burst(m[1], y + m[2], m[3], 13, 15); burst(m[1], y + m[2], m[3] * .9, 13, 0); burst(m[1], y + m[2], m[3] * .42, 9, 15); burst(m[1], y + m[2], m[3] * .34, 9, 0)
  elseif fx == 'knife' then poly({ 60, y + 96, 250, y + 130, 404, y + 296, 236, y + 176 }); poly({ 78, y + 104, 248, y + 138, 388, y + 284, 238, y + 168 }, 0)
  elseif fx == 'shot' then burst(240, y + 208, 196, 9, 15); burst(240, y + 208, 180, 9, 0); burst(240, y + 208, 52, 7, 15)
  elseif fx == 'blast' then burst(240, y + 220, 230, 15, 15); burst(240, y + 220, 200, 15, 0); burst(240, y + 220, 120, 11, 15); burst(240, y + 220, 90, 11, 0)
  elseif fx == 'rats' then
    for i = 0, 2 do for j = 0, 1 do
      local x, v = 90 + i * 130 + j * 40, y + 190 + j * 90 - i * 24
      poly({ x - 6, v - 8, x + 28, v - 8, x + 11, v + 64 }); poly({ x, v - 3, x + 22, v - 3, x + 11, v + 50 }, 0); poly({ x + 30, v - 8, x + 64, v - 8, x + 47, v + 64 }); poly({ x + 36, v - 3, x + 58, v - 3, x + 47, v + 50 }, 0)
    end end
  elseif fx == 'claws' then
    for i = 0, 3 do
      local x = 96 + i * 84
      poly({ x - 16, y + 40 + i * 14, x + 34, y + 30 + i * 14, x + 76, y + 372, x + 50, y + 300 }, 0); poly({ x - 6, y + 52 + i * 14, x + 25, y + 44 + i * 14, x + 68, y + 344, x + 50, y + 280 })
    end
  end
end
return U
