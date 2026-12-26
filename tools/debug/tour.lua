-- QA tour: one flow per run, played on a loaded scene state, the same presses and shot names on either disc.
-- Run by tools/tour.py (which knows each flow's state): TOUR='<flow>'. RE notes: docs/re/debug.md.
local MONSTERS, PARTY, MON = 0x126E38, 0x12CBF8, 60
local ITEMS, BAG, ITEM = 0x12DB4C, 0x12D7BC, 26
local ALBUM = 0x16C528

local m  -- the game's RAM, fetched again every frame
local function copy(to, from, size) for i = 0, size - 1 do m[to + i] = m[from + i] end end
local function put16(at, v) m[at], m[at + 1] = v % 256, math.floor(v / 256) end
local function wait(n) for _ = 1, n do coroutine.yield() end end
local function tap(key, gap) L.press(key, 5); wait(5 + (gap or 40)) end
local count = 0
-- shots are numbered in play order: 0001_<name>.png
local function shot(name) count = count + 1; L.shot(string.format("%04d_%s.png", count, name)); wait(2) end

-- party slot (0-5) = monster id with the given skills and strength
local function monster(slot, id, skills, strong)
  local p = PARTY + slot * MON
  copy(p, MONSTERS + id * MON, MON)
  for i, s in ipairs(skills or {}) do m[p + 0x1D + i] = s end
  if skills then m[p + 0x22] = #skills end  -- how many of its four it has learned
  if strong then
    put16(p + 0x16, 999); put16(p + 0x18, 999)
    for s = 0x1A, 0x1D do m[p + s] = 200 end
  end
end
-- thirty items from id `first` on; 97 and 98 have no description: the original prints garbage, ours a blank
local function bag(first, n) for i = 0, (n or 30) - 1 do copy(BAG + i * ITEM, ITEMS + ((first + i - 1) % 98 + 1) * ITEM, ITEM) end end

local FLOWS = {}

-- every album entry: name, facts, description
function FLOWS.album()
  for i = 1, 180 do m[ALBUM + i] = 2 end
  tap("circle", 80)
  for i = 1, 180 do shot("monster_" .. i); tap("r1", 45) end
end

-- the album's list pages
function FLOWS.album_pages()
  for i = 1, 180 do m[ALBUM + i] = 2 end
  for i = 1, 19 do tap("r1", 60); shot("page_" .. i) end
end

-- every item: name in the list, description below
function FLOWS.items()
  bag(1)
  tap("circle", 60)
  local down = true
  for page = 0, 23 do
    for row = 1, 5 do
      shot(string.format("page%d_row%d", page, row))
      if row < 5 then tap(down and "down" or "up", 35) end
    end
    down = not down
    -- six pages of five; the next thirty go in while the last page is open, the first one shows them
    if page % 6 == 5 then bag(page * 5 + 6) end
    tap("r1", 45)
  end
end

-- every skill: four a monster on the status screen
function FLOWS.skills()
  local s = 1
  for i = 1, 36 do
    local slot = i % 2 == 1 and 3 or 0  -- the slot right of the cursor, then back
    monster(slot, (i * 5) % 180 + 1, { s, (s + 1) % 141, (s + 2) % 141, (s + 3) % 141 })
    s = (s + 4) % 141
    tap(i % 2 == 1 and "right" or "left", 50)
    shot("status_" .. i)
  end
end

-- plain menu walks: "key[:frames to wait]", a shot after each press ("-:N" only waits)
local function play(steps)
  for key, gap in steps:gmatch("([%w%-]+):?(%d*)") do
    if key == "-" then wait(tonumber(gap)) else tap(key, tonumber(gap) or 60) end
    shot(key)
  end
end
local function strong_team()
  for i = 0, 5 do monster(i, i + 1, { 2, 15, 48, 75 }, true) end
end
local WALKS = {
  title_menu = "start:120 down up down circle:300 circle:200 circle:300 cross:200",
  title_song = "start:120 down down circle:900 -:900 -:900",
  new_game = "circle:120 start:120 start:120 circle:120 start:120 start:120 circle:120 start:120 circle:120 circle:120 " ..
    "circle:120 circle:120 circle:120 circle:120 circle:120",
  title_new = "start:120 circle:200 down up circle:300",
  -- April has 30 days, February 29 or fewer: the short last rows of the day picker
  new_game_30 = "circle:120 start:120 right right right circle:120 down down down down circle:120 right right circle:120 " ..
    "down circle:200",
  new_game_29 = "circle:120 start:120 right circle:120 down down down down circle:120",
  dojo_pickup = "circle:120 down circle:200 circle:200 down circle:200 circle:300 circle:300 circle:300",
  town_go ="right circle:90 down circle:90 down circle:90 down circle:90 right circle:90 up circle:90 left circle:90",
  dojo_leave = "circle:120 down circle:120 circle:120 circle:200 circle:120 circle:120 circle:120 cross:120 " ..
    "down circle:200 circle:200 circle:200 circle:200 circle:200 circle:200",
  dojo_heal = "down down circle:150 down circle:150 circle:200 circle:150 down down circle:150 circle:200 circle:150",
  shop_talk = "down down circle:200 circle:150 circle:150 circle:150 circle:150 circle:150 circle:150",
  home_out = "cross:90 down down down down circle:120 circle:200",
  dgn_out = "cross:60 down circle:90 cross:60 circle:60 cross:60 cross:60 -:120",
  home_party = "circle circle down circle cross right circle down circle:120 cross cross",
  home_release = "right circle down circle:90 circle:120 circle:120",
  home_sort = "right right circle:90 circle:120 cross",
  home_items = "circle down circle right circle:90 cross right circle circle:90 circle:120 cross right circle:90 cross",
  home_calendar = "right down l1 r1 r1 circle:90 circle:400 -:300 circle:120 circle:120",
  home_trophies = "r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 r1 circle:120 cross",
  town_help = "down down down down down down down down",
  dojo_deposit = "circle:120 circle:120 circle:90 circle:120 circle:120 circle:120 cross:120",
  dojo_help = "down down down down down down down down circle:150",
  dojo_menu = "down circle:150 circle:150 cross:90 down circle:150 circle:150 circle:150 circle:150",
  dojo_download = "down down circle:200 circle:200 circle:300 circle:300 circle:300",
  park_talk = "circle:300 circle:150 circle:150 circle:150 circle:150",
  shop_buy = "down down down up circle:90 circle:120 circle:120 cross:120 down circle:120 circle:120",
  shop_sell = "down circle:120 down circle:120 circle:120 circle:120 cross:120 down circle:150",
  guild_menu = "down down down up up circle:200 circle:200 circle:200",
  guild_list = "down circle:200 circle:200 circle:200 down circle:200 circle:200 circle:200",
  guild_save = "down down circle:300 circle:400 circle:400 circle:400 circle:400 circle:400 circle:400",
  summon_menu = "down down down circle:200 circle:200 circle:200 circle:200",
  summon_load = "circle:300 circle:400 circle:400 circle:400 circle:400 circle:400",
  arena_menu = "down circle:200 cross:200 down circle:300",
  arena_apply = "circle:200 circle:200 circle:200 circle:200 circle:200 circle:200 circle:200 circle:200 circle:200",
  dgn_config = "right right right down right left cross",
  dgn_hero = "circle cross",
  dgn_formation = "circle down circle cross circle right circle cross cross",
  dgn_care = "right:60 circle:200 down down down up up circle:200 circle:200 cross:120 down circle:200 circle:200",
  dgn_play = "circle:200 down down circle:200 circle:200 circle:200 circle:200 circle:200 circle:200",
}
-- the widest names of each table, top numbers, full lists (widths: tools/widths.py's fonts)
local function stress()
  local wide = { 23, 24, 162, 149, 173, 142, 20, 160, 130, 139, 120, 79, 174, 84, 52, 170, 39, 38, 96, 179, 102, 75, 32, 27 }
  local items = { 57, 6, 22, 2, 3, 41, 61, 75, 40, 97, 5, 48 }
  for i = 0, 5 do
    monster(i, wide[i + 1], { 53, 139, 140, 69 }, true)
    m[PARTY + i * MON + 0x14] = 99
  end
  for i = 0, 23 do copy(0x129D18 + i * MON, MONSTERS + wide[24 - i] * MON, MON) end
  for i = 0, 29 do copy(BAG + i * ITEM, ITEMS + items[i % 12 + 1] * ITEM, ITEM) end
end
for _, name in ipairs({ "home_party", "home_release", "home_sort", "home_items", "dgn_care", "dgn_formation", "shop_sell",
    "dojo_deposit", "dojo_menu", "arena_apply" }) do
  FLOWS["stress_" .. name] = function() stress(); shot("start"); play(WALKS[name]) end
end
for name, steps in pairs(WALKS) do
  FLOWS[name] = function()
    if not name:find("^summon") and not name:find("^title") and not name:find("^new_game") then
      strong_team(); bag(1, name:find("^shop") and 20)
    end
    if name == "dojo_heal" then for i = 0, 5 do 
      m[PARTY + i * MON + 0x2F], m[PARTY + i * MON + 0x30] = 0x55, i == 1 and 0 or 0x50  -- hungry, sick, rebellious; the second cheap enough to treat
    end end
    shot("start")
    play(steps)
  end
end

-- pictures one state shows only one of: the file request (0x800B4278; list of 24-byte entries, file number at +4) for
-- any file lo..hi gets file `to`
local function swap_file(lo, hi, to)
  SWAP_BP = PCSX.addBreakpoint(0x800B4278, "Exec", 4, "swap", function()
    local a = bit.band(tonumber(PCSX.getRegisters().GPR.n.a0), 0x1FFFFF)
    for i = 0, 11 do
      local p = a + i * 24 + 4
      local file = m[p] + 256 * m[p + 1]
      if file >= lo and file <= hi then put16(p, to); L.log("SWAP " .. file .. " " .. to) end
    end
  end)
end
-- the arena's signboard in each season, the opening card of each cup
for season = 535, 538 do
  FLOWS["season_" .. season] = function()
    swap_file(535, 538, season)
    play("down down down down down down circle:150 circle:900 -:300")
  end
end
-- the tournament being played: C rank (file 980), B rank (979), or the A rank cup of a month (967 + month)
local function tournament(cup)
  L.on_frame(function()
    local ram = PCSX.getMemPtr()
    ram[0x14EE94] = cup == 980 and 0 or cup == 979 and 1 or 2
    if cup < 979 then ram[0x126D3E] = cup - 967 end
  end)
end
for cup = 967, 980 do
  FLOWS["cup_" .. cup] = function()
    strong_team()
    tap("circle", 200); tap("circle", 200); tap("up", 40); shot("enter")
    tournament(cup)  -- after the entry check: the A rank asks for badges
    tap("circle", 10)
    for _ = 1, 12 do wait(23); shot("open") end
    for _ = 1, 8 do shot("cup"); tap("circle", 100) end
  end
end
-- press one key over and over, a shot before each press (tools/tour.py drops the ones that show nothing new)
local function mash(n, key, gap) for _ = 1, n do shot("mash"); tap(key or "circle", gap or 35) end end
-- turn the battle's command ring to entry i: skill, swap, befriend, items, defend, run
local function ring(i) for _ = 1, i do tap("down", 30) end; shot("ring"); tap("circle", 60) end

-- on a dungeon floor: walk with an enemy put one tile ahead until the fight starts, as warp.lua's `battle` does.
-- A fight takes the party as it is at its start, so set that up before.
local MODE, FIGURES = 0x14F184, 0x1E71B8
local function hunt()
  local steps = { { "down", 0, 32 }, { "left", -32, 0 }, { "right", 32, 0 } }
  math.randomseed(7)
  local function s16(at) local v = m[at] + 256 * m[at + 1]; return v >= 0x8000 and v - 0x10000 or v end
  for _ = 1, 60 do
    if m[MODE] == 5 then wait(600); return end
    local step = steps[math.random(3)]
    for i = 1, 19 do
      local e = FIGURES + i * 52
      if s16(e) ~= -0x8000 and s16(e + 0x24) == s16(FIGURES + 0x24) then
        put16(e, (s16(FIGURES) + step[2]) % 0x10000); put16(e + 2, (s16(FIGURES + 2) + step[3]) % 0x10000)
        break
      end
    end
    L.press(step[1], 60); wait(60); tap("circle", 20)
  end
  error("no fight")
end

function FLOWS.battle_win() strong_team(); hunt(); mash(110) end
function FLOWS.stress_battle()  -- the wide names on the usual team: enemies don't come near the wide ones themselves
  strong_team()
  for i, id in ipairs({ 23, 24, 162, 149, 173, 142 }) do
    local p = PARTY + (i - 1) * MON
    copy(p + 1, MONSTERS + id * MON + 1, 17)
    m[p + 0x14] = 99
    for s, skill in ipairs({ 53, 139, 140, 69 }) do m[p + 0x1D + s] = skill end
  end
  hunt(); mash(30)
end
function FLOWS.battle_lose()
  for i = 0, 5 do
    monster(i, i + 1, { 119, 119, 119, 119 })
    put16(PARTY + i * MON + 0x16, 1)
  end
  hunt(); mash(260, "circle", 60)
end

-- every skill used once, four a run: free of cost, on enemies that take many hits
local SKILLS, SKILL = 0x12EA7C, 28
for k = 0, 146 do  -- from 36 on: the skills the turns of the first runs swallowed, each first in its own run
  FLOWS["fx_" .. k] = function()
    for i = 0, 140 do m[SKILLS + i * SKILL + 25] = 1 end
    for i = 1, 180 do put16(MONSTERS + i * MON + 0x16, 900); put16(MONSTERS + i * MON + 0x18, 900) end
    local four = {}
    for i = 1, 4 do four[i] = k < 36 and (k * 4 + i - 1) % 141 or k - 6 end
    for i = 0, 5 do
      monster(i, i * 9 + 30, four, true)
      -- alone: a middling user, so that a raised stat is not full already and the target survives
      if k >= 36 then for s = 0x1A, 0x1D do m[PARTY + i * MON + s] = 40 end end
    end
    for i = 0, k < 36 and 3 or 0 do
      if m[MODE] ~= 5 then hunt() end  -- the last skill may have ended the fight
      tap("circle", 60)
      for _ = 1, i do tap("down", 20) end
      shot("menu"); tap("circle", 40); tap("circle", 10)
      for _ = 1, 70 do wait(12); shot("fx" .. four[i + 1]) end
      mash(k == 72 and 30 or 12, "cross", 40)  -- Rabbit Heaven R ends in a long farewell
    end
  end
end
-- learning: every monster is one point short of a level (100) and learns at each one (+0x23: levels between
-- skills in the high nibble); every other one knows four skills already, so one has to be sealed
local function pupils()
  strong_team()
  for i = 0, 5 do
    local p = PARTY + i * MON
    put16(p + 0x2E, 99)
    m[p + 0x23] = 0x10 + m[p + 0x23] % 16
    m[p + 0x22] = i % 2 == 0 and 4 or 2
  end
end
function FLOWS.battle_evolve()
  pupils()
  for i = 0, 5 do
    monster(i, i + 1, { 2, 15, 48, 75 }, true)
    local p = PARTY + i * MON
    put16(p + 0x2E, 99)
    m[p + 0x14] = math.max(1, m[p + 0x2A] - 1)  -- +0x2A: the level it changes at
  end
  hunt(); mash(160)
end
-- raising: a hungry, sick, rebellious team (+0x30, +0x2F) is fed, treated and played with
for i, name in ipairs({ "feed", "cure", "play" }) do
  FLOWS["raise_" .. name] = function()
    strong_team()
    for k = 0, 5 do m[PARTY + k * MON + 0x2F], m[PARTY + k * MON + 0x30] = 0x99, 90 end
    bag(49)
    tap("circle", 200)
    for _ = 1, 4 do
      for _ = 1, i - 1 do tap("down", 30) end
      mash(9, "circle", 90)
      tap("cross", 60); tap("cross", 60); mash(1, "circle", 200)
    end
  end
end
-- by force, with room in the party: caught or not, then its name
for _, seed in ipairs({ 1, 2, 3 }) do
  FLOWS["battle_force" .. seed] = function()
    bag(49, 20); hunt(); wait(seed * 7)
    for _ = 1, 6 do
      ring(2); mash(2, "circle", 80); tap("down", 30); mash(9, "circle", 80)
    end
  end
end
-- each useful item used on the spot, from the dungeon's item menu
for id = 1, 48 do
  FLOWS["use_" .. id] = function()
    for i = 0, 5 do
      monster(i, id >= 45 and 40 or (i * 7 + 20) % 180 + 1)  -- 45-48 each change monster 40, the starter
      put16(PARTY + i * MON + 0x16, 1)
      m[PARTY + i * MON + 0x14] = 25
    end
    bag(id)
    tap("circle", 60); mash(8, "circle", 60); mash(id >= 45 and 14 or 3, "circle", id >= 45 and 70 or 200)
  end
end
function FLOWS.battle_learn() pupils(); hunt(); mash(120) end
function FLOWS.battle_refuse()
  pupils(); hunt(); mash(17)
  for _ = 1, 50 do tap("down", 20); mash(1, "circle", 60) end
end
for i, name in ipairs({ "swap", "befriend", "items", "defend", "run" }) do
  FLOWS["battle_" .. name] = function()
    strong_team()
    bag(name == "befriend" and 49 or 1, 20)  -- foods, or medicines; a full bag would hold the walk up at floor items
    hunt(); ring(i); mash(8, "circle", 80)
    ring(i); mash(3, "down", 40); mash(50)
  end
end
-- a C-Rank tournament from the entry list to the prizes
-- the memory card screens (main-loop mode 1) by type: 0 load, 1 save, 2 load battle/trade data, 3 save trade data,
-- 5 download to the PocketStation
local function card(type, taps, name)
  for i = 0, 2 do m[0x16A750 + i] = i == 0 and type or 0 end
  put16(MODE, 1)
  wait(200); shot(name .. "start")
  for _ = 1, taps do tap("circle", 150); shot(name) end
end
-- 3 stops before the DATA window about the second player, whom only the Summon Hall loads: junk here
for t = 0, 5 do FLOWS["card_" .. t] = function() strong_team(); card(t, t == 3 and 9 or 12, "") end end
-- three monsters: the DATA window has full and empty rows
function FLOWS.card_reload()
  for i = 0, 2 do monster(i, i + 1, { 2, 15, 48, 75 }, true) end
  card(1, 8, "save_"); card(0, 6, "load_")
end
-- the Summon Hall with card_1's save for both players (onecard.lua): load, then battle or trade
local function hall(name, downs, taps)
  FLOWS[name] = function()
    for _ = 1, 10 do tap("circle", 250); shot("load") end
    wait(300)  -- the hall fades in
    for _ = 1, downs do tap("down", 30) end
    shot("menu"); tap("circle", 200)
    -- player 2 first, then player 1; the emulator has no second pad, so its buffer in RAM says one is there
    local function pad2(low, high, frames)
      for _ = 1, frames do
        m[0x16A86A], m[0x16A86B], m[0x16A86C], m[0x16A86D] = 0, 0x41, low, high
        wait(1)
      end
    end
    for _ = 1, taps do
      shot("mash"); L.press("circle", 6); pad2(0xFF, 0xDF, 6); pad2(0xFF, 0xFF, 50)
      if downs == 1 then  -- in a fight each player picks a skill with a direction, unseen by the other
        shot("pick"); L.press("up", 6); pad2(0xEF, 0xFF, 6)
        for _ = 1, 5 do pad2(0xFF, 0xFF, 130); shot("turn") end
      end
    end
  end
end
hall("versus_fight", 1, 27); hall("versus_trade", 2, 30)
-- from states/scenes/award.sstate, saved late in arena_win (docs/re/debug.md): the ceremony of each cup
for cup = 967, 980 do
  FLOWS["award_" .. cup] = function()
    tournament(cup)
    for i = 1, 90 do if i % 3 == 0 then L.press("circle", 5) end; wait(20); shot("award") end
  end
end
function FLOWS.arena_win()
  strong_team()
  tap("circle", 200); tap("circle", 200); tap("up", 40); shot("enter")
  mash(420, "circle", 60)
end
function FLOWS.arena_lose()
  for i = 0, 5 do monster(i, i + 1) end
  tap("circle", 200); tap("circle", 200); tap("up", 40); shot("enter")
  mash(300, "circle", 60)
end

local flow = coroutine.create(function()
  wait(10)
  assert(FLOWS[TOUR], "tour.lua: no flow " .. tostring(TOUR))()
  L.log("TOUR done")
end)
L.on_frame(function()
  m = PCSX.getMemPtr()
  if coroutine.status(flow) == "dead" then L.stop(); return end
  local ok, err = coroutine.resume(flow)
  if not ok then L.log("TOUR error " .. tostring(err)); L.fail("tour: " .. tostring(err)) end
end)
