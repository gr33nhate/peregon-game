-- The first evening: the street, the way down, the gates. No weapon; small choices that the game will remember.
local G, P, Kit = require('game'), require('place'), require('kit')
local say = Kit.say
return {
  name = { 'Библиотечная', 'Bibliotechnaya' }, peace = true, walls = { 'tile', 'conc', 'metal' }, start = 'S',
  ceil = function(_, y) return y < 7 and 'sky' or y < 14 and 'vault' or 'ceil' end,
  lintel = function(x) return x == 8 and 'entry1' or 'entry' end, within = 'tile', -- the sign over the stairs; a house from the inside
  faces = { 'entry', 'entry1', 'tile' },
  zone = function(_, y) return y < 7 and 1 or y < 15 and 3 or 2 end,
  goal = { 'Спустись в метро и пройди за ворота', 'Go down to the metro and get behind the gates' },
  rel = { { 3, 11, 9, 'clock' }, { 2, 11, 19, 'torch' } },
  rooms = { { 'Улица у библиотеки', 'Street by the library' }, { 'Гермоворота', 'The blast gates' }, { 'Вестибюль', 'Ticket hall' } },
  plan = [[
HHHHHHHHHHHHHHHHHH
H--{---(----}<---H
H1---S---W-----)-H
H--------------t-H
H-a<-------?C----H
HHHHHH-----HHHHHHH
HHHHHH-----HHHHHHH
HHHHHHH,,,HHHHHHHH
%%%%%%%,,,%%%%%%%%
%%%j%%%,,,%%%j%%%%
%,,h,,,,,,,,,,h,,%
%,K,,,,,,,,,,,,G,%
%,3,,?,,,,,,|,,,,%
%%%%%%%,,,%%%%%%%%
%%%%%%%,,,%%%%%%%%
#######,,,,#######
#....h>o..o>h....#
#2.D.........B..Z#
#.?....o..o......#
#########X########
##################
]],
  ents = {
    S = { face = 2, floor = 'road' },
    W = { npc = 'folk2', floor = 'road', when = function() return not G.is('woman') end, talk = function()
      return { who = 'folk2', t = { 'Женщина хватает тебя за рукав. «Девочка, десять лет, светлое пальто. Тася! Она побежала вниз, а я... я вернулась за документами».', 'A woman grabs your sleeve. "A girl, ten, a light coat. Tasya! She ran down, and I... I went back for the papers."' }, o = {
        { t = { 'Я её найду. Идите со мной', 'I will find her. Come with me' }, f = function() G.set('promise'); G.set('woman'); G.count('helped'); G.xp('talk', 3) end, to = say { '«Я за вами, только ключи...» Она оборачивается к подъезду. Больше ты её не увидишь.', '"Right behind you, just the keys..." She turns back to the doorway. You will not see her again.' } },
        { t = { 'Бегите вниз, сейчас закроют', 'Run down, they are closing' }, f = function() G.set('woman'); G.count('truth') end, to = say { 'Она кивает и бежит в другую сторону.', 'She nods and runs the other way.' } } } }
    end },
    C = { npc = 'folk', floor = 'road', talk = say({ '«Говорят, учения. Говорят, до вечера». Он смотрит в небо и не верит себе.', '"They say it is a drill. Till evening, they say." He looks at the sky and does not believe himself.' }, 'c_sky') },
    K = { prop = 'table', act = function(i)
      if P.st.used[P.K[i]] then return say { 'Киоск пуст.', 'The kiosk is empty.' } end
      return { t = { 'Брошенный киоск: вода, печенье, бинты в витрине.', 'An abandoned kiosk: water, biscuits, bandages in the window.' }, o = {
        { t = { 'Взять бинты и воду', 'Take bandages and water' }, f = function() P.st.used[P.K[i]] = true; G.give('bandage', 2); G.give('water', 1); G.count('stole') end },
        { t = { 'Взять, оставить деньги', 'Take some, leave money' }, f = function() P.st.used[P.K[i]] = true; G.give('bandage', 1); G.give('water', 1); G.count('kept') end },
        { t = { 'Не трогать', 'Leave it' } } } }
    end, label = { 'Осмотреть', 'Look' } },
    G = { npc = 'gleb', talk = function()
      if G.is('cart') then return say { '«Идите, идите. Я сразу за вами».', '"Go on, go on. I am right behind you."' } end
      return { who = 'gleb', t = { 'Старик с тележкой книг застрял у турникета. «Библиотека наверху. Не бросать же их. Помогите, а?»', 'An old man with a cart of books is stuck at the turnstile. "The library is right above. I cannot just leave them. Lend a hand?"' }, o = {
        { t = { 'Взяться за тележку', 'Take hold of the cart' }, f = function() G.set('cart'); G.count('helped'); G.xp('talk', 3); G.give('book', 1) end, to = say { 'Вдвоём легче. Книги скачут по ступеням, старик придерживает верхние ладонью. «Глеб Петрович. А вас?»', 'It is easier with two. The books jump on the steps, the old man holds the top ones down. "Gleb Petrovich. And you?"' } },
        { t = { 'Починить колесо', 'Fix the wheel' }, k = { 'mech', 0 }, f = function() G.set('cart'); G.count('helped'); G.xp('mech', 4) end, to = say { 'Скрепка вместо шплинта. Тележка едет. «Руки у вас золотые».', 'A paper clip instead of the pin. The cart rolls. "You have golden hands."' }, no = say { 'Колесо отлетает совсем. Старик молча набирает книги в охапку.', 'The wheel comes right off. The old man silently gathers the books in his arms.' } },
        { t = { 'Бросьте их, бегите!', 'Leave them, run!' }, f = function() G.set('cart'); G.count('truth') end, to = say { '«Люди без меня добегут», говорит он и толкает тележку плечом.', '"People will get there without me," he says and puts his shoulder to the cart.' } } } }
    end },
    Z = { npc = 'tasya', when = function() return not G.is('tasya') end, talk = function()
      return { who = 'tasya', t = { 'Девочка в светлом пальто сидит на чемодане. Губы сжаты. «Мама сказала ждать тут».', 'A girl in a light coat sits on a suitcase, lips pressed together. "Mum said to wait here."' }, o = {
        { t = { 'Мама просила тебя найти. Идём', 'Your mum asked me to find you. Come' }, c = function() return G.is('promise') end, f = function() G.set('tasya'); G.count('kept') end, to = say { 'Она берёт тебя за руку. Рука ледяная.', 'She takes your hand. Hers is ice cold.' } },
        { t = { 'Подождём вместе, за воротами', 'Let us wait together, behind the gates' }, f = function() G.set('tasya'); G.xp('talk', 2) end, to = say { 'Она думает, потом встаёт. «Только недолго».', 'She thinks, then gets up. "But not for long."' } } } }
    end },
    D = { npc = 'folk', talk = say { 'Дежурный машет фонарём. «Не стоим! За ворота! Закрываем через минуту!»', 'The warden waves a lamp. "Keep moving! Behind the gates! We close in a minute!"' } },
    B = { npc = 'mark', pose = '_duck', talk = function()
      if G.is('hinge') then return say { '«Держится. Спасибо. Марк».', '"It holds. Thanks. I am Mark."' } end
      return { who = 'mark', t = { 'Парень в спецовке висит на рычаге ворот. «Привод заело! Подержи, а то не закроются!»', 'A lad in overalls hangs on the gate lever. "The drive is stuck! Hold it or they will not close!"' }, o = {
        { t = { 'Навалиться на рычаг', 'Throw your weight on the lever' }, f = function() G.set('hinge'); G.count('helped'); G.xp('force', 3) end, to = say { 'Рычаг идёт. Плечо гудит, но ворота готовы закрыться.', 'The lever gives. Your shoulder aches, but the gates are ready to close.' } },
        { t = { 'Посмотреть, где заело', 'See where it is stuck' }, k = { 'mech', 1, 10 }, f = function() G.set('hinge'); G.count('helped'); G.xp('mech', 5) end, to = say { 'Монетка в шестерне. «Ну ты глазаст{ый|ая}», смеётся он. Потом перестаёт.', 'A coin in the gear. "Sharp eyes," he laughs. Then he stops laughing.' }, no = say { 'Темно, ничего не видно. Он справляется сам, содрав ладони.', 'Too dark to see. He manages alone and skins his palms.' } },
        { t = { 'Пройти мимо', 'Walk past' } } } }
    end },
    X = { exit = 'gates', look = 'gate', label = { 'Войти', 'Enter' } },
  },
  turn = function(ev)
    local n = (P.st.n or 0) + 1
    P.st.n = n
    if n == 14 then G.say { 'Сирена воет не умолкая', 'The siren will not stop' };  elseif n == 34 then G.say { 'Далёкий удар. С потолка сыплется пыль', 'A distant blow. Dust falls from above' }; 
    elseif n == 60 then G.say { 'Удар совсем близко! Быстрее к воротам', 'That one was close! Hurry to the gates' }; G.hurt(2) end
  end,
}
