local G, P, Kit = require('game'), require('place'), require('kit')
local say = Kit.say
return {
  name = { 'Заречная', 'Zarechnaya' }, walls = { 'dark', 'brick', 'metal' }, ceil = 'vault', start = 'A',
  goal = function()
    if not G.is('rubble') then return { 'Осмотри тоннель на востоке', 'Look at the tunnel in the east' } end
    if not (P.used('Q') and P.used('S') or P.st.way) then return { 'Тоннель завален. Подними лифт аварийного выхода: мотор и рубильник', 'The tunnel is blocked. Raise the emergency lift: motor and switch' } end
    return G.has('mask', 1) and { 'Надень противогаз и выходи наверх, лифт на севере', 'Put on the mask and go up, the lift is in the north' } or { 'Наверх нельзя без противогаза. Он бывает у садовника на Ботанической', 'No going up without a gas mask. The gardener at Botanicheskaya has one' }
  end,
  rel = { [1] = 'fish', [5] = 'train', [3] = 'clock', [6] = 'book' },
  rooms = { { 'Тёмная платформа', 'Dark platform' }, { 'Аварийный выход', 'Emergency exit' }, { 'Стоянка ушедших', 'Camp of the departed' }, { 'Лифтовая', 'Lift motor room' }, { 'Тоннель к Депо', 'Tunnel to the Depot' }, { 'Архив', 'Archive' }, { 'Сухой колодец', 'Dry well' } },
  plan = [[
#############E################
#__y__y#%%%%,2,%%%%%#,,,,,,,,#
#__6___#%%%%,,,%%%%%#,,q,3Bi,#
y__u___+,,,,,,,,,,,,+,,,,,,W,#
#______#,,,,,,,,,,,,#,q,,,N,,#
####+###%%%%+%%%%%%%####+#####
#============================#
#..o....o....o....o....o..,,,$
A...1........l............,5,$
#..o....o....o....o....o..,,,$
#============================#
####+######+#####!###+########
#,,,,,,#,,,,,,,#,,,#,,,,,,,,,#
#,4,,,,L,,,,,,,#,7,#,,,,,,c,,#
#,Q,,,,#,,l,,,,#,C,#,,b,,,,,,k
#,,,,,,#,,,,,,,#####,,,,,r,,,#
###S#p##,,,,,,,,,,,+,,,,,,,,,#
#######%%%%%%%%%%%%%##########
]],
  ents = {
    B = { gun = 'flare', c = 70, n = 1 },
    c = { prop = 'crate', loot = 'tech' },
    A = { exit = 'home' },
    E = { exit = 'prospekt', at = 'A', look = 'gate', label = { 'Наверх', 'Up' }, need = function() return (P.used('Q') and P.used('S') or P.st.way) and G.has('mask', 1) and (G.S.hero.air>0 or G.has('filter',1)) end, ways = {
      Kit.way('force', 4, { 'Поднять клеть на руках', 'Haul the cage up by hand' }, function() P.st.way = true; G.set('done_zarechnaya'); G.diary('zarechnaya') end, { 'Цепь режет ладони. Сорок рывков, и клеть встаёт на место. Тихо, ни один слухач не проснулся.', 'The chain cuts your palms. Forty pulls and the cage is in place. Quiet: not one listener has woken.' }),
      Kit.way('mech', 4, { 'Снять тормоз, пустить противовес', 'Release the brake, use the counterweight' }, function() P.st.way = true; G.set('done_zarechnaya'); G.diary('zarechnaya') end, { 'Противовес уходит вниз, клеть вверх. Мотор тут был не нужен.', 'The counterweight goes down, the cage goes up. The motor was never needed.' }) },
      no = function() return not G.has('mask', 1) and { 'Наверху нечем дышать. Нужен противогаз', 'There is nothing to breathe up there. You need a gas mask' } or G.S.hero.air<=0 and not G.has('filter',1) and {'Замени фильтр','Replace the filter'} or { 'Лифт стоит. Нужны мотор и рубильник в лифтовой', 'The lift is dead. It needs the motor and the switch in the motor room' } end },
    Q = { prop = 'genset', label = { 'Мотор', 'Motor' }, act = Kit.machine({ 'Мотор лифта. Щётки стёрты, обмотка цела.', 'The lift motor. The brushes are worn, the winding is whole.' }, 2, 6) },
    S = { wall = 'switch', label = { 'Рубильник', 'Switch' }, act = function(i)
      if not P.used('Q') then return say { 'Рубильник ходит вхолостую. Мотор мёртв.', 'The switch moves freely. The motor is dead.' } end
      if P.st.used[P.K[i]] then return end
      P.st.used[P.K[i]] = true; Kit.noise(99); G.set('done_zarechnaya'); G.diary('zarechnaya')
      return say { 'Лифт ползёт вверх с воем на всю станцию. Из темноты отвечают.', 'The lift crawls up howling across the station. Something in the dark answers.' }
    end },
    N = { text = { 'Записка, прижатая кружкой: «Мы идём на Голос. Нас было шестеро. Кто найдёт кассету, послушайте: она читает так, будто знает каждого».', 'A note under a mug: "We are following the Voice. There were six of us. Whoever finds the tape, listen: she reads as if she knows each of us."' } },
    W = { npc = 'folk', pose = '_sit', when = function() return not P.st.wounded end, talk = function()
      return { who = 'folk', t = { 'Раненый у стены. Чужая форма, перевязан тряпкой. «Не стреляй. Я от Шрама ушёл. Мне бы воды».', 'A wounded man by the wall, in a stranger\'s uniform, bandaged with a rag. "Do not shoot. I left Scar. Some water, please."' }, o = {
        { t = { 'Перевязать и напоить', 'Bandage him and give water' }, c = function() return G.has('bandage', 1) or G.has('medkit', 1) end, f = function() if not G.take('bandage') then G.take('medkit') end; P.st.wounded = true; G.count('helped', 2); G.count('spared'); G.give('tape', 1); G.set('friend'); G.diary('tape') end, to = say { 'Он суёт тебе кассету. «С ней я и дошёл. В Депо скажи, что Рыжий жив. Там есть кому сказать».', 'He hands you a tape. "It got me this far. At the Depot, say that Red is alive. There is someone to tell."' } },
        { t = { 'Обыскать его', 'Search him' }, f = function() P.st.wounded = true; G.count('cruel', 2); G.give('a9', 10); G.give('tape', 1); G.diary('tape') end, to = say { 'Он не мешает. Только смотрит. Кассета и горсть патронов.', 'He does not stop you. He only looks. A tape and a handful of cartridges.' } },
        { t = { 'Уйти', 'Leave' } } } }
    end },
    C = { prop = 'crate', loot = { { 'lever', 6, 68 }, { 'filter', 3 }, { 'elec', 4 }, { 'a7', 5 }, { 'medkit', 1 } } },
  },
  turn = function()
    local _, room = require('raid').room()
    if not G.is('rubble') and P.xy(require('raid').me()) >= 25 then
      G.set('rubble'); G.set('need_coil'); G.diary('rubble')
      return say({ 'Свод лежит на рельсах. Бетон, глина, чей-то сапог. Дороги нет. Остаётся одно: наверх, по улице, до следующего входа.', 'The vault lies on the rails. Concrete, clay, somebody\'s boot. No way through. One thing is left: up and along the street to the next entrance.' }, 'c_rubble')
    end
  end,
}
