-- Parts for the stations: machines and small puzzles made of talks.
local G, P = require('game'), require('place')
local Kit = {}
local OK = { t = { 'Дальше', 'Go on' } }
Kit.OK = OK
function Kit.say(t, pic, f) return { t = t, pic = pic, f = f, o = { OK } } end
function Kit.noise(n) require('raid').noise(n) end

-- levers in the right order: names, order, what happens; the progress is kept in the station's state
function Kit.able(k, n) -- a way only for those who are good at something: a test and what is missing
  return function() return G.lvl(k) >= n end, { G.SKILL[k][1] .. ': нужен уровень ' .. n, G.SKILL[k][2] .. ': level ' .. n .. ' needed' }
end
function Kit.way(k, n, text, f, to) -- such a way as an answer in a talk
  local can, why = Kit.able(k, n)
  return { t = text, c = can, why = why, f = function() G.count('ways'); G.xp(k, 3); f() end, to = to and Kit.say(to) }
end
function Kit.levers(id, names, order, text, done, wrong)
  return function(i)
    local function node(msg)
      local st = P.st
      local o = {}
      for k, n in ipairs(names) do
        o[k] = { t = n, to = function()
          local at = (st[id] or 0) + 1
          if order[at] == k then
            st[id] = at
            if at == #order then st[id] = nil; P.st.used[P.K[i]] = true; G.xp('mech', 4); return done() end
            return node { 'Щелчок. Что-то сдвинулось.', 'A click. Something has moved.' }
          end
          st[id] = nil
          return wrong and wrong() or (function() Kit.noise(99); return node { 'Искры, вой сирены, всё сбросилось. Кто-то точно это слышал.', 'Sparks, a howl of the siren, everything is reset. Someone must have heard it.' } end)()
        end }
      end
      o[#o + 1] = { t = { 'Отойти', 'Step back' } }
      return { t = msg or text, icon = 'switch', o = o }
    end
    return node()
  end
end

-- a code lock: the right answer among several
function Kit.code(text, list, right, done)
  return function(i)
    local o = {}
    for k, n in ipairs(list) do
      o[k] = { t = n, to = function()
        if k == right then P.st.open[P.K[i]] = true; G.xp('mech', 3); if done then done() end; return Kit.say { 'Замок щёлкает и сдаётся.', 'The lock clicks and gives in.' } end
        Kit.noise(6); 
        return Kit.say { 'Красная лампа. Не тот код, и замок пищит на весь коридор.', 'A red lamp. Wrong code, and the lock beeps down the whole corridor.' }
      end }
    end
    o[#o + 1] = { t = { 'Взломать', 'Break in' }, k = { 'mech', 3 }, f = function() P.st.open[P.K[i]] = true; if done then done() end end, to = Kit.say { 'Два провода накоротко. Дверь открыта.', 'Two wires shorted. The door is open.' }, no = Kit.say { 'Замок пищит. Провода не те.', 'The lock beeps. Wrong wires.' } }
    o[#o + 1] = { t = { 'Отойти', 'Step back' } }
    return { t = text, icon = 'lock', o = o }
  end
end

-- a machine that must be started: by skill or by parts
function Kit.machine(text, hard, parts, done, after)
  return function(i)
    if P.st.used[P.K[i]] then return Kit.say(after or { 'Работает ровно.', 'It runs smoothly.' }) end
    local function go() P.st.used[P.K[i]] = true; Kit.noise(8); if done then done() end end
    return { t = text, icon = 'switch', o = {
      { t = { 'Наладить на слух', 'Tune it by ear' }, k = { 'mech', hard }, f = go, to = Kit.say { 'Мотор кашляет, ещё раз, и берёт обороты.', 'The engine coughs, coughs again and picks up.' }, no = Kit.say({ 'Тишина. Пальцы в масле, время идёт.', 'Silence. Oil on your fingers, time going by.' }, nil, function() end) },
      { t = { 'Заменить детали (' .. parts .. ')', 'Replace parts (' .. parts .. ')' }, c = function() return G.has('parts', parts) end, f = function() G.take('parts', parts); G.xp('mech', 2); go() end, to = Kit.say { 'С новыми деталями он заводится сразу.', 'With new parts it starts at once.' } },
      { t = { 'Отойти', 'Step back' } } } }
  end
end
-- is it used: by the letter
function Kit.on(c) return function() return P.used(c) end end
return Kit
