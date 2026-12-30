local G, P, Kit = require('game'), require('place'), require('kit')
local B = require('base')
local say = Kit.say
local function let(how) return function() G.set('kaz', how); G.set('done_kazarma'); G.diary('kazarma') end end
return {
  name = { 'Казарменная', 'Kazarmennaya' }, truce = true, walls = { 'conc', 'brick', 'metal' }, ceil = 'ceil', start = 'A',
  goal = function() return G.is('pact_mil') and { 'Военные теперь союзники', 'The soldiers are your allies now' } or G.has('orders', 1) and { 'Приказ у тебя. Отдай его Корневу', 'You have the order. Give it to Kornev' } or G.is('kaz') and { 'Путь на Арсенальную открыт, на востоке', 'The way to Arsenalnaya is open, in the east' } or { 'Командир Корнев в штабе, на севере. Убедить его можно по-разному', 'Commander Kornev is in the headquarters, in the north. There is more than one way to convince him' } end,
  rel = { { 1, 16, 11, 'helmet' }, { 3, 0, 3, 'torch' }, { 6, 15, 19, 'gasmask' } },
  rooms = { { 'Плац', 'Parade platform' }, { 'Штаб', 'Headquarters' }, { 'Казарма', 'Barracks' }, { 'Столовая', 'Mess hall' }, { 'Гауптвахта', 'Guardhouse' }, { 'Кабельный ход', 'Cable passage' }, { 'Узел связи', 'Signals room' }, { 'Тир', 'Shooting range' } },
  plan = [[
####k##k##k######n##############
#,,,,,,,,,@#_________#,,,,,,,^,#
#,q,,q,,q,,#__u__2*__#,,7,,u,N,#
#,,3,,,,,,,+_____K___+,,,,,,,,,#
#,q,,q,,q,,#_________y,,,,b,,,|#
####+###########+########+######
#?,,,,,,,,|,,,,,,,,,,,,,,,,,,?,#
#,,o,,,,,o,,,,>o>,,,,o,,,,,o,,,#
A,,,1,,,,,,c,,,,,,,g,,,,,,,,,g,E
#,,o,,,,>o,,,,,o,,,,,o>,,,,o,,,#
#,,,,h,,,,,,,,,,,,,,,,,,h,,,,,,#
##+#####%%%%L%%%%####+#####+####
#,,,,,,#%,,,,,,,%#,,,,,,,#,,,,,#
s,,4,u,#%,,,5,,,%#,,,B,8,#,,,,,k
#,,,,,,#%,q,Y,,,%#c,,,,,,#,,c,,#
#,u,,,,#%%%%%%%%%#,,,,,,,#,,,,,#
#,,,,,,+,,,,,,,,,!,,,,,,,#,,,,,#
###s##s#,,%%%%%%,########%%%+%%%
%%%%%%%%,,,,6,,,,,,r,,,,,,,,,,,%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
]],
  ents = {
    B = { gun = 'silenced', c = 72, n = 8 },
    c = { prop = 'crate', loot = 'arms' },
    A = { exit = 'home' },
    E = { exit = 'arsenal', at = 'A', need = function() return G.is('kaz') end, no = { 'Ворота опечатаны. Без слова Корнева не откроют', 'The gate is sealed. It will not open without Kornev\'s word' } },
    K = { npc = 'kornev', talk = function()
      if G.is('pact_mil') then return say { '«Приказ получен. Приказ понятен: защищать гражданских. Связь держим, зовите».', '"The order is received and clear: protect the civilians. We keep the line open, call us."' } end
      if G.has('orders', 1) then return { who = 'kornev', t = { 'Корнев читает лист дважды. Потом третий раз. «„Линию открыть. Гражданским содействовать“. Число... Господи. Он с первого дня в сейфе лежал».', 'Kornev reads the sheet twice, then a third time. "Open the line. Assist civilians." The date... Lord. It has been in the safe since the first day."' }, o = {
        { t = { 'Вы не знали', 'You did not know' }, f = function() G.take('orders'); G.set('pact_mil'); G.rep('mil', 45); G.count('truth'); G.give('a7', 8); G.diary('orders') end, to = say { '«Но мог спросить», отвечает он и сам снимает пломбу с ворот. Военные теперь с вами.', '"But I could have asked," he answers and breaks the seal on the gate himself. The soldiers are with you now.' } },
        { t = { 'Всё это время люди голодали', 'People starved all this time' }, f = function() G.take('orders'); G.set('pact_mil'); G.rep('mil', 30); G.count('truth', 2); G.diary('orders') end, to = say { 'Он не спорит. Просто снимает фуражку. «Скажите, что нужно вашей станции».', 'He does not argue. He just takes off his cap. "Tell me what your station needs."' } } } } end
      if G.is('kaz') then return say { '«Арсенальная на востоке, если дойдёте. Связь с ней пропала. В сейфе должен быть пакет. Принесите мне его, и мы поговорим иначе».', '"Arsenalnaya is to the east, if you make it. We lost contact. There should be a packet in the safe. Bring it to me and we will talk differently."' } end
      return { who = 'kornev', t = { '«Корнев. Гражданским дальше нельзя, приказ. Какой? Последний, какой был: ждать. Мы и ждём».', '"Kornev. No civilians past this point, orders. Which? The last one there was: wait. So we wait."' }, o = {
        { t = { 'Приказа может и не быть никогда', 'The order may never come' }, k = { 'talk', 2, G.trait('honest') // 4 + G.rep('mil') // 3 }, truth = true, f = function() let('truth')(); G.count('truth'); G.rep('mil', 10) end, to = say { 'В штабе слышно, как тикают часы. «Знаю», говорит он наконец. «Идите. И узнайте, что с Арсенальной».', 'You can hear the clock tick in the headquarters. "I know," he says at last. "Go. And find out what happened to Arsenalnaya."' }, no = say { '«Не вам решать». Но руки у него дрожат.', '"That is not for you to decide." But his hands are shaking.' } },
        { t = { 'Показать поддельный приказ', 'Show a forged order' }, c = function() return G.is('forged') end, f = function() let('lie')(); G.count('lies', 2) end, to = say { 'Он читает и впервые за всё это время улыбается. От этой улыбки тебе тошно.', 'He reads it and smiles for the first time since the gates closed. That smile makes you sick.' } },
        Kit.way('shoot', 3, { 'Собрать автомат не глядя', 'Assemble a rifle without looking' }, function() let('range')(); G.rep('mil', 15); G.give('a7', 4) end, { 'Двадцать две секунды. Корнев сверяется с часами и отдаёт честь. «Пропустить».', 'Twenty-two seconds. Kornev checks his watch and salutes. "Let him pass."' }),
        { t = { 'Проверьте меня в тире', 'Test me at the range' }, k = { 'shoot', 1, 5 }, f = function() let('range')(); G.xp('shoot', 5); G.rep('mil', 8) end, to = say { 'Пять из пяти. «Таких гражданских не бывает», говорит часовой с уважением.', 'Five out of five. "There are no civilians like that," says the sentry with respect.' }, no = say { 'Три из пяти. «Гражданский», вздыхает Корнев.', 'Three out of five. "A civilian," sighs Kornev.' } },
        { t = { 'Уйти', 'Leave' } } } }
    end },
    N = { text = { 'Бланки, печать узла связи, журнал. Последняя запись: «Ждать приказа». Дальше только пустые строки. Чистый бланк сам просится в карман.', 'Forms, the signals stamp, a log. The last entry: "Wait for orders." After it only empty lines. A blank form begs to be taken.' } },
    Y = { npc = 'sych', when = function() return not G.is('sych') end, talk = function()
      return { who = 'sych', t = { 'Солдат на нарах, шнурков нет. «Сычёв. Сижу за то, что спросил, кого мы охраняем. Ты кто?»', 'A soldier on a bunk, no bootlaces. "Sychov. In here for asking who we are guarding. Who are you?"' }, o = {
        { t = { '{Тот, кого|Та, кого} вы охраняли. Пойдём', 'The one you were guarding. Come' }, k = { 'talk', 1, G.trait('mercy') // 4 }, f = function() G.set('sych', 'in'); G.rep('mil', -4); B.join('sych') end, to = say { 'Он вытаскивает шнурки из-под матраса. «Они у меня всё время были».', 'He pulls the laces from under the mattress. "I had them all along."' }, no = say { '«Нет. Сбегу, и он прав окажется».', '"No. If I run, he will turn out to be right."' } },
        { t = { 'Попросить Корнева отпустить', 'Ask Kornev to release him' }, c = function() return G.rep('mil') >= 10 end, f = function() G.set('sych', 'in'); G.count('helped'); B.join('sych') end, to = say { 'Корнев подписывает не глядя. «Пусть спрашивает у вас».', 'Kornev signs without looking. "Let him ask his questions at your place."' } },
        { t = { 'Сиди', 'Stay there' } } } }
    end },
  },
  first = function() G.set('mil_seen') end, -- from now on their patrols know the way to the base
  turn = function() -- the blank form is picked up by reading the desk
    if P.used('N') and not G.is('forged') then G.set('forged'); G.say { 'Бланк с печатью у тебя', 'You have a stamped form' } end
  end,
}
