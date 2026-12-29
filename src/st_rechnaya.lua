local G, P, Kit = require('game'), require('place'), require('kit')
local B = require('base')
local say = Kit.say
local function valves()
  if P.used('U') and P.used('W') and not P.st.dry then P.st.dry = true; G.xp('mech', 3); G.say { 'Гул стихает. Вода уходит от насосной', 'The roar dies down. The water leaves the pump room' } end
end
local function valve(first, other) return function(i)
  if P.st.used[P.K[i]] then return say { 'Вентиль закрыт до упора.', 'The valve is shut tight.' } end
  if not first and not P.used(other) then Kit.noise(10); return say { 'Ты крутишь, а давление крутит обратно. Сначала надо закрыть южный.', 'You turn it and the pressure turns it back. The southern one must be shut first.' } end
  P.st.used[P.K[i]] = true; Kit.noise(6); valves()
  return say(first and { 'Южный вентиль закрыт. Вода в стоке успокаивается.', 'The southern valve is shut. The water in the drain calms down.' } or { 'Северный вентиль закрыт. Стрелка манометра падает.', 'The northern valve is shut. The gauge needle falls.' })
end end
return {
  name = { 'Речная', 'Rechnaya' }, walls = { 'tile', 'conc', 'metal' }, ceil = 'vault', start = 'A',
  about = { 'Половина станции под водой. Из насосной кто-то стучит по трубе.', 'Half the station is under water. Someone is knocking on a pipe in the pump room.' },
  goal = function() return G.is('anna') and { 'Ворота на Узловую открыты. Они на востоке', 'The gate to Uzlovaya is open, in the east' } or P.st.dry and { 'Вода ушла. Открой насосную', 'The water is gone. Open the pump room' } or { 'Кто-то стучит из насосной. Спусти воду: два вентиля', 'Someone knocks in the pump room. Drain the water: two valves' } end,
  rooms = { { 'Затопленная платформа', 'Flooded platform' }, { 'Решётчатый мост', 'Grated bridge' }, { 'Гардероб', 'Cloakroom' }, { 'Щитовая', 'Switchroom' }, { 'Отстойник', 'Settling tank' }, { 'Северный узел', 'North junction' }, { 'Южный сток', 'South drain' }, { 'Насосная', 'Pump room' }, { 'Склад насосов', 'Pump store' }, { 'Каптёрка', 'Store closet' } },
  plan = [[
###s##########################
#,,,,,,#,,,,,,#~~~~~~~~~#,,,,#
k,,3,,,+,,,4,,+~~~5~~~~~+,,6,U
k,,,,,c#,Y,c,,#~~~~b~~~~#,,,,#
#%%+%%%#######+###+######%%+%#
#,,,%::::::::::::::::::::%,,,#
#,,,+:r::::2::::::::::l::+,,,#
#,,,%::::::::::::::::::::%,,,#
#%+%%%%%+%%%p%%%%%%%+%%p%%%%+#
#====~~~~~~~~~~~~~~~=========#
#..o...~~o~~~~~o~~~...o....o.#
A...1....~~~~~~~~..........h.E
#..o...~~o~~~~~o~~~...o..l.o.#
#====~~~~~~~~~~~~~~~=========#
####+######D######+######!####
#~~~~~~#,,,,,,,#,,,,,#___,__C#
W~~7~~~#,N,,8,,L,,9,,#____c__#
#~~~r~~+,,,q,,,#,b,,,#___0___#
#########x##k#####s#s####s####
]],
  ents = {
    A = { exit = 'home' },
    E = { exit = 'uzlovaya', at = 'A', need = function() return G.is('anna') end, no = { 'Механизм ворот под водой. Нужен кто-то, кто знает насосы', 'The gate drive is under water. You need someone who knows the pumps' } },
    U = { wall = 'valve', label = { 'Вентиль', 'Valve' }, act = valve(false, 'W') },
    W = { wall = 'valve', label = { 'Вентиль', 'Valve' }, act = valve(true, 'U') },
    Y = { text = { 'Лист на стене: «Сначала ЮЖНЫЙ, потом северный. Наоборот не пойдёт, давление. Слухачи приходят на плеск. По решётке иди тихо, а лучше стой, когда слушают. Анна».', 'A sheet on the wall: "SOUTHERN first, then the northern one. The other way will not work, pressure. Listeners come to splashing. Walk softly on the grating, or better stand still while they listen. Anna."' } },
    D = { door = true, look = 'locked', label = { 'Дверь', 'Door' }, act = function(i)
      if not P.st.dry then local no = say { 'Дверь держит вода с той стороны. Стук: три коротких, пауза, три коротких.', 'Water on the other side holds the door. Knocking: three short, a pause, three short.' }; no.o = { Kit.way('force', 3, { 'Отжать дверь ломом', 'Force the door with a crowbar' }, function() P.st.open[P.K[i]] = true; G.hurt(math.min(2, G.S.hero.hp - 1)); Kit.noise(12) end, { 'Вода бьёт в грудь и сносит с ног. Здоровье -2. Зато дверь открыта.', 'Water hits your chest and knocks you down. Health -2. But the door is open.' }), { t = { 'Отойти', 'Step back' } } }; return no end
      P.st.open[P.K[i]] = true; return say { 'Дверь поддаётся. По щиколотку вода, и запах солярки.', 'The door gives. Water to the ankles and a smell of diesel.' }
    end },
    N = { npc = 'anna', when = function() return not G.is('anna') end, talk = function()
      local function free(how) return function() G.set('anna', how); G.set('done_rechnaya'); G.diary('rechnaya'); G.count('helped'); if how == 'in' then B.join('anna') else G.rep('trade', 10) end; G.give('elec', 2) end end
      return { who = 'anna', t = { 'Женщина с лампой стоит по колено в воде. «Двое суток стучу. Анна, инженер. Фильтры вашей станции тоже мои. Они сели? Конечно, сели».', 'A woman with a lamp stands knee-deep in water. "Two days I have been knocking. Anna, engineer. The filters of your station are mine too. They clogged? Of course they did."' }, o = {
        { t = { 'Идём к нам. Будет дом и насосы', 'Come with us. A home and pumps' }, f = free('in'), to = say { '«Насосы, это уже разговор». Она открывает ворота с пульта и первой выходит в темноту.', '"Pumps, now you are talking." She opens the gate from the panel and walks into the dark first.' } },
        { t = { 'Научи меня чинить фильтр', 'Teach me to mend the filter' }, k = { 'mech', 1, 10 }, f = function() free('taught')(); G.xp('mech', 12); G.S.base.mods.water[2] = 100 end, to = say { 'Час объяснений, и ты понимаешь половину. Этого хватает. Она уходит на Узловую.', 'An hour of explaining and you understand half. It is enough. She leaves for Uzlovaya.' }, no = say { '«Нет, руки не те. Лучше уж я сама к вам».', '"No, wrong hands for it. I had better come myself."' } },
        { t = { 'Ты нам должна за спасение', 'You owe us for the rescue' }, f = function() free('debt')(); G.count('cruel'); G.give('token', 12) end, to = say { 'Она молча отсчитывает талоны. «В расчёте».', 'She counts out tokens in silence. "We are even."' } } } }
    end },
    C = { prop = 'crate', loot = { { 'filter', 1 }, { 'medkit', 1 }, { 'a12', 4 }, { 'parts', 4 } } },
  },
}
