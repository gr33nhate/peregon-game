local G, P, Kit = require('game'), require('place'), require('kit')
local B = require('base')
local say = Kit.say
return {
  name = { 'Складская', 'Skladskaya' }, walls = { 'tile', 'brick', 'metal' }, ceil = 'vault', start = 'A',
  about = { 'Соседи ушли, склады остались. Там еда, детали и, говорят, оружие дежурного.', 'The neighbours left, the stores stayed. Food, parts and, they say, the duty officer\'s gun.' },
  goal = function() return (P.used('S') or P.st.way) and { 'Ворота на Речную открыты. Они на восточном конце платформы', 'The gate to Rechnaya is open, at the east end of the platform' } or P.used('Q') and { 'Генератор гудит. Включи рубильник в дежурной', 'The generator hums. Throw the switches in the duty room' } or { 'Найди генератор в южных мастерских', 'Find the generator in the southern workshops' } end,
  rooms = { { 'Платформа', 'Platform' }, { 'Северный коридор', 'North corridor' }, { 'Продуктовый склад', 'Food store' }, { 'Склад деталей', 'Parts store' }, { 'Дежурная', 'Duty room' }, { 'Раздевалка', 'Locker room' }, { 'Мастерская', 'Workshop' }, { 'Замурованная комната', 'Walled-up room' }, { 'Кладовка', 'Pantry' } },
  plan = [[
##s##s###########k##S##y##z###
#,,,,,,#,,,,,,,,,,,|,#______@#
#,c,3,,+,,,b,4,,,,c,,+___5_u_#
#,,,,c,#,,c,,,,,,,,,,#V_q__N_#
#####+#########+#########+####
#,,,,,,,,,,,,,,2,,,,,,,,,,,,,#
#,,r,,,,,,,,,,,,,,,,,,,,,,d,,#
####+#######j###+##j#####+####
#============================#
#...?..o>>...o......o.....o..#
A...1.....h........h..c...m..E
#......o.....o......o>>.?.o..#
#=====TTTTTTTTT=====c========#
####+###########+####!####+###
#,,,,,,#,^,,,,,,,,#___#,,,,,,#
#,6,,,,L,,,,7,,,,,#_8_#,,9,,,#
k,,,,,,#,,,Q,,,b,,#_C_#,Z,,,,#
k,,,,r,#,,,,,,,,,,#####,c,,c,#
####k############s##z###s##s##
]],
  ents = {
    c = { prop = 'crate', loot = 'tech' },
    A = { exit = 'home' },
    E = { exit = 'rechnaya', at = 'A', need = function() return P.used('S') or P.st.way end, ways = {
      Kit.way('force', 2, { 'Поднять створку плечом', 'Lift the gate with your shoulder' }, function() P.st.way = true; G.set('done_sklad'); Kit.noise(12) end, { 'Железо идёт вверх по ладони. Ты подпираешь створку ломом. Теперь пройти можно.', 'The iron goes up a hand at a time. You prop the gate with a crowbar. The way is open.' }),
      Kit.way('mech', 2, { 'Запитать привод от аккумулятора', 'Power the drive from a battery' }, function() P.st.way = true; G.set('done_sklad') end, { 'Два провода к аккумулятору из ремонтного ящика, и мотор ворот просыпается без генератора.', 'Two wires to a battery from a repair box, and the gate motor wakes up without the generator.' }) },
      no = { 'Ворота обесточены. Нужны генератор и рубильник', 'The gate has no power. It needs the generator and the switch' } },
    V = { gun = 'pistol', c = 58, n = 5 },
    N = { text = { 'Журнал дежурного: «Порядок пуска: ВЕНТИЛЯЦИЯ, потом СВЕТ, потом ВОРОТА. Иначе сирена. Последний раз она собрала всех собак».', 'Duty log: "Starting order: VENTILATION, then LIGHT, then GATE. Otherwise the siren. Last time it called every dog around."' } },
    S = { wall = 'switch', label = { 'Рубильники', 'Switches' }, act = function(i)
      if P.st.used[P.K[i]] then return end
      if not P.used('Q') then return say { 'Рубильники мертвы. Кабель уходит вниз, к мастерской на юге.', 'The switches are dead. The cable runs down to the workshop in the south.' } end
      return Kit.levers('lv', { { 'Свет', 'Light' }, { 'Ворота', 'Gate' }, { 'Вентиляция', 'Ventilation' } }, { 3, 1, 2 }, { 'Три рубильника без подписей порядка. Надписи: свет, ворота, вентиляция.', 'Three switches: light, gate, ventilation. No order is given.' }, function()
        G.set('done_sklad'); G.diary('sklad')
        return say { 'Загораются лампы, одна за другой, до самого конца платформы. На востоке ползут вверх ворота.', 'Lamps come on one after another, all the way down the platform. In the east the gate creeps up.' }
      end)(i)
    end },
    Q = { prop = 'genset', label = { 'Генератор', 'Generator' }, act = Kit.machine({ 'Дизель на поддоне. Топливо есть, искры нет.', 'A diesel on a pallet. There is fuel but no spark.' }, 0, 3) },
    C = { prop = 'crate', loot = { { 'double', 2, 62 }, { 'a12', 6 }, { 'elec', 2 }, { 'tea', 1 } } },
    Z = { npc = 'zhuk', when = function() return not G.is('zhuk') end, talk = function()
      return { who = 'zhuk', t = { 'Мальчишка прижимает к груди банку. «Я не вор! То есть вор, но она ничья была. Меня Жук зовут. Я все ходы знаю».', 'A boy hugs a can to his chest. "I am no thief! I mean I am, but it was nobody\'s. They call me Beetle. I know every passage."' }, o = {
        { t = { 'Пойдём к нам. У нас кормят', 'Come with us. We have food' }, f = function() G.set('zhuk', 'in'); G.count('helped'); G.xp('talk', 3); B.join('zhuk') end, to = say { '«Каждый день?» Он не верит, но уже идёт.', '"Every day?" He does not believe it, but he is already walking.' } },
        { t = { 'Где тут оружие?', 'Where are the guns here?' }, k = { 'talk', 0 }, f = function() G.set('zhuk_tip') end, to = function() G.set('zhuk', 'free'); G.give('pick', 2); return say { '«За кирпичами, напротив ящика на путях. Стена там трещит, если стрелять. И вот, держи», суёт отмычки и исчезает.', '"Behind the bricks, across from the crate on the tracks. That wall cracks if you shoot it. And here," he hands you lockpicks and is gone.' } end, no = say { '«Не скажу. Ты сначала накорми».', '"Not telling. Feed me first."' } },
        { t = { 'Отобрать банку', 'Take the can away' }, f = function() G.set('zhuk', 'robbed'); G.count('cruel'); G.give('food', 1) end, to = say { 'Он отдаёт. Не плачет. Запоминает.', 'He gives it up. He does not cry. He remembers.' } } } }
    end },
  },
}
