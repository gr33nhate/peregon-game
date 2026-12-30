-- Comics, the diary, help and the last pages. Every text is a pair { Russian, English }.
local G, B = require('game'), require('base')
local T = {}
T.INTRO = {
  { 'c_news', { 'Газета лежала на каждом столе. Все читали и говорили о погоде.', 'The newspaper lay on every table. Everyone read it and talked about the weather.' } },
  { 'c_siren', { 'Сирену проверяли по средам. Был вторник.', 'They tested the siren on Wednesdays. It was Tuesday.' } },
  { 'c_street', { 'Ты выш{ел|ла} на улицу. До метро двести метров.', 'You went out into the street. Two hundred metres to the metro.' } },
}
T.GATES = {
  { 'c_gate1', { 'Тридцать тонн стали сдвинулись с места.', 'Thirty tons of steel began to move.' } },
  { 'c_gate2', { 'В щель успели сунуть руку. Потом убрали.', 'Someone put a hand into the gap. Then took it back.' } },
  { 'c_gate3', { 'И стало слышно, сколько нас. Мало.', 'And then we heard how many of us there were. Few.' } },
  { 'c_weeks', { 'Прошло шесть недель.\nНаверх нельзя. Воду даёт старый фильтр, свет даёт старый генератор, а по вечерам в служебном телефоне кто-то читает вслух. Читал. Вчера Голос оборвался на полуслове.', 'Six weeks went by.\nNo way up. An old filter gives water, an old generator gives light, and in the evenings someone reads aloud on the service telephone. Used to. Yesterday the Voice broke off in the middle of a word.' } },
}
T.CITY = { { 'c_city', { 'Небо было на месте. Ты забыл{|а}, какое оно большое.', 'The sky was still there. You had forgotten how big it is.' } } }
T.RIDE = { { 'c_ride', { 'Дрезина шла сквозь темноту, и колёса считали стыки. На каждой станции кто-то зажигал лампу.', 'The trolley ran through the dark and the wheels counted the joints. At every station someone lit a lamp.' } } }
T.ENDS = {
  line = { 'c_end_line', { 'В полночь зазвонили все телефоны сразу. Клиническая. Казарменная. Узловая. Библиотечная. Вера сняла трубку и сказала: «Конечная слушает».', 'At midnight all the telephones rang at once. Klinicheskaya. Kazarmennaya. Uzlovaya. Bibliotechnaya. Vera picked up and said: "Konechnaya is listening."' } },
  home = { 'c_end_home', { 'Веру встречала вся платформа. Глеб Петрович вынес книгу, которую ждал назад. Она вынула из неё закладку и села читать дальше.', 'The whole platform came out to meet Vera. Gleb Petrovich brought out the book he had been waiting for. She took out the bookmark and went on reading.' } },
  quiet = { 'c_end_quiet', { 'Ты вернул{ся один|ась одна} и сел{|а} к телефону. В трубке было пусто. Ты открыл{|а} книгу и начал{|а} читать. Где-то далеко постучали по трубе.', 'You came back alone and sat down by the telephone. The line was empty. You opened a book and began to read. Somewhere far away someone knocked on a pipe.' } },
}
T.END_NAME = { line = { 'Линия', 'The Line' }, home = { 'Дом', 'Home' }, quiet = { 'Тишина', 'Quiet' } }

-- what is known of a station before one goes there: here, so that the map of the line need not load the stations
T.ABOUT = {
  arsenal = { 'Склад оружия, который замолчал. Теперь там банда Шрама.', 'An armoury that fell silent. Scar\'s gang holds it now.' },
  botanika = { 'Станция-огород. Один садовник, сто грядок и что-то живое в дальней теплице.', 'A garden station. One gardener, a hundred beds and something alive in the far greenhouse.' },
  depo = { 'Мёртвые поезда и одна дрезина с мотором. Если найти к ней катушку.', 'Dead trains and one motor trolley. If you find a coil for it.' },
  kazarma = { 'Военные с первого дня ждут приказа. Приказа нет, а порядок есть.', 'Since the first day the soldiers have been waiting for an order. There is no order, but there is discipline.' },
  klinika = { 'Врачи никого не впускают. За стеклом кашляют дети.', 'The medics let nobody in. Children are coughing behind the glass.' },
  konechnaya = { 'Здесь кто-то читал вслух каждый вечер.', 'Someone read aloud here every evening.' },
  prospekt = { 'Поверхность. Воздуха нет, только фильтры. За сквером спуск к военным.', 'The surface. No air but the filters. The military gate is past the square.' },
  rechnaya = { 'Половина станции под водой. Из насосной кто-то стучит по трубе.', 'Half the station is under water. Someone is knocking on a pipe in the pump room.' },
  sklad = { 'Соседи ушли, склады остались. Там еда, детали и, говорят, оружие дежурного.', 'The neighbours left, the stores stayed. Food, parts and, they say, the duty officer\'s gun.' },
  uzlovaya = { 'Рынок на перекрёстке линий. Здесь торгуют, врут и знают всё обо всех.', 'A market where the lines cross. They trade, lie and know all about everyone.' },
  zarechnaya = { 'Тёмная станция на краю карты. Туда ушли те, кто искал Голос.', 'A dark station at the edge of the map. Those who went looking for the Voice came this way.' },
}
local D = {
  dog = { 'Пёс идёт следом. Назвали Гайкой', 'The dog follows. We called it Rivet' }, sklad = { 'Складская снова со светом', 'Skladskaya has light again' }, rechnaya = { 'Спас{|ла} Анну из затопленной насосной', 'Saved Anna from the flooded pump room' }, pass = { 'Фома дал пропуск на ветки', 'Foma gave me the pass' },
  klinika = { 'У врачей снова есть воздух', 'The medics have air again' }, serum = { 'Дети на Клинической будут жить', 'The children at Klinicheskaya will live' }, mask = { 'У меня есть противогаз', 'I have a gas mask' }, moss = { 'Светящийся мох в склянке', 'Glowing moss in a vial' }, kazarma = { 'Корнев пропустил на Арсенальную', 'Kornev let me through to Arsenalnaya' },
  orders = { 'Военные получили свой приказ', 'The soldiers got their order' }, arsenal = { 'Наш{ёл|ла} пакет в сейфе Арсенала', 'Found the packet in the Arsenal safe' }, shram = { 'Встретил{ся|ась} со Шрамом', 'Met Scar' }, rubble = { 'Тоннель завален. Дальше только по улице', 'The tunnel is blocked. Only the street is left' }, zarechnaya = { 'Лифт наверх работает', 'The lift to the surface works' },
  tape = { 'Кассета с Голосом', 'A tape of the Voice' }, library = { 'Голос это Вера С. с Конечной', 'The Voice is Vera S. of Konechnaya' }, letter = { 'Записка для Таси', 'A note for Tasya' }, trolley = { 'Дрезина на ходу', 'The trolley runs' }, depo = { 'Еду на Конечную', 'On the way to Konechnaya' }, fallen = { 'Меня принесли домой без сознания', 'They carried me home unconscious' }, ['end'] = { 'Дош{ёл|ла}', 'I made it' },
}
function T.diary(k)
  local a, b = k:match('^(%l+):(%w+)$')
  if a == 'join' then return G.L({ '{n} теперь с нами', '{n} is with us now' }, { n = B.name(b) })
  elseif a == 'dead' then return G.L({ 'Похоронили: {n}', 'We buried {n}' }, { n = B.name(b) })
  elseif a == 'left' then return G.L({ 'Больше не с нами: {n}', '{n} has left us' }, { n = B.name(b) })
  elseif a == 'built' then return G.L({ 'Улучшили: {n}', 'Improved: {n}' }, { n = B.MOD[b][1] })
  elseif a then return G.L({ '{n}: уровень {k}', '{n}: level {k}' }, { n = G.SKILL[a], k = b }) end
  return D[k] and G.L(D[k]) or k
end

T.HELP = {
  { { 'Цель', 'The aim' }, { 'Найди, кто читал по телефону, и доберись до Конечной. База должна жить: каждая вылазка это день, за день люди едят и пьют.\nНа станции не нужно убивать всех. Найди нужное и иди дальше или вернись домой теми же воротами.', 'Find out who was reading on the telephone and reach Konechnaya. The base must live: every trip is a day, and people eat and drink.\nYou need not kill everyone at a station. Find what you need and go on, or return home by the same gate.' } },
  { { 'Вылазка', 'A trip' }, { 'Один шаг, один выстрел, одно действие это ход. Потом ходят враги. Поворот бесплатный.\nСтрока под картинкой говорит, что враг сделает: «целится» значит, что пора уйти с линии. Ящик закрывает от выстрела.\n«Прицел» точнее, но тратит лишний ход. «Вещи»: всё, что у тебя с собой, вместе с оружием.', 'One step, one shot, one action is a turn. Then the enemies move. Turning is free.\nThe line under the picture tells what the enemy is about to do: "takes aim" means leave the line of fire. A crate stops a shot.\n"Aim" is more accurate but takes one more turn. "Things" holds all you carry, weapons too.' } },
  { { 'Преграды и улица', 'Obstacles and streets' }, { 'Нож рубит дерево. На металле и бетоне останутся царапины. Кувалда ломает ограды и треснувшие стены. Ищи её во дворе Складской.\nДля выхода по лестнице нужны противогаз и фильтр. Во дворах ищи записки с тайниками.', 'Cut wood with the knife. It only scratches metal and concrete. The hammer in the warehouse yard breaks fences and cracked walls.\nBring a mask and filter to climb the stairs. Search the yards for notes about buried supplies.' } },
  { { 'Герой', 'The hero' }, { 'Нож учит силе: удар тяжелее, здоровья больше, двери поддаются. Ружья учат стрельбе. Ремонт учит механике, люди учат разговору. На уровнях 2, 4 и 6 выбираешь черту.\nЧай и кресло в библиотеке до завтра облегчают все проверки.\nИгра считает всё: выстрелы, помощь, ложь. От этого меняются события, цены и конец.', 'The knife teaches strength: heavier blows, more health, doors give way. Guns teach shooting. Repairs teach mechanics, people teach talking. At levels 2, 4 and 6 you choose a perk.\nTea and the library armchair make every check easier until tomorrow.\nThe game counts everything: shots, help, lies. Events, prices and the ending change with it.' } },
  { { 'База', 'The base' }, { 'Нажми на место, чтобы чинить, улучшать и ставить человека на работу. У каждого своё ремесло и свой характер.\nЛюди без места ищут детали в тоннелях.\nНастроение падает от голода и темноты. Если оно ниже 30, людям терпеть день. Потом они бросают работу и уходят, а потом бунт. О каждом шаге предупредят утром.\nПеред вылазкой собери рюкзак: что взял, того нет на складе.', 'Press a place to repair it, improve it or give someone the job. Everyone has a trade and a temper. Those without a job look for parts in the tunnels.\nMorale falls from hunger and darkness. Below 30 people bear it for a day. Then they stop working and leave, and then they riot. Every step is announced in the morning.\nPack the backpack before a trip: what you take is not in the store.' } },
}

-- the first page of the help on a reader without touch
T.KEYS = { { 'Кнопки', 'Keys' }, { 'Стрелки двигают рамку, OK нажимает то, что в рамке.\nНа вылазке стрелки водят героя. OK стреляет или бьёт, если перед тобой враг, а если нет, делает то, что написано на кнопке с ладонью.\n«Назад» на вылазке включает рамку: ею выбирают карту, вещи, нож, меню. Ещё раз «Назад», и стрелки снова водят героя.', 'The arrows move the frame, OK presses what is in it.\nOn a trip the arrows walk. OK shoots or strikes when an enemy is ahead of you, and does what is written on the button with the hand when there is none.\nOn a trip Back turns the frame on: choose the map, the bag, the knife or the menu with it. Press Back again and the arrows walk.' } }
function T.goal() -- where to go now and why; sometimes two stations will do
  local f = G.S.fl
  if G.has('serum', 1) and not f.pact_med and not f.serum_sold then return { 'klinika' }, { 'Сыворотка у тебя. Дети на Клинической ждут.', 'You have the serum. The children at Klinicheskaya are waiting.' } end
  if G.has('orders', 1) and not f.pact_mil then return { 'kazarma' }, { 'Приказ у тебя. Отдай его Корневу.', 'You have the order. Give it to Kornev.' } end
  if not f.done_sklad then return { 'sklad' }, { 'Там еда, детали и дорога дальше.', 'Food, parts and the way on.' } end
  if not f.done_rechnaya then return { 'rechnaya' }, { 'Кто-то стучит из насосной. Он знает фильтры.', 'Someone is knocking in the pump room. They know filters.' } end
  if not f.pass then return { 'uzlovaya' }, { 'Фома даёт пропуск к врачам.', 'Foma gives a pass to the clinic.' } end
  if not G.has('mask', 1) and not f.done_zarechnaya then
    if f.done_klinika and not f.rubble then return f.moss and { 'zarechnaya' } or { 'botanika' }, f.moss and { 'Туда ушли те, кто искал Голос.', 'Those who looked for the Voice went there.' } or { 'Детям нужна сыворотка. Садовник знает, из чего её варят.', 'The children need serum. The gardener knows what it is made of.' } end
    if f.done_klinika then return { 'botanika' }, { 'У садовника есть противогаз. Без него наверх нельзя.', 'The gardener has a gas mask. There is no going up without one.' } end
    if f.done_kazarma then return { 'arsenal' }, { 'Там лежит противогаз. Без него наверх нельзя.', 'A gas mask lies there. There is no going up without one.' } end
    return { 'klinika' }, { 'Помоги врачам. Без них дальше не пускают.', 'Help the medics. Nobody goes further without them.' }
  end
  if not f.done_zarechnaya then return { 'zarechnaya' }, f.rubble and { 'Тоннель завален, но там есть лифт наверх.', 'The tunnel is blocked but there is a lift to the surface.' } or { 'Туда ушли те, кто искал Голос.', 'Those who looked for the Voice went there.' } end
  if not f.been_depo then return G.has('mask', 1) and { 'prospekt' } or { 'botanika', 'arsenal' }, G.has('mask', 1) and { 'По улице до входа в Депо. Возьми фильтры.', 'Along the street to the Depot. Take filters.' } or { 'Наверх нельзя без противогаза.', 'You cannot go up without a gas mask.' } end
  if not f.trolley and not G.has('coil', 1) and G.lvl('mech') < 4 then return { 'arsenal', 'uzlovaya' }, { 'Дрезине нужна катушка: ящик в Арсенале или лавка Фомы.', 'The trolley needs a coil: a crate in the Arsenal or Foma\'s shop.' } end
  local more = not f.pact_mil and (f.done_kazarma and 'arsenal' or 'kazarma') or not f.pact_med and not f.serum_sold and (f.moss and 'klinika' or 'botanika') or nil -- the whole line needs both pacts
  local also = not f.pact_mil and { 'Военные всё ещё ждут приказа.', 'The soldiers are still waiting for an order.' } or { 'Детям на Клинической нужна сыворотка.', 'The children at Klinicheskaya need serum.' }
  local function with(a, t) return more and { a, more } or { a }, more and { '{a} {b}', '{a} {b}', p = { a = t, b = also } } or t end
  if not f.done_depo then return with('depo', { 'Почини дрезину и переведи стрелки.', 'Fix the trolley and set the points.' }) end
  return with('konechnaya', { 'Голос ждёт на Конечной.', 'The Voice is waiting at Konechnaya.' })
end

function T.last(k) -- the last page; the home without Gleb Petrovich is another one
  if k == 'home' and not B.here('gleb') then return { 'c_end_home', { 'Веру встречала вся платформа. Книгу, которую ждал назад Глеб Петрович, она поставила на его полку. Потом вынула закладку и села читать дальше.', 'The whole platform came out to meet Vera. She put the book Gleb Petrovich had been waiting for on his shelf. Then she took out the bookmark and went on reading.' } } end
  return T.ENDS[k]
end
function T.epilogue() -- lines about everyone, drawn from what has happened
  local S, out = G.S, {}
  local function add(t, p) out[#out + 1] = G.L(t, p) end
  local f = S.fl
  if B.here('tasya') then
    if f.letter and not f.letter_given then add { 'Записка с детским рисунком так и лежит у тебя в кармане. Тася однажды спросит.', 'The note with a child\'s drawing is still in your pocket. One day Tasya will ask.' }
    elseif f.letter then add { 'Тася прочла мамину записку сама. Потом попросила научить её читать вслух так, чтобы было слышно далеко.', 'Tasya read her mother\'s note by herself. Then she asked to be taught to read aloud so that it carries far.' }
    else add { 'Тася подросла на два сантиметра. Отметку сделали на колонне, рядом с картой линий.', 'Tasya has grown two centimetres. The mark is on the column next to the map of the lines.' } end
  end
  if B.here('rita') then add { 'Рита выгоняет из лазарета здоровых. Их стало больше, и она этим недовольна.', 'Rita throws the healthy out of the clinic. There are more of them now and she is displeased.' } end
  if B.here('lev') then add { 'Лёва варит суп на три станции. Рецепт он унесёт с собой, а кастрюлю оставит.', 'Lyova cooks soup for three stations. He will take the recipe with him and leave the pot.' } end
  if B.here('sych') then add { 'Сычёв снова стоит на посту. Теперь он знает, кого охраняет.', 'Sychov stands guard again. Now he knows whom he is guarding.' } end
  if B.here('zhuk') then add { 'Жук больше не ворует. Почти. Он носит письма между станциями и знает их наизусть.', 'Beetle no longer steals. Almost. He carries letters between the stations and knows them by heart.' } elseif f.zhuk == 'robbed' then add { 'Мальчишку с банкой больше никто не видел.', 'Nobody ever saw the boy with the can again.' } end
  if B.here('anna') then add { 'Анна починила фильтр, потом второй, потом научила Марка. Вода теперь пахнет водой.', 'Anna mended the filter, then another, then taught Mark. The water smells of water now.' } end
  if f.pact_med then add { 'Девять детей на Клинической спорят, чья койка у окна. Окно нарисовано.', 'Nine children at Klinicheskaya argue about whose bunk is by the window. The window is a drawing.' } elseif f.serum_sold then add { 'На Клинической о тебе говорят ровно: «Был{|а}. Продал{|а}».', 'At Klinicheskaya they speak of you evenly: "He came. He sold."' } end
  if f.pact_mil then add { 'Корнев подписал второй приказ сам. В нём одно слово: «Помогать».', 'Kornev signed the second order himself. It has one word: "Help."' } elseif f.kaz == 'lie' then add { 'На Казарменной до сих пор хранят поддельный приказ под стеклом. Никто не признался, что понял.', 'At Kazarmennaya they still keep the forged order under glass. Nobody admits to having seen through it.' } end
  if f.shram_ally then add { 'Шрам и Рыжий держат переезд в Депо. Проезд бесплатный, но разговор обязателен.', 'Scar and Red keep the crossing at the Depot. The passage is free but you must stay for a talk.' } elseif f.shram == 'dead' then add { 'В Депо на стене осталась надпись. Её никто не стёр, и ты тоже.', 'The writing on the Depot wall is still there. Nobody has wiped it off, and neither have you.' } end
  if f.garden then add { 'На «Библиотечной» взошёл первый помидор. Его делили на всех ножом, с которого всё начиналось.', 'The first tomato has ripened at Bibliotechnaya. It was shared among everyone with the knife you started with.' } end
  if f.dogpal then add { 'Гайка спит поперёк прохода. Перешагивают все, даже врачи.', 'Rivet sleeps across the aisle. Everyone steps over, even the medics.' } end
  if G.cnt('dead') > 0 then add({ 'На колонне вырезано имён: {n}. Их читают вслух раз в год.', 'Names carved on the column: {n}. They are read aloud once a year.' }, { n = G.cnt('dead') }) end
  local m = G.trait('mercy')
  if m >= 25 then add { 'О тебе говорят: {тот, кто|та, что} сначала спрашивал{|а}.', 'They say of you: the one who asked first.' } elseif m <= -25 then add { 'О тебе говорят тихо, и замолкают, когда ты входишь.', 'They speak of you quietly and stop when you come in.' } else add { 'О тебе спорят. Наверное, это и есть живой человек.', 'They argue about you. Perhaps that is what a living person is.' } end
  return out
end
return T
