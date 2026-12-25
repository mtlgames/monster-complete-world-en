-- Text log: every text the game draws, once per place, with the window it sits in. Loaded by warp.lua when TEXTLOG is
-- set, or on its own (--script) on a loaded state. Needs a build with asm/text.asm (it keeps the text in the slot).
--   TXT <frame> <slot> <x> <y> <x of the next text on its row, 999 = none> <next used slot> <window x,y,w,h or ->
--       <text, hex>
-- tools/boxlog.py reads the logs. MONKEY=<seed> also presses random buttons, to open the menus of a state.
local SLOTS, WINDOWS = 0x1EB684, 0x1E780C
local function s16(m, a) local v = m[a] + 256 * m[a + 1]; return v >= 0x8000 and v - 0x10000 or v end

local seen, shot_at = {}, nil  -- a MONKEY run also takes a shot t<frame>.png soon after each new text
local KEYS = { "circle", "circle", "circle", "down", "down", "up", "right", "left", "cross", "triangle" }
if MONKEY then math.randomseed(MONKEY) end

L.on_frame(function(n)
  if MONKEY and L.route_done() then L.press(KEYS[math.random(#KEYS)], 5); L.press("-", 25 + math.random(40)) end
  if shot_at and n >= shot_at then L.shot(string.format("t%06d.png", n)); shot_at = nil end
  if n % 4 ~= 0 then return end
  local m = PCSX.getMemPtr()
  for slot = 0, 15 do
    local at = SLOTS + slot * 248
    if m[at + 3] ~= 0 then
      local hex = {}
      for i = 0, 223 do
        local c = m[at + 0x18 + i]
        if c == 0 then break end
        hex[#hex + 1] = string.format("%02x", c)
      end
      local x, y = s16(m, at + 0xA), s16(m, at + 0xC)
      local key = slot .. ":" .. x .. ":" .. y .. ":" .. table.concat(hex)
      if not seen[key] then
        seen[key] = true
        local nxt = slot + 1
        while nxt < 16 and m[SLOTS + nxt * 248 + 3] == 0 do nxt = nxt + 1 end
        -- the smallest open window around the text's first letter
        local best, area = "-", 1e9
        for w = 0, 9 do
          local a = WINDOWS + w * 100
          if m[a + 9] == 1 then
            local wx, wy, ww, wh = s16(m, a), s16(m, a + 2), s16(m, a + 4), s16(m, a + 6)
            if x >= wx and x < wx + ww and y + 6 >= wy and y + 6 < wy + wh and ww * wh < area then
              best, area = wx .. "," .. wy .. "," .. ww .. "," .. wh, ww * wh
            end
          end
        end
        -- the nearest text that starts further right on one of the same rows
        local function bottom(s) return s16(m, SLOTS + s * 248 + 0xC) + 15 * s16(m, 0x169544 + s * 96 + (m[SLOTS + s * 248 + 3] - 1) * 6 + 2) + 13 end
        local right = 999
        for o = 0, 15 do
          local b = SLOTS + o * 248
          if o ~= slot and m[b + 3] ~= 0 and s16(m, b + 0xA) > x + 10 and s16(m, b + 0xA) < right
            and s16(m, b + 0xC) + 4 < bottom(slot) and y + 4 < bottom(o) then right = s16(m, b + 0xA) end
        end
        if MONKEY or TEXTSHOTS then shot_at = shot_at or n + 6 end
        L.log(string.format("TXT %d %d %d %d %d %d %s %s", n, slot, x, y, right, nxt, best, table.concat(hex)))
      end
    end
  end
end)
