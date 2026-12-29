-- Depot 17: screens and input. The rules are in rules.lua, the pictures in frames.lua, the texts in words.lua.
local W, R, F, T = require('world'), require('rules'), require('frames'), require('words')
local ctx, g, p, screen, notice, fx, fx_timer, page
local scale, ox, oy = 1, 0, 0
local VIEW_Y, FOCAL, BACK = 64, 246, .25

-- ---- drawing helpers: a 480x800 sheet scaled to the screen ----
local function px(n) return math.floor(n * scale + .5) end
local fonts
local function font(n) -- one sample for all texts: the session may open only 32 pairs of size and sample
  local f = fonts[n]
  if not f then f = ctx.fonts:size(px(n), 'Жя0'); fonts[n] = f end
  return f
end
local function box(x, y, w, h, color, line, radius)
  g:rect(ox + px(x), oy + px(y), px(w), px(h), { color = color or 15, fill = not line, line_width = line and px(line) or nil, radius = radius and px(radius) or nil })
end
local function poly(t, color)
  local q = {}
  for i = 1, #t, 2 do q[i], q[i + 1] = ox + px(t[i]), oy + px(t[i + 1]) end
  g:polygon(q, { fill = true, color = color or 15 })
end
local SIZES = { 52, 40, 30, 26, 23, 20 }
local function label(x, y, w, s, n, color, align, bold)
  local f
  for _, k in ipairs(SIZES) do if k <= n then f = font(k); if f:measure(s, { bold = bold }) <= px(w) then break end end end
  local h = f.line_height + 4
  g:text_box(ox + px(x), oy + px(y) - h // 2, px(w), h, s, { font = f, color = color or 15, align = align or 'center', valign = 'middle', wrap = 'none', overflow = 'ellipsis', bold = bold })
end
local function text(x, y, w, h, s, n, align, valign, color)
  local f
  for _, k in ipairs(SIZES) do
    if k <= n then
      f = font(k)
      local _, _, fit = f:layout(s, px(w), px(h), { wrap = 'word', line_gap = px(3) })
      if fit >= #s then break end
    end
  end
  g:text_box(ox + px(x), oy + px(y), px(w), px(h), s, { font = f, color = color or 15, align = align or 'left', valign = valign or 'top', wrap = 'word', overflow = 'ellipsis', line_gap = px(3) })
end
local function button(b, s, dark)
  box(b[1] + 4, b[2] + 4, b[3] - 8, b[4] - 8, 15, not dark and 3 or nil, 10)
  if s then label(b[1] + 10, b[2] + b[4] / 2, b[3] - 20, s, 26, dark and 0 or 15, 'center', true) end
end
local function arrow(x, y, d, r, color) -- d as on the map: 1 up, 2 right, 3 down, 4 left
  local a, b = W.DX[d] * r, W.DY[d] * r
  poly({ x + a, y + b, x - a * .6 - b * .85, y - b * .6 + a * .85, x - a * .25, y - b * .25, x - a * .6 + b * .85, y - b * .6 - a * .85 }, color)
end
local function turn(x, y, s) -- a bent arrow: s is -1 to the left, 1 to the right
  poly({ x - s * 24, y + 24, x - s * 24, y - 12, x + s * 4, y - 12, x + s * 4, y - 28, x + s * 30, y - 5, x + s * 4, y + 18, x + s * 4, y + 2, x - s * 10, y + 2, x - s * 10, y + 24 })
end

-- ---- buttons: { x, y, w, h, command } ----
local PLAY = {
  { 344, 0, 136, 64, 'lamp' }, { 0, 592, 112, 104, 'left' }, { 112, 592, 112, 104, 'up' }, { 224, 592, 112, 104, 'right' },
  { 0, 696, 112, 104, 'map' }, { 112, 696, 112, 104, 'down' }, { 224, 696, 112, 104, 'notes' }, { 336, 592, 144, 104, 'act' }, { 336, 696, 144, 104, 'arms' },
  { 0, VIEW_Y, 130, 416, 'left', true }, { 130, VIEW_Y, 220, 416, 'up', true }, { 350, VIEW_Y, 130, 416, 'right', true },
}
local MAP = { { 0, 620, 480, 90, 'back' }, { 0, 710, 240, 90, 'ask' }, { 240, 710, 240, 90, 'title' } }
local TITLE = { { 20, 610, 440, 84, 'go' }, { 20, 702, 216, 80, 'new' }, { 244, 702, 216, 80, 'help' } }
local ASK = { { 20, 420, 440, 88, 'new' }, { 20, 520, 440, 88, 'back' } }
local END = { { 20, 610, 440, 84, 'new' }, { 20, 702, 440, 80, 'title' } }
local ARMS = { { 0, 710, 240, 90, 'load' }, { 240, 710, 240, 90, 'back' } }
for i = 1, 5 do ARMS[i + 2] = { 8, 64 + (i - 1) * 114, 464, 108, i } end
local ONE = { { 0, 710, 480, 90, 'back' } }
local NOTES = { { 0, 710, 160, 90, 'prev' }, { 160, 710, 160, 90, 'back' }, { 320, 710, 160, 90, 'next' } }
local function buttons()
  if screen == 'play' then return PLAY elseif screen == 'map' then return MAP elseif screen == 'title' then return TITLE
  elseif screen == 'ask' then return ASK elseif screen == 'dead' or screen == 'done' then return END
  elseif screen == 'notes' or screen == 'help' then return NOTES elseif screen == 'arms' then return ARMS end
  return ONE
end
local function hit(x, y)
  for _, b in ipairs(buttons()) do if x >= b[1] and x < b[1] + b[3] and y >= b[2] and y < b[2] + b[4] then return b end end
end

-- ---- the view ----
local function clear_line(tx, ty) -- nothing between the player's eye and a point of the map
  local x, y = p.x + .5 - W.DX[p.d] * BACK, p.y + .5 - W.DY[p.d] * BACK
  local dx, dy = tx - x, ty - y
  local n = math.max(1, math.ceil(math.max(math.abs(dx), math.abs(dy)) * 8))
  for i = 1, n - 1 do
    if R.solid(p, math.floor(x + dx * i / n), math.floor(y + dy * i / n)) then return false end
  end
  return true
end
local function place(wx, wy) -- a map cell as seen by the player: steps ahead, steps to the right
  local dx, dy = W.DX[p.d], W.DY[p.d]
  local a, b = wx - p.x, wy - p.y
  return a * dx + b * dy, b * dx - a * dy
end
local function stand_in(name, f, s) -- where a cut-out picture goes, in bytes of 8 dots: only the part not hidden by a corner
  local w, _, left = F.size(name)
  local z = f + BACK
  left = left + math.floor(FOCAL * s / z / 8 + .5)
  local cx, cy = p.x + .5 + W.DX[p.d] * f, p.y + .5 + W.DY[p.d] * f
  local a, b
  for i = math.max(0, -left), math.min(w, F.W // 8 - left) - 1 do
    local q = ((left + i) * 8 + 4 - F.W // 2) * z / FOCAL
    if clear_line(cx - W.DY[p.d] * q, cy + W.DX[p.d] * q) then a = a or i; b = i + 1 elseif a then break end
  end
  return a and { name, left, a, b }
end
local eyes = {} -- of the enemies in the dark: { ahead, right, height, distance between them }; the blind one has none
local EYES = { dog = { -.03, 15 }, rats = { -.27, 9 }, guard = { .2, 12 } }
local function show_view()
  local list, pics, lit = {}, {}, R.lit(p)
  eyes = {}
  for _, it in ipairs(W.items) do
    if not p.got[it.id] and lit then
      local f, s = place(it.x, it.y)
      if f >= 1 and f <= 5 and math.abs(s) <= f then list[#list + 1] = { f, s, it.pic .. f } end
    end
  end
  for _, d in ipairs(p.foes) do
    if d.hp > 0 then
      local f, s = place(d.x, d.y)
      if f >= 1 and f <= 5 and math.abs(s) <= f then
        if lit or f == 1 and s == 0 then list[#list + 1] = { f, s, d.k .. f .. (d.aim and '_a' or d.k ~= 'guard' and f == 1 and s == 0 and d.alert > 0 and '_b' or '') }
        elseif EYES[d.k] and clear_line(d.x + .5, d.y + .5) then eyes[#eyes + 1] = { f, s, EYES[d.k][1], EYES[d.k][2] } end
      end
    end
  end
  table.sort(list, function(a, b) return a[1] > b[1] end) -- the far ones first
  for _, e in ipairs(list) do pics[#pics + 1] = stand_in(e[3], e[1], e[2]) or nil end
  pics[#pics + 1] = F.hand(R.GUNS[p.w].id)
  F.show(p, pics)
end
local function draw_eyes()
  for _, e in ipairs(eyes) do
    local z = e[1] + BACK
    local x, y, r = 240 + FOCAL * e[2] / z, VIEW_Y + 208 - FOCAL * e[3] / z, math.max(2, e[4] * .6 // e[1])
    for k = -1, 1, 2 do g:circle(ox + px(x + k * e[4] / z), oy + px(y), px(r), { fill = true, color = 0 }) end
  end
end
local function burst(x, y, r, n, color)
  local q = {}
  for i = 0, n * 2 - 1 do
    local a, e = i * math.pi / n + .2, i % 2 == 0 and r * (i % 4 == 0 and 1 or .78) or r * .42
    q[#q + 1] = x + math.cos(a) * e; q[#q + 1] = y + math.sin(a) * e
  end
  poly(q, color)
end
local MUZZLE = { [2] = { 286, 258, 84 }, [3] = { 270, 230, 170 }, [4] = { 274, 228, 150 }, [5] = { 266, 230, 122 } }
local function effect()
  if type(fx) == 'number' then -- the shot of this weapon
    local m = MUZZLE[fx]
    local x, y, r = m[1], VIEW_Y + m[2], m[3]
    burst(x, y, r, 13, 15); burst(x, y, r * .9, 13, 0); burst(x, y, r * .42, 9, 15); burst(x, y, r * .34, 9, 0)
  elseif fx == 'slash' then -- the way of the blade
    poly({ 60, VIEW_Y + 96, 250, VIEW_Y + 130, 404, VIEW_Y + 296, 236, VIEW_Y + 176 }); poly({ 78, VIEW_Y + 104, 248, VIEW_Y + 138, 388, VIEW_Y + 284, 238, VIEW_Y + 168 }, 0)
  elseif fx == 'shot' then -- a bullet: rays from the middle
    burst(240, VIEW_Y + 208, 196, 9, 15); burst(240, VIEW_Y + 208, 180, 9, 0); burst(240, VIEW_Y + 208, 52, 7, 15)
  elseif fx == 'rats' then -- small teeth
    for i = 0, 2 do for j = 0, 1 do
      local x, y = 90 + i * 130 + j * 40, VIEW_Y + 190 + j * 90 - i * 24
      poly({ x - 6, y - 8, x + 28, y - 8, x + 11, y + 64 }); poly({ x, y - 3, x + 22, y - 3, x + 11, y + 50 }, 0); poly({ x + 30, y - 8, x + 64, y - 8, x + 47, y + 64 }); poly({ x + 36, y - 3, x + 58, y - 3, x + 47, y + 50 }, 0)
    end end
  elseif fx == 'claws' then -- marks of claws over the whole picture
    for i = 0, 3 do
      local x = 96 + i * 84
      poly({ x - 16, VIEW_Y + 40 + i * 14, x + 34, VIEW_Y + 30 + i * 14, x + 76, VIEW_Y + 372, x + 50, VIEW_Y + 300 }, 0)
      poly({ x - 6, VIEW_Y + 52 + i * 14, x + 25, VIEW_Y + 44 + i * 14, x + 68, VIEW_Y + 344, x + 50, VIEW_Y + 280 })
    end
  end
end
local function picture(y)
  local o = scale ~= 1 and { w = px(F.W), h = px(F.H) } or nil
  g:image(F.layer(), ox, oy + px(y), o)
end
local function g_arms(i, x, y)
  g:image(F.arms(), ox + px(x), oy + px(y), { src = { x = 0, y = 64 * (i - 1), w = 256, h = 64 }, w = scale ~= 1 and px(256) or nil, h = scale ~= 1 and px(64) or nil })
end
local function message()
  if notice then return notice end
  local d, n = R.aim(p)
  if d then return T.foe[d.k] .. (d.aim and ' целится! Уйди с линии' or n == 1 and ' вплотную! Здоровье ' .. d.hp .. ' из ' .. R.FOES[d.k].hp or ' в ' .. n .. ' шагах. Здоровье ' .. d.hp .. ' из ' .. R.FOES[d.k].hp) end
  for _, e in ipairs(p.foes) do
    if e.hp > 0 then
      local far = math.abs(e.x - p.x) + math.abs(e.y - p.y)
      if far == 1 and not R.solid(p, e.x, e.y) then return T.foe[e.k] .. ' рядом! Повернись' end
      if e.k == 'listener' and far <= 3 and not R.lit(p) and e.alert > 0 then return 'Совсем близко кто-то дышит' end
    end
  end
  local a = R.action(p)
  if a == 'power' then return 'Главный щит. Все рычаги опущены' elseif a == 'phone' and not p.call then return 'Ворота Г-17. На них телефон поста' end
  return T.goal[p.call and 3 or p.power and 2 or 1]
end
local function draw_play()
  label(16, 32, 316, T.area[W.area(p.x, p.y)], 30, 15, 'left', true)
  button(PLAY[1], p.power and 'Свет' or p.lamp and 'Фонарь' or 'Темно', p.power or p.lamp)
  picture(VIEW_Y)
  draw_eyes(); effect()
  box(0, VIEW_Y, 480, 3); box(0, VIEW_Y + 413, 480, 3)
  box(12, VIEW_Y + 14, 44, 44, 0, nil, 8); box(12, VIEW_Y + 14, 44, 44, 15, 3, 8); label(14, VIEW_Y + 36, 40, ({ 'С', 'В', 'Ю', 'З' })[p.d], 26, 15, 'center', true)
  text(12, 484, 456, 62, message(), 23, 'center', 'middle')
  label(12, 568, 100, 'Здоровье', 20, 15, 'left')
  for i = 1, R.HP do box(112 + (i - 1) * 25, 556, 21, 24, 15, i > p.hp and 2 or nil, 4) end
  label(330, 568, 138, 'Ход ' .. p.n, 23, 15, 'right')
  for i = 2, 7 do button(PLAY[i]) end
  turn(56, 646, -1); arrow(168, 644, 1, 27); turn(280, 646, 1); arrow(168, 748, 3, 27)
  label(8, 748, 96, 'Схема', 23, 15, 'center', true); label(232, 748, 96, 'Записи', 23, 15, 'center', true)
  button(PLAY[8], T.act[R.action(p)], true)
  button(PLAY[9])
  local ammo = R.GUNS[p.w].ammo
  label(344, 722, 128, T.guns[p.w], 23, 15, 'center', true)
  if ammo then label(344, 750, 128, p.mag[p.w] .. ' из ' .. R.GUNS[p.w].mag, 23); label(344, 775, 128, 'запас ' .. p.box[ammo], 20) else label(344, 760, 128, 'сменить', 20) end
end
local function draw_arms()
  label(20, 34, 440, 'Оружие', 30, 15, 'center', true)
  for i, g in ipairs(R.GUNS) do
    local y = ARMS[i + 2][2]
    box(8, y, 464, 108, 15, i == p.w and 6 or 2, 10)
    if p.own[i] then
      g_arms(i, 204, y + 9)
      label(22, y + 26, 180, T.guns[i], 26, 15, 'left', true)
      label(22, y + 56, 180, g.ammo and p.mag[i] .. ' из ' .. g.mag .. ', запас ' .. p.box[g.ammo] or 'без патронов', 20, 15, 'left')
      label(22, y + 88, 436, T.about[i], 20, 15, 'left')
    else label(22, y + 54, 436, 'Ещё не найдено', 23, 15, 'center') end
  end
  label(20, 672, 440, 'Смена бесплатна, зарядка тратит ход', 20)
  button(ARMS[1], 'Зарядить', R.can_load(p)); button(ARMS[2], 'К игре', not R.can_load(p))
end
local function draw_map()
  label(20, 38, 440, 'Схема депо', 30, 15, 'center', true)
  box(9, 70, 462, 342, 15, 2, 4)
  for y = 0, W.h - 1 do for x = 0, W.w - 1 do
    local v = p.seen[W.key(x, y)]
    if v > 0 then
      local a, b, c = 15 + 30 * x, 76 + 30 * y, W.cell(x, y)
      if c == '#' then box(a, b, 30, 30)
      elseif p.x == x and p.y == y then arrow(a + 15, b + 15, p.d, 14)
      elseif c == 'D' then box(a + 3, b + (R.solid(p, x, y) and 11 or 3), 24, R.solid(p, x, y) and 8 or 4)
      elseif c == 'G' then box(a, b, 30, 30, 15, 3); label(a, b + 15, 30, 'Г', 20)
      elseif x == W.start.x and y == W.start.y then label(a, b + 15, 30, 'Р', 23, 15, 'center', true)
      elseif x == W.board.x and y == W.board.y then label(a, b + 15, 30, 'Щ', 23, 15, 'center', true)
      elseif v == 2 then box(a + 12, b + 12, 6, 6) end
      for _, it in ipairs(W.items) do if it.x == x and it.y == y and p.got[it.id] == nil and it.kind == 'medkit' and v == 2 then box(a + 11, b + 4, 8, 22); box(a + 4, b + 11, 22, 8) end end
    end
  end end
  label(20, 430, 440, 'Р Речная    Щ щит    Г ворота', 23)
  text(20, 460, 440, 66, T.goal[p.call and 3 or p.power and 2 or 1], 23, 'center', 'middle')
  label(20, 566, 440, 'Север вверху.  Ход ' .. p.n .. '.  Записей ' .. #p.notes .. ' из 3', 20)
  button(MAP[1], 'К игре', true); button(MAP[2], 'Начать заново'); button(MAP[3], 'В меню')
end
local function paper(title, body)
  box(16, 24, 448, 670, 15, 3, 6); box(24, 32, 432, 654, 15, 1, 4)
  label(40, 74, 400, title, 30, 15, 'center', true); box(60, 104, 360, 2)
  text(44, 130, 392, 540, body, 26)
end
local function sheets() -- the pages of the notes screen: what was found, then the help
  local t = {}
  for _, n in ipairs(p.notes) do t[#t + 1] = T.notes[n] end
  for _, h in ipairs(T.help) do t[#t + 1] = h end
  return t
end
local function active() return p.n > 0 and p.hp > 0 and not p.done end
local function draw_title()
  picture(0)
  box(0, 413, 480, 3)
  text(24, 432, 432, 160, T.intro, 23, 'center', 'middle')
  button(TITLE[1], active() and 'Продолжить' or 'Начать вылазку', true)
  button(TITLE[2], active() and 'Заново' or 'Выход'); button(TITLE[3], 'Как играть')
end
local function draw_end()
  local won = screen == 'done'
  label(20, 70, 440, won and 'Конец демо' or 'Вылазка окончена', 40, 15, 'center', true)
  text(30, 120, 420, 120, won and T.finish or T.dead, 23, 'center', 'middle')
  box(60, 262, 360, 2)
  if won then label(20, 300, 440, R.rank(p), 30, 15, 'center', true) end
  local best = ctx.state.best
  local rows = { { 'Ходов', p.n }, { 'Здоровье', p.hp .. ' из ' .. R.HP }, { 'Пропущено ударов', p.bites }, { 'Убито врагов', p.kills }, { 'Записей', #p.notes .. ' из 3' } }
  if best then rows[#rows + 1] = { 'Рекорд', best .. ' ходов' } end
  for i, r in ipairs(rows) do local y = 316 + i * 40; label(60, y, 230, r[1], 26, 15, 'left'); label(290, y, 130, tostring(r[2]), 26, 15, 'right', true) end
  button(END[1], 'Ещё раз', true); button(END[2], 'В меню')
end

-- ---- control ----
local function stop_fx() fx = nil; if fx_timer then fx_timer:cancel(); fx_timer = nil end end
local function start_fx(name)
  stop_fx()
  fx = name
  ctx:defer_full_refresh(2500) -- no black flash in the middle of a hit
  fx_timer = ctx:after(700, function(c) fx, fx_timer = nil, nil; c:invalidate() end)
end
local function likely() -- the views the next command may need
  local t = {}
  local function at(x, y, d) t[#t + 1] = { x = x, y = y, d = d, lamp = p.lamp, power = p.power, door_a = p.door_a, door_b = p.door_b } end
  local x, y = R.ahead(p, 1)
  if not R.solid(p, x, y) then at(x, y, p.d) end
  at(p.x, p.y, p.d % 4 + 1); at(p.x, p.y, (p.d + 2) % 4 + 1)
  if R.solid(p, x, y) and W.cell(x, y) == 'D' then at(p.x, p.y, p.d); t[#t]['door_' .. R.door(x, y).id] = true end
  return t
end
local function go(s)
  if screen ~= s then F.stop() end
  if s == 'arms' then F.arms() end
  screen = s
  if s == 'play' then show_view(); F.ahead(likely()) elseif s == 'title' then F.cover() end
end
local function new_run()
  p = R.new()
  ctx.state.run = p
  notice = nil
  ctx:save_state()
  go('play')
end
local function describe(ev)
  if ev.blocked then return T.blocked[ev.blocked] end
  local t = {}
  if ev.kill then t[1] = T.killed[ev.kill]
  elseif ev.foe then t[1] = (ev.push and 'Отброшен! ' or 'Попал! ') .. T.foe[ev.foe] .. ': урон ' .. ev.dmg
  elseif ev.item then
    local it = ev.item
    t[1] = it.kind == 'gun' and 'Найдено оружие: ' .. T.guns[it.g] or it.kind == 'ammo' and 'Патроны ' .. T.ammo[it.a] .. ': +' .. it.n or it.kind == 'medkit' and T.medkit or nil
  elseif ev.act ~= 'examine' and ev.act and T.done[ev.act] then t[1] = T.done[ev.act] end
  if ev.bite then t[#t + 1] = T.hurt[ev.bite] .. ': здоровье -' .. ev.loss
  elseif ev.aim then t[#t + 1] = 'Постовой целится! Уйди с линии'
  elseif ev.noticed then t[#t + 1] = T.noticed[ev.noticed]
  elseif ev.door then t[#t + 1] = 'Где-то скрипнула дверь' end
  if t[1] then return table.concat(t, '. ') end
  if ev.full then return 'Здесь аптечка. Пока она не нужна' end
  if ev.act == 'examine' then return T.look[W.area(p.x, p.y)] end
end
local function play(k)
  if k == 'lamp' and p.power then notice = T.lamp_off; return end
  local ev = R.play(p, k)
  notice = describe(ev)
  if ev.bite then start_fx(ev.shot and 'shot' or ev.bite == 'rats' and 'rats' or 'claws') elseif ev.gun then start_fx(ev.gun) elseif ev.act == 'hit' and p.w == 1 then start_fx('slash') end
  if ev.dead then ctx:save_state(); stop_fx(); go('dead'); return end
  if ev.done then
    local best = ctx.state.best
    if not best or p.n < best then ctx.state.best = p.n end
    ctx:save_state(); stop_fx(); go('done'); return
  end
  if ev.turn or ev.lamp then show_view(); F.ahead(likely()) end
  if ev.item or ev.act == 'power' or ev.act == 'phone' then
    if not ctx:save_state() then notice = 'Не удалось сохранить игру' end
  end
  if ev.item and ev.item.kind == 'note' then page = #p.notes; go('notes') elseif ev.act == 'phone' then go('radio') end
end
local function command(k)
  if screen == 'play' then
    if k == 'map' then go('map') elseif k == 'arms' then go('arms') elseif k == 'notes' then page = 1; go('notes') elseif k == 'back' then go('title') else play(k) end
  elseif screen == 'title' then
    if k == 'go' or k == 'ok' then if active() then go('play') else new_run() end
    elseif k == 'new' then if active() then go('ask') else ctx:quit() end
    elseif k == 'help' then page = 1; go('help') end
  elseif screen == 'ask' then
    if k == 'new' then new_run() elseif k == 'back' then go('title') end
  elseif screen == 'dead' or screen == 'done' then
    if k == 'new' or k == 'ok' then new_run() elseif k == 'title' or k == 'back' then go('title') end
  elseif screen == 'map' then
    if k == 'ask' then go('ask') elseif k == 'title' then go('title') elseif k == 'back' or k == 'ok' then go('play') end
  elseif screen == 'notes' then
    local n = #sheets()
    if k == 'prev' or k == 'left' or k == 'up' then page = (page + n - 2) % n + 1
    elseif k == 'next' or k == 'right' or k == 'down' then page = page % n + 1
    else go('play') end
  elseif screen == 'arms' then
    if k == 'load' then screen = 'play'; play('load')
    elseif type(k) == 'number' then if p.own[k] then notice = nil; R.play(p, k); go('play') end
    else go('play') end
  elseif screen == 'help' then
    if k == 'prev' or k == 'next' or k == 'left' or k == 'right' or k == 'up' or k == 'down' then page = page % #T.help + 1 else go('title') end
  else go('play') end
end

function on_load(c)
  ctx, fonts = c, {}
  F.open(c)
  if not R.valid(c.state.run) then c.state.run = R.new(); c.state.best = nil end -- first start, or a save of an older build with other rules
  p = c.state.run
  go('title')
end
function on_draw(c, canvas)
  g = canvas
  local w, h = g:size()
  local k = math.min(w / 480, h / 800)
  if k ~= scale then scale, fonts = k, {} end
  ox, oy = (w - px(480)) // 2, (h - px(800)) // 2
  g:clear(0)
  if screen == 'play' then draw_play() elseif screen == 'map' then draw_map() elseif screen == 'title' then draw_title()
  elseif screen == 'dead' or screen == 'done' then draw_end()
  elseif screen == 'ask' then
    text(30, 240, 420, 130, 'Начать заново? Текущая вылазка пропадёт.', 30, 'center', 'middle')
    button(ASK[1], 'Начать заново', true); button(ASK[2], 'Отмена')
  elseif screen == 'notes' then
    local t = sheets()
    paper(t[page][1], t[page][2]); label(140, 672, 200, page .. ' из ' .. #t, 20)
    button(NOTES[1], 'Назад'); button(NOTES[2], 'К игре', true); button(NOTES[3], 'Дальше')
  elseif screen == 'help' then
    paper(T.help[page][1], T.help[page][2]); label(140, 672, 200, page .. ' из ' .. #T.help, 20)
    button(NOTES[1], 'Назад'); button(NOTES[2], 'В меню', true); button(NOTES[3], 'Дальше')
  elseif screen == 'arms' then draw_arms()
  else paper(T.radio[1], T.radio[2]); button(ONE[1], 'Положить трубку', true) end
end

local SWIPES = { swipe_up = 'up', swipe_down = 'down', swipe_left = 'left', swipe_right = 'right' }
function on_input(c, ev)
  if ev.phase ~= 'up' then return true end
  local k
  if ev.type == 'pointer' then
    local x, y = (ev.x - ox) / scale, (ev.y - oy) / scale
    local a, b = hit(((ev.down_x or ev.x) - ox) / scale, ((ev.down_y or ev.y) - oy) / scale), hit(x, y)
    if screen == 'play' and SWIPES[ev.gesture] and a and a[6] then k = SWIPES[ev.gesture]
    elseif a and b and a[5] == b[5] then k = a[5] end -- a tap, a quick second tap or a long press
  elseif ev.type == 'key' then
    k = ev.key
    if k == 'back' and screen == 'title' then return false end
    if screen == 'play' then
      if k == 'ok' then k = 'act'
      elseif not c.input.keys.left then k = k == 'up' and 'left' or k == 'down' and 'right' or k end -- the side keys of X4 Pro turn
    elseif screen == 'ask' and k == 'ok' then k = 'new' end
  end
  if not k then return true end
  stop_fx()
  command(k)
  c:invalidate()
  return true
end
