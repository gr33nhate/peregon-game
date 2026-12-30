-- A stair opens into a separate courtyard. Coordinates are zero based.
local G = require('game')
local Y = {}
Y.stairs = {
  sklad={0,9,2,{'Складской двор','Warehouse yard'},'(', 'parts',6},
  rechnaya={0,10,2,{'Набережная','Embankment'},')','filter',2},
  uzlovaya={0,9,2,{'Рыночная площадь','Market square'},'a','token',12},
  klinika={1,5,3,{'Двор скорой помощи','Ambulance bay'},'/','medkit',2},
  botanika={0,7,2,{'Зимний сад','Winter garden'},'(','meds',4},
  kazarma={0,7,2,{'Блокпост','Checkpoint'},')','a7',12},
  arsenal={0,9,2,{'Автопарк','Motor pool'},'(','a12',10},
  zarechnaya={0,7,2,{'Старая пристань','Old pier'},'a','elec',5},
  depo={0,11,2,{'Ремонтный двор','Service yard'},')','parts',8},
  konechnaya={0,10,2,{'Площадь часов','Clock square'},'/','tea',3}
}
function Y.add(m)
  local a=Y.stairs[m.id]
  if not a then return end
  local i=a[2]*m.w+a[1]+1
  assert(m.cell[i]==1 and not m.ent[i],m.id)
  m.ent[i]={c='stairs',d={exit='yard_'..m.id, label={'Наверх','Outside'}, stairs=true,
    need=function() return G.has('mask',1) and (G.S.hero.air>0 or G.has('filter',1)) end,
    no=function()
      if not G.has('mask',1) then return {'Для выхода нужен противогаз','You need a gas mask'} end
      return {'Нужен новый фильтр','Bring a fresh filter'}
    end}}
  m.at.stairs=i; m.face[i]='tile+escape'
end
function Y.plan(id)
  local a=assert(Y.stairs[id])
  local wet=id=='rechnaya' or id=='zarechnaya'
  local park=id=='botanika' or id=='konechnaya'
  local rows={
    'HHHHHHHHHHHHHHHHH',
    'H;;<;{;H---H;T;BH',
    'H;;-;--;---H;;;tH',
    'H---F---V--FF-FFH',
    'H-N-F-----------H',
    'H---F-}---<---?-H',
    'H---F-----FF----H',
    'H-?---a---F--c--H',
    'H---<-----F--{--H',
    'H---->---<----Q-H',
    'H--}--------F---H',
    'H-------1-------H',
    'HHHHHHHHAHHHHHHHH'}
  rows[2]=rows[2]:gsub('T',park and '{' or '}')
  rows[4]=rows[4]:gsub('V',a[5])
  if wet then rows[6]='H---F~~~~~<---?-H';rows[7]='H--~~~~~--FF----H'
  elseif park then rows[8]='H-?;{;;;--F--c--H';rows[9]='H;;;<;;---F--{--H'
  elseif a[5]=='(' then rows[7]='H--->>----FF----H'; rows[9]='H---<--(--F--{--H' end
  local clue={'Под кирпичом у северо-восточной стены зарыт ящик. Ищи куст сразу за оградой.','A box lies under a brick by the northeast wall. Look for a bush behind the fence.'}
  if wet or park or a[5]==')' then
    rows[2]=rows[2]:gsub('B',';')
    if wet then
      rows[9]='HB--<-----F--{--H'
      clue={'Ищи под кустом на западе, между урной и водой.','Dig under the western bush between the bin and the water.'}
    elseif park then
      rows[2]='HB;<;{;H---H;{;;H'
      clue={'В самом углу сада на северо-западе растёт сухой куст. Копай там.','Dig under the bush in the northwest corner of the garden.'}
    else
      rows[11]='H--}--------F--BH'
      clue={'У южной стены, к востоку от ограды. Я прикрыл яму ветками.','By the south wall, east of the fence. I covered the pit with twigs.'}
    end
  end
  return {name=a[4], rooms={a[4]}, walls={'house','fence','brick'},
    outside=true,parent=id,ceil='sky',start='A',plan=table.concat(rows,'\n'),
    goal={'Обыщи двор. Спуск в метро на юге.','Search the yard. The stairs are to the south.'},
    ents={
      A={exit=id,at='stairs',look='tile+escape',label={'В метро','Go down'}},
      N={text=clue},
      B={prop='shrub',label={'Раскопать','Dig'},loot={{a[6],a[7]},{'rag',2}},get=function() G.count('secrets') end},
      Q={prop='crate',loot=id=='sklad' and {{'hammer',1},{'filter',1}} or 'tech'},
      c={prop='crate',loot=park and 'food' or wet and 'med' or 'junk'},
    }}
end
return Y
