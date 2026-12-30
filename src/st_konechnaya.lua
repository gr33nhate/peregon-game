local G, P, Kit = require('game'), require('place'), require('kit')
local B = require('base')
local say = Kit.say
local L = {}
-- the three ends are not chosen from a list: each must have been built
function L.line() return G.is('pact_med') and G.is('pact_mil') and G.S.base.mods.radio[1] >= 2 and G.trait('honest') > -30 end
function L.home() return G.S.base.mood >= 45 and #B.list() >= 4 and G.S.base.mods.library[1] >= 1 and G.trait('mercy') > -30 end
local function finish(k) return function() G.S.ending = k; G.set('end'); G.diary('end') end end
local function choose()
  return { who = 'vera', t = { '«Я не за себя боюсь. Если лампа погаснет, они решат, что никого не осталось. Скажи, что у вас есть. Только правду».', '"I am not afraid for myself. If the lamp goes out they will think nobody is left. Tell me what you have. Only the truth."' }, o = {
    { t = { 'Врачи, военные и мы. Линия снова живая', 'Medics, soldiers and us. The line is alive again' }, c = L.line, why = { 'нужно: оба союза, радиоузел 2, честность', 'needs both pacts, radio room 2 and honesty' }, f = finish('line'), to = function() return { ending = true } end },
    { t = { 'Дом. Поедемте к нам', 'A home. Come with us' }, c = L.home, why = { 'нужно: настроение 45, 4 жителя, доброе имя', 'needs morale 45, four people and a good name' }, f = finish('home'), to = function() return { ending = true } end },
    { t = { 'Почти ничего. Я буду читать вместо вас', 'Almost nothing. I will read in your place' }, f = finish('quiet'), to = function() return { ending = true } end },
    { t = { 'Мне надо закончить дела. Я вернусь', 'I have things to finish. I will be back' } } } }
end
return {
  name = { 'Конечная', 'Last Station' }, walls = { 'plaster', 'tile', 'metal' }, ceil = 'vault', start = 'A', ends = L,
  goal = function() return P.used('Q') and { 'Поговори с Верой', 'Talk to Vera' } or P.st.met and { 'Почини передатчик в аппаратной, на северо-востоке', 'Mend the transmitter in the equipment room, in the north-east' } or { 'Найди того, кто читал', 'Find the one who read' } end,
  rel = { { 1, 15, 15, 'book' }, { 2, 9, 0, 'torch' }, { 4, 13, 8, 'owl' }, { 5, 15, 19, 'clock' } },
  rooms = { { 'Последняя платформа', 'The last platform' }, { 'Читальня', 'Reading room' }, { 'Аппаратная', 'Equipment room' }, { 'Галерея', 'Gallery' }, { 'Комната Веры', 'Vera\'s room' } },
  plan = [[
####y##y##y##y##y##y########
#____________________#,,,,,#
#_u__u__2__u__u______#,,Q,,#
y____________________+,,3,,#
#__h______h______h___#,,,,,#
####+##########+######+#####
#,,,,,,,,,,,,|,,,,,,,,,,,,,#
#,,,n,,,4,,,,,,,,,,,l,,,,,,#
###+###########+########+###
#.....h............h.....?.#
#..o....o....o....o....o...#
A....1....................##
#..o....o>...o...>o....o...#
#.......................?..#
#==========================#
########+###y###y###+#######
#,,,,,,,,,,,#_______,,,,,,,#
#,c,,,r,,,,,+__5_V_i,,,,c,,#
#,,,,,,,,,,,#_q_____,,,,,,,#
####s########y###y##########
]],
  ents = {
    c = { prop = 'crate', loot = 'tech' },
    A = { exit = 'home', look = 'gate' },
    n = { prop = 'lamp' },
    Q = { prop = 'genset', label = { 'Передатчик', 'Transmitter' }, act = Kit.machine({ 'Передатчик холодный. Лампа накала жива, предохранителя нет. Рядом стопка книг и микрофон с платком.', 'The transmitter is cold. The filament is alive, the fuse is gone. A stack of books beside it and a microphone wrapped in a handkerchief.' }, 2, 4, function() end) },
    V = { npc = 'vera', talk = function()
      if not P.used('Q') then P.st.met = true; local no = say { 'Седая женщина с книгой смотрит на дверь. «По линии прошёл скачок, и предохранитель сгорел. Молчу {n}-й день. Аппаратная на северо-востоке. Почините, тогда поговорим... Я так давно ни с кем не говорила».', 'A grey-haired woman with a book looks at the door. "A surge ran down the line and the fuse blew. Day {n} of silence. The equipment room is north-east. Fix it, then we will talk... I have not talked to anyone for so long."' }; no.who, no.p = 'vera', { n = G.S.day }; return no end
      if not P.st.read then
        local b, own = G.a_book()
        return { who = 'vera', p = { b = b[1] }, t = G.is('cards') and B.here('gleb') and { '«Библиотечная? Глеб жив? Я книгу ему не вернула... Скажите, что продлеваю». Она смеётся, потом нет. «Свои я все прочла по три раза. Почитайте мне. У вас есть „{b}“?»', '"Bibliotechnaya? Gleb is alive? I never returned his book... Tell him I am renewing it." She laughs, then does not. "I have read all of mine three times. Read to me. Do you have \'{b}\'?"' } or { '«Значит, слышали. Я думала, читаю в стену. Свои книги я прочла по три раза. Почитайте мне. У вас есть „{b}“?»', '"So you did hear. I thought I was reading to a wall. I have read all my books three times. Read to me. Do you have \'{b}\'?"' }, o = {
          { t = { 'Читать, пока она не уснёт', 'Read until she falls asleep' }, f = function() P.st.read = true; G.xp('talk', 6); G.count('kept') end, to = choose },
          { t = { 'Дать послушать плёнку', 'Let her hear the tape' }, c = function() return G.has('tape', 1) end, f = function() P.st.read = true; G.count('kept') end, to = function() return { who = 'vera', t = { 'Она слышит свой голос и чужое дыхание рядом с ним. «Они слушали... Они правда шли сюда?» Ты киваешь. Говорить остальное не нужно, она поняла.', 'She hears her own voice and other people breathing next to it. "They listened... They really were coming here?" You nod. No need to say the rest, she understands.' }, o = { { t = { 'Дальше', 'Go on' }, to = choose } } } end },
          { t = { 'Потом. Сначала решим, что делать', 'Later. First let us decide what to do' }, f = function() P.st.read = true end, to = choose } } }
      end
      return choose()
    end },
  },
}
