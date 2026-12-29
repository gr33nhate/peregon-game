local G, P, Kit = require('game'), require('place'), require('kit')
local B = require('base')
local say = Kit.say
return {
  name = { 'Ботаническая', 'Botanicheskaya' }, walls = { 'brick', 'plaster', 'metal' }, ceil = 'vault', start = 'A',
  goal = function()
    if G.is('moss') then return G.has('serum', 1) and { 'Отнеси сыворотку врачам на Клиническую', 'Take the serum to the medics at Klinicheskaya' } or { 'Сад спасён. Можно уходить', 'The garden is saved. You may leave' } end
    return G.is('matvey') and { 'Пусти воду в дальнюю теплицу и собери мох', 'Let water into the far greenhouse and gather the moss' } or { 'Найди садовника Матвея', 'Find Matvey the gardener' }
  end,
  rel = { [1] = 'wheat', [7] = 'owl', [8] = 'gasmask' },
  rooms = { { 'Платформа-сад', 'Garden platform' }, { 'Сторожка', 'Gardener\'s hut' }, { 'Семенной фонд', 'Seed bank' }, { 'Поливочная', 'Watering room' }, { 'Западные грядки', 'West beds' }, { 'Дальняя теплица', 'Far greenhouse' }, { 'Грибница', 'Mushroom cellar' }, { 'Собачий лаз', 'Dog run' } },
  plan = [[
##############################
#_____s#;;;;;;;;;;;;;;#,,,,,s#
#__2__y#;v;v;v;v;v;v;;#,3,c,,#
#_qBM__+;;;;;;;;;;;;;;+,,,,u,#
#______#;v;v;5;v;v;v;;#,,c,,,#
###+####;;;;;;;;;;;;;;####L###
#;;;;;h;;v;;o;;;o;;v;;;h;;;;;#
#;;;;;;;;;;;;;;;;;;;;;;;;;;;;#
A;;1;;;;;;;;;;;;;;;;;;;;;d;;;#
#;;;;;;;;v;;o;;;o;;v;;;;;;;;;#
#;;;;;;;;;;;;;;;;;;;;;;;d;;;;#
####+#####%%%+%%%#####+#######
#,,,,,,#,,,,,,,,,#;;;;;;;;;;;#
#,,4,,,#,,v,,v,,,#;v;;v;;v;;;#
W,,,,,,+,,,7,,r,,!;;;6;;;;l;V#
#,,b,,,#,,v,,v,,,#;v;;v;;v;;;#
#,,,,,,#,,,,,,,,,#;;;;;;;;;;;#
##+#####%%%%%%%%%###F##F##F###
#,,,,,8,,,,,,,,,,,,,,,,,,,,,,#
#,,,r,,,,,,,,,,d,,,,,,,,,,,,C#
##############################
]],
  ents = {
    B = { gun = 'machete', c = 100 },
    A = { exit = 'home' },
    W = { wall = 'valve', label = { 'Вентиль', 'Valve' }, act = function(i)
      if P.st.used[P.K[i]] then return say { 'Вода идёт.', 'The water is running.' } end
      P.st.used[P.K[i]] = true; Kit.noise(5); return say { 'Трубы вздрагивают. Где-то на востоке зашумел дождь: полив включился. Мох раскроется.', 'The pipes shudder. Somewhere east it starts to rain: the watering is on. The moss will open.' }
    end },
    M = { npc = 'matvey', pose = '_duck', when = function() return G.is('matvey') ~= 'in' end, talk = function()
      if G.is('moss') then return { who = 'matvey', t = G.is('pact_med') and { '«Внучка дышит? Ты точно видел{|а}? Тогда мне тут одному сидеть незачем. Рассаду возьму и приду. Если зовёшь».', '"My granddaughter will live? You are sure? Then I have no reason to sit here alone. I will take the seedlings and come. If you ask me to."' } or { '«Это он, мох. Теперь внучка поправится. Тогда мне тут одному сидеть незачем. Рассаду возьму и приду. Если зовёшь».', '"That is it, the moss. She will get well now. Then I have no reason to sit here alone. I will take the seedlings and come. If you ask me to."' }, o = {
        { t = { 'Зову', 'I ask you to' }, f = function() G.set('matvey', 'in'); G.set('garden'); B.join('matvey') end, to = say { 'Он гладит ближний куст, как собаку, и берётся за тачку.', 'He pats the nearest bush like a dog and takes hold of the barrow.' } },
        { t = { 'Дай семян, а сам береги сад', 'Give us seeds and keep the garden' }, f = function() G.give('seeds', 1); G.set('garden'); G.rep('med', 10); G.set('matvey', 'stay') end, to = say { '«И то верно. Кто-то же должен поливать».', '"True enough. Someone has to do the watering."' } } } } end
      if G.is('matvey') then return say { '«Поливочная на юго-западе. Пусти воду, потом в теплицу. Там слепой ходит, на шум. Я его не трогаю, он меня».', '"The watering room is south-west. Let the water in, then go to the greenhouse. The blind one walks there, it follows noise. I leave it alone and it leaves me alone."' } end
      return { who = 'matvey', t = { 'Старик с палкой загораживает грядки. «Топчете. Все топчут. Тебе чего? Помидор? Тоже помидор?»', 'An old man with a stick shields the beds. "You trample. Everyone does. What do you want? A tomato? Another one for a tomato?"' }, o = {
        { t = { 'Врачам нужен светящийся мох', 'The medics need the glowing moss' }, f = function() G.set('matvey', 'met'); G.xp('talk', 2); G.give('mask', 1); G.give('filter', 1); G.S.hero.air = 120; G.diary('mask') end, to = say { 'Он долго молчит. «Там моя внучка, на Клинической». И снимает с гвоздя противогаз. «Споры у него ядовитые. Береги, другого нет».', 'He is silent for a long time. "My granddaughter is there, at Klinicheskaya." He takes a gas mask off a nail. "The spores are poison. Take care of it, there is no other."' } },
        { t = { 'Меняю чай на противогаз', 'I trade tea for the gas mask' }, c = function() return G.has('tea', 1) end, f = function() G.take('tea'); G.set('matvey', 'met'); G.give('mask', 1); G.S.hero.air = 60; G.diary('mask') end, to = say { '«Чай!» Он нюхает его с закрытыми глазами. Про мох рассказывает сам.', '"Tea!" He smells it with his eyes closed and tells you about the moss himself.' } },
        { t = { 'Забрать противогаз силой', 'Take the gas mask by force' }, f = function() G.set('matvey', 'met'); G.give('mask', 1); G.S.hero.air = 120; G.count('stole'); G.count('cruel'); G.rep('med', -10); G.diary('mask') end, to = say { 'Он не сопротивляется. Только спрашивает: «И дышать тебе не стыдно?»', 'He does not resist. He only asks: "And you can breathe easily in that?"' } } } }
    end },
    V = { prop = 'plants', label = { 'Мох', 'Moss' }, act = function(i)
      if G.is('moss') then return say { 'Мох гаснет и засыпает.', 'The moss dims and falls asleep.' } end
      if not G.is('matvey') then return say { 'Мох светится, а над ним дрожит пыль. От неё сразу першит в горле. Нужна маска.', 'The moss glows and dust trembles above it. It stings your throat at once. You need a mask.' } end
      if not P.used('W') then return say { 'Мох сухой и сжатый, как кулак. Нужна вода.', 'The moss is dry and tight as a fist. It needs water.' } end
      G.set('moss'); G.give('serum', 1); G.set('done_botanika'); G.xp('mech', 4); G.diary('moss')
      return say { 'Капли, и мох раскрывается, как маленькие лампы. Ты срезаешь самые яркие. Склянка светится сквозь пальцы.', 'Drops, and the moss opens like tiny lamps. You cut the brightest. The vial shines through your fingers.' }
    end },
    C = { prop = 'crate', loot = { { 'crossbow', 1, 80 }, { 'a7', 6 }, { 'filter', 2 }, { 'elec', 3 }, { 'toy', 1 } } },
    v = { prop = 'plants', label = { 'Собрать', 'Pick' }, loot = function() return G.rnd(3) == 1 and { { 'food', 1 } } or nil end },
  },
}
