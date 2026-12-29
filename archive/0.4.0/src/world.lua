-- The map and what stands on it. art/render.py reads GRID from this file too: change it here only.
-- '#' wall, '.' floor, 'D' door, 'G' the gate with the line telephone. x and y start at 0, north is up.
local W = {}

W.GRID = {
  "###############",
  "#...###...#...#",
  "#...D.........#",
  "#...###.#.#...#",
  "#######.#.#####",
  "#.......#....G#",
  "###.###.#####.#",
  "#.#.#...###...#",
  "#...#...D.....#",
  "#.#...#####...#",
  "###############",
}
W.w, W.h = 15, 11
W.start = { x = 1, y = 5, d = 2 }
W.board = { x = 12, y = 9, d = 3 } -- stand here and face south to reach the switchboard

-- directions: 1 north, 2 east, 3 south, 4 west
W.DX, W.DY = { 0, 1, 0, -1 }, { -1, 0, 1, 0 }

function W.key(x, y) return y * W.w + x + 1 end
function W.cell(x, y)
  if x < 0 or y < 0 or x >= W.w or y >= W.h then return '#' end
  return W.GRID[y + 1]:sub(x + 1, x + 1)
end

-- the same map by keys: true where one can walk, 'D' at the doors
W.open = {}
for y = 0, W.h - 1 do for x = 0, W.w - 1 do
  local c = W.cell(x, y)
  if c == '.' then W.open[W.key(x, y)] = true elseif c == 'D' then W.open[W.key(x, y)] = 'D' end
end end

-- 1 station, 2 service passage, 3 duty room, 4 cable hall, 5 pump room, 6 switch room, 7 the post, 8 armoury, 9 store room
function W.area(x, y)
  if y == 5 and x <= 2 then return 1 end
  if x <= 3 and y <= 3 then return 3 end
  if x <= 2 and y >= 7 then return 9 end
  if x >= 10 and y <= 3 then return 8 end
  if x >= 7 and x <= 9 and y <= 4 then return 4 end
  if x >= 5 and x <= 7 and y >= 7 then return 5 end
  if x >= 11 and y >= 7 then return 6 end
  if x >= 9 and y == 5 or x == 13 and y == 6 then return 7 end
  return 2
end

-- pic is the name of the picture on the floor; g a weapon, a the kind of its cartridges, n how many of them
W.items = {
  { id = 'double', kind = 'gun', pic = 'double', g = 3, x = 1, y = 3 },
  { id = 'pump', kind = 'gun', pic = 'pump', g = 4, x = 1, y = 9 },
  { id = 'rifle', kind = 'gun', pic = 'rifle', g = 5, x = 12, y = 1 },
  { id = 'nine1', kind = 'ammo', pic = 'nine', a = 1, n = 6, x = 3, y = 1 },
  { id = 'nine2', kind = 'ammo', pic = 'nine', a = 1, n = 6, x = 11, y = 9 },
  { id = 'shells1', kind = 'ammo', pic = 'shells', a = 2, n = 4, x = 4, y = 9 },
  { id = 'shells2', kind = 'ammo', pic = 'shells', a = 2, n = 4, x = 13, y = 1 },
  { id = 'clip1', kind = 'ammo', pic = 'clip', a = 3, n = 3, x = 13, y = 3 },
  { id = 'medkit', kind = 'medkit', pic = 'medkit', x = 6, y = 7 },
  { id = 'medkit2', kind = 'medkit', pic = 'medkit', x = 1, y = 7 },
  { id = 'note1', kind = 'note', pic = 'note', x = 2, y = 1, n = 1 },
  { id = 'note2', kind = 'note', pic = 'note', x = 8, y = 1, n = 2 },
  { id = 'note3', kind = 'note', pic = 'note', x = 13, y = 9, n = 3 },
}
-- who waits here from the start, and who comes after the call
W.foes = { { 'dog', 10, 8 }, { 'rats', 7, 3 }, { 'rats', 1, 8 }, { 'listener', 12, 3 } }
W.late = { { 'dog', 4, 5 }, { 'guard', 6, 8, 40 } }

return W
