local G, P, Kit = require('game'), require('place'), require('kit')
local B = require('base')
local say = Kit.say
local function let(how) return function() G.set('klin_in', how); P.open('D') end end
return {
  name = { 'Клиническая', 'Klinicheskaya' }, walls = { 'tile', 'plaster', 'metal' }, ceil = 'ceil', start = 'A',
  goal = function()
    if not G.is('klin_in') then return { 'Врачи не пускают. Договорись или найди обход через морг', 'The medics will not let you in. Talk them round or go through the morgue' } end
    if not P.used('Q') then return { 'В палатах нечем дышать. Запусти вентиляцию', 'There is no air in the wards. Start the ventilation' } end
    return not G.is('pact_med') and G.has('serum', 1) and { 'Сыворотка у тебя. Отдай её Ильиной', 'You have the serum. Give it to Ilina' } or { 'Детям нужна сыворотка. Садовник на Ботанической знает, из чего её варят', 'The children need serum. The gardener at Botanicheskaya knows what it is made of' } or { 'Врачи теперь союзники', 'The medics are your allies now' }
  end,
  rel = { { 1, 7, 5, 'snake' }, { 2, 19, 9, 'mother' }, { 9, 13, 16, 'gasmask' } },
  rooms = { { 'Приёмный покой', 'Reception' }, { 'Главный коридор', 'Main corridor' }, { 'Палата', 'Ward' }, { 'Операционная', 'Operating room' }, { 'Аптека', 'Pharmacy' }, { 'Карантин', 'Quarantine' }, { 'Морг', 'Morgue' }, { 'Вентиляционная', 'Fan room' }, { 'Чёрный ход', 'Back passage' } },
  plan = [[
#############w##w##w##########
#@""""""#""""""""""""#"""""""#
#"3"q"q"#""6"q""q""q"#""4"""x#
w"""""""#"""""""""R""#"""u"*"#
#"q""q""#"""""""""""^#"""""""#
###+########D##########+######
#"""h"?"""h""""""h"""""""""""#
A"1""""J""""""""""2""""""""""E
#|""""""""""""""?"""|""""""h"#
##+###%%%%%%%+%%%%%###+##+####
#"""""%,,,,,,,,,,^%"""""#,,,,#
#h""""%,,k,,,,,,,,%""5""#,8,,#
#*""""%,,,,%%%%%,,%"c""x#,,Q,#
###L##%,,,,%%%%%,,%""uB"#,,,,#
%,,,,%%%+%%%%%%%,,%%%s%%%%+%%%
%,,,,,,,,,,,,,,9,,,,,,,r,,,,,%
%,,,,%%%%%%%%%%%%%%%!%%%%%%%%%
%%%+%%%%%%%%%%%%%%%,,,%%%%%%%%
%,,,,,,,,,,,,,,7%%%,C,%%%%%%%%
%,q,,q,,q,l,q,,,%%%%%%%%%%%%%%
%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
]],
  ents = {
    B = { gun = 'axe', c = 100 },
    c = { prop = 'crate', loot = 'med' },
    A = { exit = 'home' },
    E = { exit = 'botanika', at = 'A', need = function() return P.used('Q') end, no = { 'Дверь на магнитном замке. Питания нет: сначала вентиляционная', 'A magnetic door. No power: the fan room first' } },
    J = { npc = 'ilina', talk = function()
      if G.is('pact_med') then return say { '«Дети спят. Впервые спят без кашля. Мы у вас в долгу, и мы это помним».', '"The children are asleep. For the first time without coughing. We are in your debt and we remember it."' } end
      if G.has('serum', 1) then return { who = 'ilina', t = { 'Доктор Ильина смотрит на склянку и снимает очки. «Это... где вы её взяли?»', 'Doctor Ilina looks at the vial and takes off her glasses. "Is this... where did you get it?"' }, o = {
        { t = { 'Отдать сыворотку', 'Give her the serum' }, f = function() G.take('serum'); G.set('pact_med'); G.rep('med', 40); G.count('helped', 3); G.give('medkit', 2); G.diary('serum') end, to = say({ '«Не деньгами же. Наши врачи придут, когда позовёте. И лекарства у вас будут». Она пожимает тебе руку, долго.', '"Not with money, surely. Our medics will come when you call. And you will have medicine." She shakes your hand for a long time.' }) },
        { t = { 'Продать за 40 талонов', 'Sell it for 40 tokens' }, f = function() G.take('serum'); G.give('token', 40); G.rep('med', -10); G.count('cruel', 2); G.set('serum_sold') end, to = say { 'Она отсчитывает всё, что есть в кассе. Дети будут жить. Союзниками вас больше не назовут.', 'She counts out everything in the till. The children will live. Nobody will call you an ally.' } },
        { t = { 'Пока оставлю у себя', 'I will keep it for now' } } } } end
      if G.is('klin_in') then return say(P.used('Q') and { '«Воздух пошёл. Теперь бы сыворотку. Матвей на Ботанической когда-то варил её из светящегося мха».', '"The air is moving. Now if only we had the serum. Matvey at Botanicheskaya used to brew it from glowing moss."' } or { '«Раз уж вы здесь: вентиляционная на востоке. Без воздуха мы не продержимся».', '"Since you are here: the fan room is in the east. Without air we will not last."' }) end
      return { who = 'ilina', t = { '«Стоять. Карантин. Я не впущу никого, хоть стреляйте. У меня девять детей и ни одной маски».', '"Stop. Quarantine. I will let nobody in, shoot if you like. I have nine children and not one mask."' }, o = {
        { t = { 'Отдать 3 лекарства', 'Give 3 medicines' }, c = function() return G.has('meds', 3) end, f = function() G.take('meds', 3); G.rep('med', 15); G.count('helped'); let('gift')() end, to = say { '«Настоящие? Не просроченные?» Она отпирает палату сама.', '"Real? Not expired?" She unlocks the ward herself.' } },
        { t = { 'Я починю вам воздух', 'I will fix your air' }, k = { 'talk', 1, 8 * G.lvl('mech') }, f = function() let('air')(); G.count('truth') end, to = say { 'Она смотрит на твои руки, а не в глаза. «Механик? Проходите. Ничего не трогайте, кроме железа».', 'She looks at your hands, not your eyes. "A mechanic? Come in. Touch nothing but iron."' }, no = say { '«Мне многие обещали».', '"Many have promised me."' } },
        Kit.way('talk', 3, { 'Сказать, что тоже боишься', 'Say that you are afraid too' }, function() let('trust')(); G.rep('med', 15); G.count('truth') end, { 'Она молчит. Потом снимает перчатку и подаёт руку. «Проходите. Только тихо».', 'She is silent. Then she takes off a glove and offers her hand. "Come in. Quietly."' }),
        { t = { 'Я врач с Речной', 'I am a doctor from Rechnaya' }, k = { 'talk', 2, -math.max(0, -G.trait('honest')) // 4 }, f = function() let('lie')(); G.count('lies') end, to = say { '«Наконец-то». Она верит, потому что очень хочет верить.', '"At last." She believes it because she badly wants to.' }, no = say({ '«Сколько костей в кисти?» Ты молчишь слишком долго.', '"How many bones in a hand?" You are silent too long.' }, nil, function() G.count('lies'); G.rep('med', -5) end) },
        { t = { 'Уйти', 'Leave' } } } }
    end },
    D = { door = true, look = 'locked', label = { 'Палата', 'Ward' }, act = function(i)
      if G.is('klin_in') then P.st.open[P.K[i]] = true; return end
      return say { 'Стекло, за ним дети. Один машет тебе. Открыто только с поста врача.', 'Glass, and children behind it. One waves at you. It opens only from the doctor\'s post.' }
    end },
    R = { npc = 'rita', pose = '_sit', when = function() return not G.is('rita') end, talk = function()
      return { who = 'rita', t = { 'Рита меняет компресс, не оборачиваясь. «Не дышите на них. Вы откуда? С Библиотечной? У вас там есть лазарет или так, койка за шторкой?»', 'Rita changes a compress without turning. "Do not breathe on them. Where from? Bibliotechnaya? Have you a clinic there or just a bunk behind a curtain?"' }, o = {
        { t = { 'Койка. Приходите, сделаем лазарет', 'A bunk. Come and we will build a clinic' }, k = { 'talk', 1, (G.is('pact_med') and 40 or 0) + G.rep('med') // 2 }, f = function() G.set('rita', 'in'); B.join('rita'); G.count('truth') end, to = say { '«Честно, уже хорошо. Дети здесь не одни, а у вас никого. Иду».', '"Honest, that is something. The children here are not alone, and you have nobody. I am coming."' }, no = say { '«Когда эти встанут на ноги, тогда и поговорим».', '"When these are on their feet we will talk."' } },
        { t = { 'Чем помочь детям?', 'How can I help the children?' }, to = say { '«Воздух. И сыворотка. Спросите садовника на Ботанической про светящийся мох. Он упрямый, но у него внучка тут лежит».', '"Air. And serum. Ask the gardener at Botanicheskaya about the glowing moss. He is stubborn, but his granddaughter is one of these."' } },
        { t = { 'Не буду мешать', 'I will not disturb you' } } } }
    end },
    Q = { prop = 'genset', label = { 'Вентиляция', 'Fans' }, act = Kit.machine({ 'Вентилятор заклинило, ремень лопнул. Внутри кто-то свил гнездо из бинтов.', 'The fan is jammed and the belt is torn. Something has made a nest of bandages inside.' }, 1, 5, function() G.set('done_klinika'); G.set('clinic_done'); G.rep('med', 12); G.set('klin_in', G.is('klin_in') or 'back'); G.diary('klinika') end) },
    C = { prop = 'crate', loot = { { 'medkit', 2 }, { 'meds', 3 }, { 'pump', 5, 55 }, { 'a12', 4 } } },
  },
}
