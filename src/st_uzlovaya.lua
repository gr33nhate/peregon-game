local G, P, Kit = require('game'), require('place'), require('kit')
local B = require('base')
local say = Kit.say
local function pass() return G.is('pass') end
local function got(how) return function() G.set('pass', how); G.set('done_uzlovaya'); G.diary('pass'); G.xp('talk', 2) end end
local function foma()
  P.st.foma = true
  local o = { { t = { 'Торговать', 'Trade' }, trade = true } }
  if not pass() then
    o[#o + 1] = { t = { 'Отдать печать', 'Return the stamp' }, c = function() return G.has('key', 1) end, f = function() G.take('key'); got('stamp')(); G.rep('trade', 20); G.count('kept') end, to = say { 'Фома дышит на печать и шлёпает по твоей ладони. «Теперь ты у нас провер{енный|енная}. Всем скажу».', 'Foma breathes on the stamp and presses it to your palm. "Now you are one of the trusted. I will tell everyone."' } }
    o[#o + 1] = { t = { 'Заплатить за пропуск: 25 талонов', 'Pay for the pass: 25 tokens' }, c = function() return G.has('token', 25) end, f = function() G.take('token', 25); got('paid')() end, to = say { '«Дорого? Зато без вопросов».', '"Expensive? But no questions asked."' } }
    o[#o + 1] = { t = { 'Я спускал{ся|ась} с первой волной', 'I came down with the first wave' }, k = { 'talk', 2, G.rep('trade') // 3 }, f = got('talk'), to = say { 'Он слушает, трёт глаза и ставит подпись от руки. «Мой сын там остался, наверху. Иди».', 'He listens, rubs his eyes and signs by hand. "My son stayed up there. Go."' }, no = say { '«Все спускались. Пропуск есть? Нет? Ну вот».', '"Everyone did. Got a pass? No? There you go."' } }
  end
  if G.has('coil', 1) == false and G.is('need_coil') then
    o[#o + 1] = { t = { 'Купить катушку: 45 талонов', 'Buy the coil: 45 tokens' }, c = function() return G.has('token', 45) end, f = function() G.take('token', 45); G.give('coil', 1) end }
  end
  if pass() and G.has('key', 1) and not G.is('depo_key') then o[#o + 1] = { t = { 'Отдать печать', 'Return the stamp' }, f = function() G.take('key'); G.rep('trade', 20); G.count('kept') end, to = say { '«Нашлась! А я уж новую резать хотел». Фома долго трёт её рукавом.', '"Found! And I was about to carve a new one." Foma rubs it with his sleeve for a long time.' } } end
  o[#o + 1] = { t = { 'Уйти', 'Leave' } }
  return { who = 'foma', t = pass() and { '«О, проверенный человек! Смотри, трогай, но сначала плати».', '"Ah, a trusted one! Look, touch, but pay first."' } or { '«Фома, хозяин узла. Дальше по веткам только с пропуском, а печать у меня украли. Двое, в служебном тоннеле сидят. Вернёшь печать, будет пропуск».', '"Foma, master of the junction. The branches are open only with a pass, and my stamp was stolen. Two of them, sitting in the service tunnel. Bring it back and you get a pass."' }, o = o }
end
local function book_talk() -- a word about the reader's own book
  local b, own = G.a_book()
  local st = b[3]
  local t = own and (st == 'finished' and { '«„{b}“? И ты её дочитал{|а}? Садись, рассказывай, чем зацепила». Он наливает тебе чаю.', '"{b}"? And you finished it? Sit down, tell me what got you." He pours you tea.' }
    or st == 'reading' and { '«„{b}“, говоришь? Остановился на {n} %? Я вот тоже бросал. Дочитай, потом поспорим».', '"{b}", you say? Stopped at {n} %? I used to do that too. Finish it, then we will argue."' }
    or { '«У меня была „{b}“. Обменял на сапоги. До сих пор жалею о сапогах... то есть о книге».', '"I had {b}. Traded it for boots. I still regret the boots... I mean the book."' }) or { '«Книг мало стало. Помню, была „{b}“. Вот прочитал{|а} бы ты её, знал{|а} бы, как в метро жить».', '"Not many books left. I remember {b}. Had you read it, you would know how to live down here."' }
  return { who = 'folk', p = { b = b[1], n = b[4] or 0 }, t = t, o = { { t = { 'Поговорить о книгах', 'Talk about books' }, f = function() if not P.st.talked then P.st.talked = true; G.xp('talk', 3); G.give('tea', 1); if own and st == 'finished' then G.set('reader') end end end }, { t = { 'В другой раз', 'Another time' } } } }
end
return {
  name = { 'Узловая', 'Uzlovaya' }, walls = { 'plaster', 'brick', 'metal' }, ceil = 'vault', start = 'A',
  goal = function() return not pass() and (G.has('key', 1) and { 'Печать у тебя. Верни её Фоме', 'You have the stamp. Take it back to Foma' } or P.st.foma and { 'Печать у двоих в служебном тоннеле, на юге. Или договорись с Фомой', 'Two thieves in the service tunnel, in the south, have the stamp. Or make a deal with Foma' } or { 'Получи пропуск у Фомы', 'Get a pass from Foma' }) or (G.is('done_klinika') or G.is('done_kazarma')) and { 'На Заречную через восточные ворота', 'Take the east gate to Zarechnaya' } or { 'Иди на север, к врачам на Клинической', 'Go north to the medics at Klinicheskaya' } end,
  rel = { { 1, 17, 0, 'mother' }, { 5, 7, 19, 'gasmask' } },
  rooms = { { 'Рынок', 'The market' }, { 'Чайная', 'Tea room' }, { 'Склад Фомы', 'Foma\'s store' }, { 'Ночлежка', 'Doss-house' }, { 'Служебный тоннель', 'Service tunnel' }, { 'Логово', 'The den' }, { 'Караулка', 'Guardroom' } },
  plan = [[
##############K#################
#______#""""""""""""#,,,,,,,,,,#
#_u_2__+""""""""""""L,,c,3,,c,,#
#___X__#""""""""""""#,,,,,,c,,,#
y______#"""o""""o"""####+#######
###+####"""""""""""""""""""h"""#
#"""""*"""""""""""""""*u"""""""#
#""o"""u""""o"f"""o""""u"""o"""#
A"""1""""""""""""""""""""""""""E
#""o""""?"""o"""""o""""""""o"""#
#"""""h""""""""""""""h"h"""""|"#
####+######""""""""""####+######
#______#%%%"""o""o"""%%%#,,,,,,#
#_q__q_#,,+""""""""""+,,#,,7,,,#
#__4___#,,%""""""""""%,,#,G,,u,#
#_q__R_+,,%%%%%""%%%%%,,+,,,,,,#
####k###,,,,,%%%%%,,,,,,########
%,,,,,,,,5,%,,,%%,,,,,,,,,,,,,,%
%,,b,,m,,,,!,,,,,,,,,,r,,,,,,,,%
%%%%%%%%%%%%,6,m,B,V,c%%%%%%%%%%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
]],
  ents = {
    B = { gun = 'drum', c = 48, n = 20 },
    A = { exit = 'home' },
    K = { exit = 'klinika', at = 'A', need = pass, no = { 'Часовой не пускает: нужен пропуск от Фомы', 'The guard will not let you by: you need Foma\'s pass' }, label = { 'К врачам', 'To the medics' } },

    E = { exit = 'zarechnaya', at = 'A', need = function() return pass() and (G.is('done_klinika') or G.is('done_kazarma')) end, no = { 'Темно и тихо. Фома: «На Заречную без помощи врачей не ходи»', 'Dark and quiet. Foma: "Do not go to Zarechnaya without help from the medics"' } },
    f = { npc = 'foma', talk = foma },
    X = { npc = 'folk', talk = book_talk },
    G = { npc = 'folk2', talk = say { '«Слыхали? На Конечной кто-то читал каждый вечер. А теперь тишина. Военные говорят, сигнал, врачи говорят, болезнь. А я просто скучаю».', '"Heard it? Someone at the terminus used to read every night. Now it is quiet. The soldiers say it is a signal, the medics say it is a disease. I just miss it."' } },
    R = { npc = 'lev', pose = '_sit', when = function() return not G.is('lev') end, talk = function()
      return { who = 'lev', t = { 'Толстяк в фартуке сидит на чужой койке. «Лёва, повар. Проиграл Фоме половник, фартук и себя. Пятнадцать талонов, и я свободен. Я из крысы суп сварю, добавки попросишь!»', 'A stout man in an apron sits on somebody\'s bunk. "Lyova, cook. Lost my ladle, my apron and myself to Foma. Fifteen tokens and I am free. I can make a soup from a rat, you will ask for more!"' }, o = {
        { t = { 'Выкупить (15 талонов)', 'Buy him out (15 tokens)' }, c = function() return G.has('token', 15) end, f = function() G.take('token', 15); G.set('lev', 'in'); G.count('helped'); B.join('lev') end, to = say { '«Соль-то у вас есть?» спрашивает он уже на ходу.', '"You do have salt?" he asks, already on his way.' } },
        { t = { 'Уговорить Фому простить', 'Talk Foma into forgiving' }, k = { 'talk', 2, G.rep('trade') // 2 }, f = function() G.set('lev', 'in'); G.count('helped'); B.join('lev') end, to = say { '«Забирай. Он у меня всё равно полсклада съел».', '"Take him. He has eaten half my store anyway."' }, no = say { 'Фома смеётся. «Долг есть долг».', 'Foma laughs. "A debt is a debt."' } },
        { t = { 'Не сейчас', 'Not now' } } } }
    end },
    V = { item = 'key', get = function() G.say { 'Печать Фомы! Верни её', 'Foma\'s stamp! Take it back to him' }; G.set('hub') end },
  },
  first = function() G.set('hub') end,
}
