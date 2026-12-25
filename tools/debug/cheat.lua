-- Fills a loaded state (emu.py --state-in S --script tools/debug/cheat.lua): six strong monsters, more in the storage
-- box, a full bag, the whole album. Records are copied from the game's own tables. Addresses: docs/re/debug.md.
local MONSTERS, PARTY, BOX, MON = 0x126E38, 0x12CBF8, 0x129D18, 60
local ITEMS, BAG, ITEM = 0x12DB4C, 0x12D7BC, 26
local ALBUM = 0x16C528
FIRST_MONSTER = FIRST_MONSTER or 1
FIRST_ITEM = FIRST_ITEM or 1

L.on_frame(function(n)
  if n ~= 5 then return end
  local m = PCSX.getMemPtr()
  local function copy(to, from, size) for i = 0, size - 1 do m[to + i] = m[from + i] end end
  for i = 0, 5 do
    local p = PARTY + i * MON
    if m[p] == 0 then copy(p, MONSTERS + ((FIRST_MONSTER + i * 7 - 1) % 180 + 1) * MON, MON) end
    if not WEAK then
      m[p + 0x16], m[p + 0x17], m[p + 0x18], m[p + 0x19] = 0xE7, 3, 0xE7, 3  -- HP 999
      for s = 0x1A, 0x1D do m[p + s] = 200 end
    end
  end
  for i = 0, 11 do
    if m[BOX + i * MON] == 0 then copy(BOX + i * MON, MONSTERS + (FIRST_MONSTER + 40 + i * 5) % 180 * MON, MON) end
  end
  for i = 0, 28 do copy(BAG + i * ITEM, ITEMS + ((FIRST_ITEM + i * 3 - 1) % 98 + 1) * ITEM, ITEM) end
  for i = 1, 180 do m[ALBUM + i] = 2 end
end)
