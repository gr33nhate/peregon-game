-- Drawing helpers on a 480 x 800 sheet scaled to the screen, and buttons: a button drawn is a button that can be pressed.
local U = { hot = {}, scale = 1, ox = 0, oy = 0 }
local ctx, g, fonts
local sample = 'Жя0' -- one sample for every text of a language: a session may open only 32 pairs of size and sample
local scale = 1
local floor = math.floor
-- The look: a dark screen, cards with two cut corners, capitals of our own (art/letters.py). Colours are named by their part:
-- 15 is what is written, 0 is what lies under it; U.light turns the whole game to black on white.
U.light = false
local function ink(c) c = c or 15; if U.light then return c end return 15 - c end
U.ink = ink
local GL, place, tall = nil, {}, 1 -- tall: how much a low screen (X4 Neo) presses the page from above; its pictures and letters stay as they are
local function alphabet(name)
  GL, place = require(name), {}
  local i = 0
  for _, c in utf8.codes(GL.order) do
    i = i + 1; place[c] = i
    if c >= 0x410 and c <= 0x42F or c >= 65 and c <= 90 then place[c + 32] = i elseif c == 0x401 then place[0x451] = i end
  end
  for a, b in pairs(GL.same) do local n, u = place[utf8.codepoint(b)], utf8.codepoint(a); place[u], place[u + 32] = n, n end
end
function U.open(c)
  ctx, fonts = c, {}
  U.own = ({ [688] = '688', [758] = '758' })[c.screen.width] or '' -- these screens have a sheet with letters of their own size
  alphabet('glyphs' .. U.own)
end
local function px(n) return floor(n * scale + .5) end
local function py(n) return floor(n * scale * tall + .5) end
local function high(n) return n <= 4 and px(n) or py(n) end -- thin lines stay thin
U.px = px
function U.begin(canvas)
  g = canvas; U.g = canvas
  local w, h = g:size()
  local k = math.min(w / 480, h / 800)
  tall = 1
  if k < 1 and k > .9 then k, tall = 1, k end
  if k ~= scale then scale, fonts = k, {} end
  U.scale, U.tall = scale, scale * tall
  U.ox, U.oy = (w - px(480)) // 2, (h - py(800)) // 2
  U.hot, U.main = {}, nil
  g:clear(ink(0))
end
-- For a reader with arrow keys and no touch: a frame stands on one of the buttons. U.focus is where it stands, so it stays in its place when a page changes.
function U.pick() -- the number of the button under the frame
  local f, best, least = U.focus, nil, nil
  if #U.hot == 0 then return end
  if not f then
    if U.main then return U.main end
    for i, b in ipairs(U.hot) do if b[5] ~= 'back' then return i end end
    return 1
  end
  for i, b in ipairs(U.hot) do
    local d = math.abs(b[1] + b[3] / 2 - f[1]) + math.abs(b[2] + b[4] / 2 - f[2])
    if not least or d < least then best, least = i, d end
  end
  return best
end
function U.step(k) -- the nearest button that way; when there is none, the next one or the one before
  local n = U.pick()
  if not n then return end
  local h = U.hot[n]
  local x, y, best, least = h[1] + h[3] / 2, h[2] + h[4] / 2, nil, nil
  for i, b in ipairs(U.hot) do if i ~= n then
    local u, v = b[1] + b[3] / 2 - x, b[2] + b[4] / 2 - y
    if k == 'left' then u, v = -u, v elseif k == 'down' then u, v = v, u elseif k == 'up' then u, v = -v, u end
    if u > 4 and math.abs(v) <= u * 3 then local d = u + math.abs(v) * 2; if not least or d < least then best, least = i, d end end
  end end
  best = best or (n - 1 + ((k == 'right' or k == 'down') and 1 or -1)) % #U.hot + 1
  h = U.hot[best]; U.focus = { h[1] + h[3] / 2, h[2] + h[4] / 2 }
end
function U.frame()
  local b = U.hot[U.pick() or 0]
  if b then local x, y, w, h = math.max(0, b[1]), math.max(0, b[2]), b[3], b[4]; w, h = math.min(480 - x, w), math.min(800 - y, h); U.box(x, y, w, h, 0, 9); U.box(x + 2, y + 2, w - 4, h - 4, 15, 5) end
end
function U.speak(s) sample, fonts = s, {} end
local function font(n)
  local f = fonts[n]
  if not f then f = ctx.fonts:size(px(n), sample); fonts[n] = f end
  return f
end
function U.poly(t, color)
  -- Native 480x800 coordinates on X4 Pro. Keep rounding fractional
  -- arrow tips, but skip scaling, offsetting and copying every vertex.
  if scale==1 and tall==1 and U.ox==0 and U.oy==0 then
    for i=1,#t do t[i]=floor(t[i]+.5) end
    g:polygon(t,{fill=true,color=ink(color)})
    return
  end
  local q = {}
  for i = 1, #t, 2 do q[i], q[i + 1] = U.ox + px(t[i]), U.oy + py(t[i + 1]) end
  g:polygon(q, { fill = true, color = ink(color) })
end
local poly = U.poly
local function cut(x, y, w, h, c, color) poly({ x + c, y, x + w, y, x + w, y + h - c, x + w - c, y + h, x, y + h, x, y + c }, color) end
function U.box(x, y, w, h, color, line, corner) -- corner: the size of the cut; such a frame is filled with the other colour
  if corner and w > 8 and h > 8 then
    local c = math.min(corner, 16, h // 3)
    cut(x, y, w, h, c, color)
    if line then cut(x + line, y + line, w - 2 * line, h - 2 * line, math.max(1, c - (line + 1) // 2), 15 - (color or 15)) end
    return
  end
  g:rect(U.ox + px(x), U.oy + py(y), px(w), high(h), { color = ink(color), fill = not line, line_width = line and math.max(1, px(line)) or nil })
end
local box = U.box
function U.shade(x, y, w, h, density, color, kind) -- a screen of dots or lines over a place
  if g.pattern then g:pattern(U.ox + px(x), U.oy + py(y), px(w), high(h), { kind = kind or 'dot', density = density, color = ink(color) }) end
end
function U.line(x, y, u, v, w, color) -- a thin strip: the reader's own lines have no width on some versions
  local n = math.sqrt((u - x) ^ 2 + (v - y) ^ 2); if n < 1 then return end
  local a, b = (y - v) / n * w / 2, (u - x) / n * w / 2
  U.poly({ floor(x + a + .5), floor(y + b + .5), floor(u + a + .5), floor(v + b + .5), floor(u - a + .5), floor(v - b + .5), floor(x - a + .5), floor(y - b + .5) }, color)
end
function U.dot(x, y, r, color) g:circle(U.ox + px(x), U.oy + py(y), px(r), { fill = true, color = ink(color) }) end
local function length(s, n, squeeze) -- of a line in our own capitals, in dots of the screen; nil when a letter is missing. n: 1 is the biggest size
  local t, w = GL[n], 0
  local size = t.size
  for _, c in utf8.codes(s) do
    if c == 32 then w = w + size // 3
    else
      local i = place[c]
      if not i then return end
      w = w + (t[i] & 255) + t.gap - (squeeze or 0)
    end
  end
  return floor((w - t.gap) * scale / GL.scale + .5)
end
local function first(n) return n >= 34 and 1 or n >= 24 and 2 or 3 end
local cell, how = { x = 0, y = 0, w = 0, h = 0 }, {} -- one table for all letters: a screen has hundreds of them
how.src = cell
local function letters(x, y, s, n, color, squeeze) -- x: dots of the screen, y: the middle, on the page
  local t, k = GL[n], scale / GL.scale
  local size = t.size
  local same = math.abs(k - 1) < .01
  local at = U.oy + py(y) - floor(size * (same and 1 or k) / 2)
  if not same then x = x / k end
  how.invert = ink(color) == 0 or nil
  local sheet=U.sheet()
  for _, c in utf8.codes(s) do
    if c == 32 then x = x + size // 3
    else
      local v = t[place[c]]
      cell.x, cell.y, cell.w, cell.h = v >> 8 & 0xFFF, v >> 20, v & 255, size
      if same then how.w, how.h = nil, nil else how.w, how.h = math.max(1, floor(cell.w * k + .5)), math.max(1, floor(size * k + .5)) end
      g:image(sheet, same and x or floor(x * k + .5), at, how)
      x = x + (v & 255) + t.gap - (squeeze or 0)
    end
  end
end
function U.width(s, n, bold)
  if bold and utf8.len(s) then local w = length(s, first(n)); if w then return math.ceil(w / scale) end end
  return floor(font(n):measure(s, { bold = bold }) / scale + .5)
end
local SIZES = { 52, 40, 34, 30, 26, 23, 20, 18 }
function U.label(x, y, w, s, n, align, color, bold) -- one line, its middle at y; smaller letters if it does not fit
  if bold and utf8.len(s) then
    for i = first(n), 3 do
      local l, room, tight = length(s, i), px(w), 0
      if not l then break end
      if l > room and i == 3 then tight = 1; l = length(s, i, 1) end
      if l <= room then return letters(U.ox + px(x) + floor(align == 'center' and (room - l) / 2 or align == 'right' and room - l or 0), y, s, i, color, tight) end
    end
  end
  local f
  n = math.max(n, SIZES[#SIZES]) -- a size below the smallest one must not leave f empty
  for _, k in ipairs(SIZES) do if k <= n then f = font(k); if f:measure(s, { bold = bold }) <= px(w) then break end end end
  local h = f.line_height + 4
  g:text_box(U.ox + px(x), U.oy + py(y) - h // 2, px(w), h, s, { font = f, color = ink(color), align = align or 'left', valign = 'middle', wrap = 'none', overflow = 'ellipsis', bold = bold })
end
local label = U.label
-- The objective often lasts dozens of steps. Cache only the last layout,
-- never the paint. The font table changes with the language or scale.
local layout={}
function U.text(x, y, w, h, s, n, align, valign, color) -- many lines; returns the height used
  local f, used
  n = math.max(n, SIZES[#SIZES])
  if layout.fonts==fonts and layout.s==s and layout.w==w and layout.h==h and layout.n==n and layout.tall==tall then
    f,used=layout.f,layout.used
  else
    for _, k in ipairs(SIZES) do
      if k <= n then
        f = font(k)
        local _, hh, fit = f:layout(s, px(w), py(h), { wrap = 'word', line_gap = px(3) })
        used = hh
        if fit >= #s then break end
      end
    end
    layout.fonts,layout.s,layout.w,layout.h,layout.n,layout.tall=fonts,s,w,h,n,tall
    layout.f,layout.used=f,used
  end
  g:text_box(U.ox + px(x), U.oy + py(y), px(w), py(h), s, { font = f, color = ink(color), align = align or 'left', valign = valign or 'top', wrap = 'word', overflow = 'ellipsis', line_gap = px(3) })
  return used and math.ceil(used / scale / tall) or 0
end
function U.zone(x, y, w, h, cmd, arg, diamond) U.hot[#U.hot + 1] = { x, y, w, h, cmd, arg, diamond } end -- diamond: only the rhombus inside counts
-- Wayfinding marks. All measurements use the same 32-dot drawing grid.
function U.sign(name,x,y,c)
  c=c or 15
  local bg=c==0 and 15 or 0
  local function stroke(a,b,u,v) U.line(x+a,y+b,x+u,y+v,3,c) end
  local function frame(a,b,w,h) box(x+a,y+b,w,h,c,3,3) end
  local function ring(a,b,r) U.dot(x+a,y+b,r,c); U.dot(x+a,y+b,r-3,bg) end
  if name=='map' then
    for j=-1,1 do stroke(j*10-5,-10,j*10-5,11);stroke(j*10-5,-10,j*10+5,-10+j*4);stroke(j*10-5,11,j*10+5,11+j*4) end
    stroke(15,-6,15,15)
  elseif name=='menu' then for j=-1,1 do box(x-13,y+j*8-2,26,4,c) end
  elseif name=='bag' or name=='pack' then
    frame(-6,-15,12,6);frame(-13,-10,26,24);frame(-9,1,18,10);stroke(-8,-5,8,-5)
  elseif name=='wait' then ring(0,0,14);stroke(0,-9,0,0);stroke(0,0,7,4)
  elseif name=='folk' or name=='hero' then
    if name=='folk' then ring(9,-6,5);stroke(9,2,15,6);stroke(15,6,15,13); x=x-5 end
    ring(0,-8,6);stroke(-10,13,-10,6);stroke(-10,6,0,1);stroke(0,1,10,6);stroke(10,6,10,13);stroke(-11,13,11,13)
  elseif name=='line' or name=='depart' then
    frame(-12,-15,24,25);box(x-7,y-10,14,8,c);U.dot(x-6,y+4,2,c);U.dot(x+6,y+4,2,c);stroke(-6,9,-12,15);stroke(6,9,12,15)
  elseif name=='rest' then
    U.dot(x,y,14,c);U.dot(x+6,y-5,12,bg);U.dot(x+9,y-7,2,c)
  elseif name=='diary' or name=='help' then
    frame(-11,-14,23,28);stroke(-5,-13,-5,13);stroke(-2,-6,7,-6);stroke(-2,0,7,0)
  elseif name=='settings' then
    for j=-1,1 do stroke(-14,9*j,14,9*j);ring(j==0 and 6 or -6,9*j,5) end
  elseif name=='title' then stroke(-14,-1,0,-13);stroke(0,-13,14,-1);stroke(-10,-3,-10,12);stroke(10,-3,10,12);stroke(-10,12,10,12)
  elseif name=='quit' then frame(-14,-13,15,26);box(x-3,y-7,7,14,bg);stroke(-6,0,15,0);stroke(7,-8,15,0);stroke(7,8,15,0)
  elseif name=='langs' then ring(0,0,14);stroke(-13,0,13,0);stroke(0,-13,0,13);stroke(0,-13,-7,0);stroke(-7,0,0,13);stroke(0,-13,7,0);stroke(7,0,0,13)
  elseif name=='light' or name=='theme' then
    ring(0,0,14);for j=-11,11 do local w=floor(math.sqrt(144-j*j));box(x,y+j,w,1,c) end
  elseif name=='use' then -- an open hand
    for j,q in ipairs{{-10,-6},{-4,-12},{2,-14},{8,-10}} do box(x+q[1]-2,y+q[2],4,14-q[2]-4,c) end
    poly({x-12,y+2,x+10,y+2,x+10,y+9,x+5,y+15,x-6,y+15,x-12,y+9},c);poly({x+8,y+8,x+15,y-2,x+18,y+1,x+10,y+12},c)
  elseif name=='act' then
    frame(-14,-11,28,19);stroke(-6,7,-6,14);stroke(-6,14,2,8);for i=-1,1 do U.dot(x+i*6,y-2,2,c) end
  elseif name=='load' then
    for i=-1,1 do local u=x+10*i; poly({u-3,y+8,u-3,y-8,u,y-14,u+3,y-8,u+3,y+8},c);box(u-3,y+10,7,3,c) end
  elseif name=='hit' then poly({x-14,y-15,x-5,y-11,x+6,y+2,x+1,y+6,x-12,y-7},c);stroke(-2,10,10,-2);stroke(4,5,14,15)
  elseif name=='fire' then ring(0,0,11);for j=-1,1,2 do stroke(0,6*j,0,16*j);stroke(6*j,0,16*j,0) end;U.dot(x,y,2,c)
  elseif name=='back' then stroke(-11,0,12,0);stroke(-11,0,-2,-9);stroke(-11,0,-2,9)
  else U.arrow(x,y,2,12,c) end
end

function U.plate(x,y,w,h,dark,off)
  box(x,y,w,h,15,not dark and (off and 1 or 2) or nil,math.min(14,h//4))
end
local signs={folk=true,pack=true,hero=true,rest=true,line=true,depart=true,settings=true,help=true,quit=true,back=true,langs=true,light=true,theme=true,map=true,bag=true,load=true,diary=true}
function U.button(x,y,w,h,s,cmd,style,arg,size) -- dark: the main one, filled
  local dark,off=style=='dark',style=='off'
  local color=dark and 0 or 15
  U.plate(x+4,y+4,w-8,h-8,dark,off)
  if s then
    local cy=y+h//2
    local has=signs[cmd] and h>=52 and w>=116 and U.width(s,20,true)<=w-66
    if has then U.sign(cmd,x+31,cy,color) end
    label(x+(has and 52 or 12),cy,w-(has and 64 or 24),s,size or 26,'center',color,true)
  end
  if off then U.shade(x+7,y+7,w-14,h-14,50,0) end
  if cmd and not off then U.zone(x,y,w,h,cmd,arg); if dark then U.main=#U.hot end end
end
function U.head(s,back)
  if back then U.sign('back',32,31);U.zone(0,0,72,64,'back') end
  label(back and 66 or 16,31,back and 300 or 448,s,30,'left',15,true)
  box(0,60,480,2);poly({0,55,back and 58 or 12,55,back and 66 or 20,62,0,62})
end
function U.bar(x,y,w,h,v,most) -- a row of blocks; a short scale has a block for every point
  most=math.max(1,most)
  local n=most<=w//8 and most or w//12
  local full=v>=most and n or v<=0 and 0 or math.max(1,math.min(n-1,floor(v*n/most+.5)))
  for i=0,n-1 do
    local a,b=x+i*(w+3)//n,x+(i+1)*(w+3)//n-3
    if i<full then box(a,y,b-a,h) else box(a,y+h-3,b-a,3) end
  end
end
function U.arrow(x, y, d, r, color) -- d as on the plan: 1 up, 2 right, 3 down, 4 left
  local a, b = ({ 0, 1, 0, -1 })[d] * r, ({ -1, 0, 1, 0 })[d] * r
  poly({ x + a, y + b, x - a * .6 - b * .85, y - b * .6 + a * .85, x - a * .25, y - b * .25, x - a * .6 + b * .85, y - b * .6 - a * .85 }, color)
end
function U.image(img, x, y, src, w, h, invert)
  if tall ~= 1 and not h then -- dot for dot: a big picture loses rows above and below, a small one stands where its middle is
    local top, much = U.oy + py(y), src.h
    if much > 100 then
      local n = math.min(much, U.oy + py(y + much) - top)
      src = { x = src.x, y = src.y + (much - n) // 2, w = src.w, h = n }
    else top = U.oy + py(y + much / 2) - much // 2 end
    return g:image(img, U.ox + px(x), top, { src = src, invert = invert })
  end
  g:image(img, U.ox + px(x), U.oy + py(y), { src = src, w = scale ~= 1 and px(w or src.w) or nil, h = scale ~= 1 and px(h or src.h) or nil, invert = invert })
end
function U.icon(x, y, src, color) U.image(U.sheet(), x, y, src, nil, nil, ink(color) == 0 or nil) end -- from the sheet of icons
function U.effect(fx,y)
  if fx=='blast' or fx=='shot' then
    -- Impacts leave the centre visible.
    for _,edge in ipairs({0,480}) do
      local dir=edge==0 and 1 or -1
      for j=1,12 do
        local v=y+8+(j-1)*32
        local x=edge+dir*((fx=='blast' and 90 or 35)+(j*43)%55)
        poly({edge,v,x,v+(211-(v-y))*.44,edge,v+23},15)
        poly({edge,v+4,x-dir*12,v+(211-(v-y))*.44,edge,v+12},0)
      end
    end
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
