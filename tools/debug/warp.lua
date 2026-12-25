-- Debug warp: cold boot -> new game (movies skipped) -> menu presses to one scene. RE notes: docs/re/debug.md.
--   python -X utf8 tools/sk.py emu.py <cue> --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='dojo'" --frames 12000
--   SCENE='ev_<block>'  plays IV_DAT block <block> in the game's own dialogue box (any event string)
--   VIEW_TEXT='<cp932 bytes>'  with SCENE='ev_932': shows that text in the first dialogue box (string viewer)
-- scene_states.py also passes SCENE_FLAG/SCENE_VAL: SCENE_OK/SCENE_FAIL is logged each time the check flips.
--   TEXTLOG='<path of textlog.lua>'  also logs every text drawn, with its place and window
if TEXTLOG then dofile(TEXTLOG) end
local MODE, SUB, SCREEN, EV_ID, EV_BUF = 0x14F184, 0x14F1F4, 0x14F354, 0x134274, 0x16C780
-- dungeon figures, 52 bytes each, the hero first: s16 x, y (0x8000 = none); +0x24 = animation table, enemies use the hero's
local FIGURES = 0x1E71B8
local function mem() return PCSX.getMemPtr() end
local function peek(a) return mem()[a % 0x200000] end
local function u16(a) return mem()[a] + 256 * mem()[a + 1] end

local function press(key, gap) L.press(key, 6); L.press("-", gap or 30) end
local function menu(index) for _ = 1, index do press("down") end end

-- the intro ends on the home menu: formation, items, calendar, trophies, go out
local function town() menu(4); press("circle", 200); press("circle", 500) end
-- town map entry i (0 home, 1 dojo, 2 park, 3 shop, 4 guild, 5 summon hall, 6 arena, 7 dungeon)
local function place(i) town(); menu(i); press("circle", 200); press("circle", 900) end
local function home_entry(i) menu(i); press("circle", 400) end

local hunting, DIRS = false, { "down", "left", "right" }  -- not up: that is the exit to town
math.randomseed(WALK_SEED or 7)

local SCENES = {
  home = function() end,
  formation = function() home_entry(0) end,
  items = function() home_entry(1) end,
  calendar = function() home_entry(2) end,
  trophies = function() home_entry(3) end,
  town = town,
  dojo = function() place(1) end,
  dojo_talk = function() place(1); press("circle", 400) end,
  dojo_help = function() place(1); press("circle", 400); menu(1); press("circle", 400) end,
  park = function() place(2) end,
  shop = function() place(3) end,
  shop_trade = function() place(3); press("circle", 400) end,
  guild = function() place(4) end,
  guild_dungeons = function() place(4); press("circle", 500) end,
  summon = function() place(5) end,
  arena = function() place(6) end,
  dungeon = function() place(7) end,
  shop_buy = function() place(3); press("circle", 400); press("circle", 500) end,
  arena_apply = function() place(6); press("circle", 500) end,
  -- walk the dungeon on a fixed random seed, an enemy always one tile ahead, until a battle starts (mode 5)
  battle = function() place(7); press("-", 2000); hunting = true end,
}
-- dungeon command menu (triangle): items, formation, monster, hero, album, map, config
for i, name in ipairs({ "items", "formation", "monster", "hero", "album", "map", "config" }) do
  -- the entry banner and hint box eat presses: wait them out
  SCENES["dgn_" .. name] = function() place(7); press("-", 2000); press("triangle", 200); menu(i - 1); press("circle", 400) end
end

local scene = SCENE or ""
local block = tonumber(scene:match("^ev_(%d+)$"))
-- an event scene talks to the dojo master ("about the dojo") and swaps the block that talk loads
if block then SCENES[scene] = function() SCENES.dojo_help(); press("circle", 600) end end
if scene ~= "" and scene ~= "title" and scene ~= "name_entry" and not SCENES[scene] then
  error("warp.lua: no scene " .. scene)
end

local stage, ready, last, asked, guild_seen = "boot", nil, nil, false, false
L.on_frame(function(n)
  if HUNT and stage == "boot" then stage, hunting = "nav", true end  -- on a loaded dungeon state: walk into a battle
  if scene ~= "" or HUNT then
    if stage == "boot" and n >= 2400 then press("start", 600); stage = "title" end
    if stage == "title" and L.route_done() then
      if scene == "title" then stage = "done"
      elseif scene == "name_entry" then press("circle", 200); press("circle", 600); stage = "name"
      else stage = "newgame" end
    end
    if stage == "name" and L.route_done() then stage = "done" end
    if stage == "newgame" then
      -- the intro takes the player to the guild (screen 4), then the town map (8), then home (0)
      if peek(SCREEN) == 4 then guild_seen = true end
      if guild_seen and peek(SCREEN) == 0 and peek(MODE) == 7 and peek(SUB) == 20 then
        ready = ready or n
        if n > ready + 200 and L.route_done() then SCENES[scene](); stage = "nav" end
      elseif L.route_done() then
        -- Start skips movies, Circle confirms
        press(math.floor(n / 90) % 2 == 0 and "start" or "circle", 84)
        ready = nil
      end
    end
    if stage == "nav" and hunting and L.route_done() then
      if peek(MODE) == 5 then hunting = false; press("-", 600)
      else
        -- put an enemy one tile (32 px) ahead; a floor without one is walked until one turns up
        local dir = DIRS[math.random(#DIRS)]
        local step = ({ down = { 0, 32 }, left = { -32, 0 }, right = { 32, 0 } })[dir]
        for i = 1, 19 do
          local enemy = FIGURES + i * 52
          if u16(enemy) ~= 0x8000 and u16(enemy + 0x24) == u16(FIGURES + 0x24) then
            for axis = 0, 1 do
              local v = (u16(FIGURES + axis * 2) + step[axis + 1]) % 0x10000
              mem()[enemy + axis * 2], mem()[enemy + axis * 2 + 1] = v % 256, math.floor(v / 256)
            end
            break
          end
        end
        L.press(dir, 30 + math.random(150)); press("circle", 10)
      end
    end
    if stage == "nav" and not hunting and L.route_done() then stage = "done"; L.log("WARP " .. scene .. " frame " .. n) end
  end
  if block then
    local cur = u16(EV_ID)
    if cur ~= 0 then
      asked = true
      if cur ~= block then mem()[EV_ID] = block % 256; mem()[EV_ID + 1] = math.floor(block / 256) end
    end
    if VIEW_TEXT and asked and not VIEW_DONE then
      -- shortcut: overwrites block 932's first line in place, cut to its length; repoint the box for longer text
      local head = "\130\177\130\177\130\205\130\200" -- "ここはな"
      for off = 0, 0x1000 - #head do
        local hit = true
        for i = 1, #head do if mem()[EV_BUF + off + i - 1] ~= head:byte(i) then hit = false; break end end
        if hit then
          -- keep the original length (the script goes on after its NUL): cut or pad with spaces
          local len = 0
          while mem()[EV_BUF + off + len] ~= 0 do len = len + 1 end
          for i = 1, len do
            mem()[EV_BUF + off + i - 1] = VIEW_TEXT:byte(i) or ((i - #VIEW_TEXT) % 2 == 1 and 0x81 or 0x40)
          end
          VIEW_DONE = true
          break
        end
      end
    end
  end
  if SCENE_FLAG then
    local ok = (scene == "" or stage == "done") and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. scene .. " frame " .. n)
      last = ok
    end
  end
end)
