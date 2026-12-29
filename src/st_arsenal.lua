local G, P, Kit = require('game'), require('place'), require('kit')
local say = Kit.say
return {
  name = { 'Арсенальная', 'Arsenalnaya' }, walls = { 'conc', 'metal', 'brick' }, ceil = 'ceil', start = 'A',
  about = { 'Склад оружия, который замолчал. Теперь там банда Шрама.', 'An armoury that fell silent. Scar\'s gang holds it now.' },
  goal = function() return G.has('orders', 1) and { 'Отнеси приказ Корневу на Казарменную', 'Take the order to Kornev at Kazarmennaya' } or G.is('pact_mil') and { 'Здесь больше делать нечего', 'Nothing more to do here' } or { 'Найди сейф дежурного. Код где-то рядом', 'Find the duty safe. The code is somewhere near' } end,
  rooms = { { 'Разгрузочная платформа', 'Loading platform' }, { 'Пост', 'Checkpoint' }, { 'Стеллажи', 'Racks' }, { 'Оружейная', 'Gun room' }, { 'Сейфовая', 'Strongroom' }, { 'Лагерь мародёров', 'Raiders\' camp' }, { 'Минный коридор', 'Mined corridor' }, { 'Вентканал', 'Air duct' } },
  plan = [[
##############################
#,,,,#,,,,,,,,,,,,,#,,,,,,,,s#
#,2,,+,c,,3,,c,,c,,#,,b,6,,,,#
#,,N,#,,,,,,,,,,,m,+,,,,,,X,,#
#,,,,#,c,,c,,,,c,,,#,q,,,q,,,#
###+###++############,,,m,,,,#
#,,,,,,,,,,,,,,,,,,,#######+##
#,,,,o,,,,o,,,,o,,,,,,,,,,,,,#
A,,1,,,,,,,,c,,,,,,,,,,,,,,,,#
#,,,,o,,,,o,,,,o,,,,o,,,,o,,,#
#===========================,#
##+######&&&+&&&######!###+###
#,,,,,,#&,,,,,,,&#,,,,,,#,,,,#
#,,,,,,#&,G,4,R,&#,c,,B,#,,,,#
#,,b,,,#&,,,,,,,&#,,,,,,L,7,,#
#,,,,m,#&,,M,,,,&######k#,,,,#
#,,,,,,+&&&&&&&&&&&&&&&&&,,,,#
##+######&,,,,,,,,,&&&&&&,,,,#
%:::::::%&,5,,,,C,,D,,,,,,,,,#
%:::8:::!&,,,,,,,,,&&&&&&&&&&&
%%%%%%%%%&&&&&&&&&&&&&&&&&&&&&
]],
  ents = {
    c = { prop = 'crate', loot = 'arms' },
    A = { exit = 'home' },
    N = { text = { 'Пост охраны. На стене выцарапано: «Код сейфа, год открытия станции. Генерал, вы же сами просили запомнить: 1938».', 'Checkpoint. Scratched on the wall: "Safe code is the year the station opened. General, you asked us to remember it yourself: 1938."' } },
    G = { gun = 'pump', c = 74, n = 5 }, R = { gun = 'rifle', c = 70, n = 4 },
    M = { item = 'mask', get = function() if G.S.hero.air < 120 then G.S.hero.air = 120 end; G.diary('mask') end },
    B = { prop = 'crate', loot = { { 'coil', 1 }, { 'elec', 4 }, { 'filter', 2 } } },
    C = { prop = 'table', label = { 'Пакет', 'Packet' }, act = function(i)
      if P.st.used[P.K[i]] then return say { 'Пустой сейф.', 'An empty safe.' } end
      P.st.used[P.K[i]] = true; G.give('orders', 1); G.give('token', 14); G.set('done_arsenal'); G.diary('arsenal')
      return say { 'Пакет с сургучом. «Командиру Корневу. Линию открыть, гражданским содействовать». Дата: первый день.', 'A sealed packet. "To commander Kornev. Open the line, assist civilians." The date is the first day.' }
    end },
    D = { door = true, look = 'gate', label = { 'Код', 'Code' }, act = Kit.code({ 'Сейфовая дверь. Четыре цифры.', 'A strongroom door. Four digits.' }, { '1917', '1938', '1941', '1953' }, 2) },
    X = { foe = 'shram', fall = function(how) G.set('shram', how == 'kill' and 'dead' or 'left'); G.diary('shram') end },
    m = { foe = 'raider' },
  },
  turn = function() -- the mined corridor: a careful eye sees the wires
    local R = require('raid')
    local _, room = R.room()
    if room == 7 and not P.st.mine then
      P.st.mine = true
      return { t = { 'Леска поперёк коридора, на уровне щиколотки. За ней ещё одна.', 'A fishing line across the corridor at ankle height. Another one behind it.' }, o = {
        { t = { 'Обезвредить', 'Disarm them' }, k = { 'mech', 2 }, f = function() G.give('parts', 4); G.count('secrets') end, to = say { 'Две гранаты без чеки не взорвутся. Детали пригодятся.', 'Two grenades that will not go off. The parts will be useful.' }, no = say({ 'Щелчок. Ты успеваешь упасть.', 'A click. You just manage to drop.' }, nil, function() G.hurt(math.min(4, G.S.hero.hp - 1)); Kit.noise(99) end) },
        { t = { 'Перешагнуть медленно', 'Step over slowly' }, f = function() end } } }
    end
  end,
}
