local G, P, Kit = require('game'), require('place'), require('kit')
local say = Kit.say
local function ready() return P.used('S') and P.used('W') and G.is('trolley') end
return {
  name = { 'Депо', 'The Depot' }, walls = { 'brick', 'metal', 'brick' }, ceil = 'vault', start = 'A',
  goal = function()
    if not G.is('trolley') then return G.has('coil', 1) and { 'Поставь катушку на дрезину', 'Fit the coil to the trolley' } or { 'Дрезине нужна катушка: ящик в Арсенале, лавка Фомы или своя работа', 'The trolley needs a coil: a crate in the Arsenal, Foma\'s shop or your own hands' } end
    return ready() and { 'Стрелки переведены. Поехали', 'The points are set. Let us go' } or { 'Переведи обе стрелки: в башне и в яме', 'Set both points: in the tower and in the pit' }
  end,
  rel = { { 4, 15, 0, 'gear' }, { 5, 19, 15, 'miner' } },
  rooms = { { 'Главный путь', 'Main track' }, { 'Башня стрелочника', 'Pointsman\'s tower' }, { 'Смотровая яма', 'Inspection pit' }, { 'Мастерская', 'Workshop' }, { 'Между поездами', 'Between the trains' }, { 'Бытовка', 'Crew room' }, { 'Тупик', 'Dead end' } },
  plan = [[
################################
#,,,,,#,^,,,,,,,,,,,|#@,,,,,,,,k
#,2,,,+,,c,,4,,,,u,,,+,,,6,,,q,#
S,,,,,#,,,,,,b,,,*,,,#,,,,,,,,,#
#,,N,,#,,,c,,,,,,,,,,#,,,q,,X,,#
##+############+########+#######
#,,,,,,,|,,,,,,,,,,,,,,,,,,,,,,#
#==TTTTTTTT==TTTTTTTTT==TTTT===#
#,,,,,,,,,,,,,,,5,,,,r,,,,,,,,,#
#==TTTTTTTTTTTT==TTTTTTTTTTT===#
#,?,,,>>,,,,,,,,,,,^,,,,,,,,,,,#
#.........................b....#
A===1================R===D=====E
#.......?......................#
#,,,,,,,,,,,c,,,,,h,,,,>>,,,?,,#
###+######%%%%%%+%%%%%###+######
#,,,,,,#::::::::::::::#,,,,,,,,#
#,c,,,,#::::3:::::::::#,,7,,,l,#
#,,,,b,!::::::::B:r:::#,,,,,,,,#
#,,,,,,#::::::::::::::!,,,,c,,,#
########%%%%%W%%%%%%%%##########
]],
  ents = {
    B = { gun = 'pickaxe', c = 100 },
    c = { prop = 'crate', loot = 'tech' },
    A = { exit = 'home' },
    E = { exit = 'konechnaya', at = 'A', look = 'rubble', label = { 'Осмотреть', 'Look' }, need = function() return false end, no = { 'Дальше тоннель залит водой. Пешком нельзя, только на дрезине', 'The tunnel ahead is flooded. No way on foot, only by trolley' } },
    D = { prop = 'trolley', label = { 'Дрезина', 'Trolley' }, act = function()
      if not G.is('trolley') then return { t = { 'Дрезина целая, но гнездо катушки пустое.', 'The trolley is whole but the coil socket is empty.' }, o = {
        { t = { 'Поставить катушку', 'Fit the coil' }, c = function() return G.has('coil', 1) end, f = function() G.take('coil'); G.set('trolley'); G.xp('mech', 5); G.diary('trolley') end, to = say { 'Щелчок, искра, и фара загорается. На стене проступает надпись: «КОНЕЧНАЯ».', 'A click, a spark, and the headlamp comes on. Letters appear on the wall: "KONECHNAYA".' } },
        { t = { 'Намотать самому (4 электроники)', 'Wind one yourself (4 electronics)' }, c = function() return G.has('elec', 4) end, k = { 'mech', 4 }, f = function() G.take('elec', 4); G.set('trolley'); G.xp('mech', 12); G.diary('trolley') end, to = say { 'Четыреста витков, и ни одного лишнего. Дрезина оживает.', 'Four hundred turns and not one too many. The trolley comes alive.' }, no = say({ 'Обмотка дымит. Часть электроники пропала.', 'The winding smokes. Some electronics are lost.' }, nil, function() G.take('elec', 2) end) },
        { t = { 'Уйти', 'Leave' } } } } end
      if not ready() then return say { 'Дрезина готова, но стрелки ведут в тупик. Одна в башне, другая в яме.', 'The trolley is ready but the points lead to a dead end. One is in the tower, one in the pit.' } end
      return { t = G.is('pact_mil') and { 'Путь свободен до самой Конечной.', 'The track is clear all the way to Last Station.' } or { 'Путь свободен до самой Конечной. На Казарменной так и ждут приказа: с военными линия была бы целой.', 'The track is clear all the way to Last Station. At Kazarmennaya they still wait for an order: with the soldiers the line would be whole.' }, o = {
        { t = { 'Поехали', 'Let us go' }, f = function() G.set('done_depo'); G.diary('depo') end, to = function() return { exit = { exit = 'konechnaya', at = 'A', ride = true } } end }, { t = { 'Ещё не всё', 'Not yet' } } } }
    end },
    S = { wall = 'switch', label = { 'Стрелка', 'Points' }, act = Kit.levers('lv', { { 'Путь 1', 'Track 1' }, { 'Путь 2', 'Track 2' }, { 'Путь 3', 'Track 3' } }, { 2, 2, 3 }, { 'Рычаги трёх путей. На каждом мелом нацарапаны чёрточки.', 'Levers of three tracks. Chalk ticks on each.' }, function() return say { 'Далеко внизу лязгает железо. Первая стрелка встала.', 'Iron clangs far below. The first points are set.' } end) },
    N = { text = { 'Мелом на доске: «Чтобы на Конечную: второй, ещё раз второй, потом третий. И не дёргай первый, он к сирене подключён. Дед».', 'Chalk on a board: "For Last Station: second, second again, then third. And do not pull the first, it is wired to the siren. Grandad."' } },
    W = { wall = 'valve', label = { 'Стрелка', 'Points' }, act = function(i) P.st.used[P.K[i]] = true; Kit.noise(99); return say { 'Ручной привод идёт тяжело и громко. Вторая стрелка встала. Где-то проснулись.', 'The manual drive is heavy and loud. The second points are set. Something has woken up.' } end, once = true },
    R = { foe = 'shram', when = function() return not G.is('shram') end, fall = function(how) G.set('shram', how == 'kill' and 'dead' or 'left'); G.diary('shram') end },
    X = { npc = 'shram', when = function() return G.is('shram') == 'left' end, talk = function()
      if P.st.paid then return say { '«Иди уже. Пока я добрый».', '"Go already. While I am kind."' } end
      return { who = 'shram', t = { 'Шрам сидит у печки без оружия. «А, ты. Мог{|ла} стрелять и не стал{|а}. Я такое помню дольше, чем обиды».', 'Scar sits by the stove without a gun. "Ah, you. You could have shot me and did not. I remember that longer than grudges."' }, o = {
        { t = { 'Рыжий жив, на Заречной', 'Red is alive, at Zarechnaya' }, c = function() return G.is('friend') end, f = function() P.st.paid = true; G.count('kept'); G.set('shram_ally'); if not G.is('trolley') and not G.has('coil', 1) then G.give('coil', 1) else G.give('a7', 8) end; G.give('medkit', 1) end, to = say { 'Он долго смотрит в огонь. Это его брат. Потом отдаёт то, за чем ты пришёл.', 'He looks into the fire for a long time. That is his brother. Then he gives you what you came for.' } },
        { t = { 'Мне нужен проезд', 'I need to pass' }, f = function() P.st.paid = true; G.give('a9', 12) end, to = say { '«Проезжай. И патроны возьми, там слепой в тупике».', '"Pass. And take some rounds, there is a blind one in the dead end."' } } } }
    end },
  },
  first = function() if G.is('shram') == 'dead' then G.say { 'На стене свежая надпись: «За Шрама»', 'A fresh line on the wall: "For Scar"' }; local st = P.st; st.foes[#st.foes + 1] = { k = 'raider', i = P.letter('D') - 6, hp = 9, al = 0, c = '?' }; st.foes[#st.foes + 1] = { k = 'raider', i = P.letter('D') + 3 + P.m.w * 2, hp = 9, al = 0, c = '?' } end end,
}
