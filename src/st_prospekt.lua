local G, P, Kit = require('game'), require('place'), require('kit')
local B = require('base')
local say = Kit.say
return {
  name = { 'Проспект', 'The Avenue' }, walls = { 'house', 'brick', 'metal' }, ceil = function(x, y) local f = P.m.floor[P.i(x, y)]; return (f == 'wood' or f == 'conc') and 'ceil' or 'sky' end, outside = true, start = 'A',
  about = { 'Поверхность. Воздуха нет, только фильтры. Зато есть небо.', 'The surface. No air but the filters. There is a sky, though.' },
  goal = function() return P.is_open('D') and { 'Вход в Депо открыт, это на востоке', 'The Depot entrance is open, in the east' } or G.has('key', 1) and { 'Ключ у тебя. Вход в Депо на востоке', 'You have the key. The Depot entrance is in the east' } or { 'Дойди до входа в Депо на востоке. Береги фильтр', 'Reach the Depot entrance in the east. Watch the filter' } end,
  rooms = { { 'Проспект', 'The Avenue' }, { 'Аптека', 'Pharmacy' }, { 'Гастроном', 'Grocery' }, { 'Квартира 17', 'Flat 17' }, { 'Библиотека', 'The library' }, { 'Сквер', 'The square' }, { 'Будка дежурного', 'Warden\'s booth' }, { 'Подворотня', 'Gateway' } },
  plan = [[
HHHHHHHHHHHHHHHHHHHHHHHHHHHHHHHH
HHHHHH%%x%%%HHHHH%s%%s%%HHHHHHHH
HHHHHHx,2,,%HHHHH%|,3,,%HHHHHHHH
HHHHHH%,,c,%HHHHH%,,,c,%HH;<;;;H
HHHHHH%%+%%%HHHHH%%%+%%%HH;t;}<H
H-----------------------------;H
H---/-?----{<----(-----d--}--6;H
A---------------------------;h;H
H1-------------d--------------;H
H---a---{<-----------)----t<?-;H
H------------------------------H
HHHHH---HHHHHHHHHHH---HHHHHHHHHH
%y%yy---%@__V%HHHHH---HHHHHHHHHH
%_5__---+_4__%HHHHH---------d--H
y_Bu_+--%_q*_%HHHHHHHHH--------H
%____%--%%%%%%HHHHHHHHH---(----H
%yy%y%------8---m-------F--F---H
HHHHHH------------------F-%%%%%%
HHHHHHHHHHHHHHHH-----/---+,7,,k%
HHHHHHHHHHHHHHHHH--------%,N,,C%
HHHHHHHHHHHHHHHHHHH---HHH%%%%%%%
HHHHHHHHHHHHHHHHHHHHDHHHHHHHHHHH
HHHHHHHHHHHHHHHHHHHHEHHHHHHHHHHH
]],
  ents = {
    A = { exit = 'home', look = 'metal', label = { 'Вниз', 'Down' } },
    E = { exit = 'depo', at = 'A', look = 'gate', label = { 'Вниз', 'Down' } },
    D = { door = true, look = 'locked', key = 'depo_key', hard = 3, text = { 'Решётка входа в Депо. Замок целый, рядом указатель: «Ключ у дежурного, будка за сквером».', 'The grating of the Depot entrance. The lock is whole, a sign reads: "Key with the warden, booth behind the square."' } },
    C = { prop = 'crate', loot = { { 'key', 1 }, { 'filter', 2 }, { 'a7', 4 } }, get = function() G.set('depo_key') end },
    N = { text = { 'Дневник дежурного: «Седьмой день. Кто-то ходит в библиотеку и выносит книги. Не мародёр, складывает по порядку. Восьмой день. Небо красивое. Обидно».', 'Warden\'s diary: "Day seven. Someone goes to the library and carries out books. Not a looter, puts them in order. Day eight. The sky is beautiful. A shame."' } },
    V = { npc = 'folk2', when = function() return false end, talk = say { '', '' } },
    B = { prop = 'table', label = { 'Стол', 'Desk' }, act = function(i)
      if P.st.used[P.K[i]] then return say { 'Пыль и формуляры.', 'Dust and library cards.' } end
      P.st.used[P.K[i]] = true; G.give('book', 3); G.count('books', 3); G.xp('talk', 4); G.set('cards'); G.diary('library')
      return say({ 'Стол Глеба Петровича. Очки в футляре, чай превратился в камень. Последний формуляр: «Вера С., Конечная. Продлить». Так вот кто.', 'Gleb Petrovich\'s desk. Glasses in a case, the tea turned to stone. The last library card: "Vera S., Konechnaya. Renew." So that is who.' }, 'c_library')
    end },
    q = { prop = 'bed', label = { 'Комната', 'Room' }, act = function(i)
      if P.st.used[P.K[i]] then return say { 'Детская кровать застелена.', 'The child\'s bed is made.' } end
      P.st.used[P.K[i]] = true; G.give('toy', 1); G.set('letter'); G.diary('letter')
      return say { 'Детская кровать, рисунки трамваев. На столе записка: «Тася, я пошла тебя искать. Если вернёшься первой, ешь суп. Мама». Рядом заводной трамвай.', 'A child\'s bed, drawings of trams. A note on the table: "Tasya, I went to look for you. If you are back first, eat the soup. Mum." A wind-up tram beside it.' }
    end },
    m = { foe = 'raider' },
  },
}
