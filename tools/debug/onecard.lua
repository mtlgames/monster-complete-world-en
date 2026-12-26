-- Memory card slot 2 reads and writes the card in slot 1: every BIOS call for channel 10h or a "bu1x:" path is sent to
-- slot 1. For the two-player screens (tour.lua: versus), which want a save in both slots.
local CARD = { [0xA0] = { [0xAB] = true, [0xAC] = true, [0xAD] = true },  -- _card_info, _card_load, _card_auto
               [0xB0] = { [0x4D] = true, [0x4E] = true, [0x4F] = true, [0x50] = true } }  -- info, write, read, new
local PATH = { [0xA0] = { [0x00] = true, [0x41] = true, [0x42] = true, [0x43] = true, [0x44] = true, [0x45] = true },
               [0xB0] = { [0x32] = true, [0x41] = true, [0x42] = true, [0x44] = true, [0x45] = true } }
ONECARD = {}
for _, vector in ipairs { 0xA0, 0xB0 } do
  ONECARD[vector] = PCSX.addBreakpoint(vector, "Exec", 4, "onecard", function()
    local r, m = PCSX.getRegisters().GPR.n, PCSX.getMemPtr()
    local call, a0 = tonumber(r.t1), tonumber(r.a0)
    if CARD[vector][call] and a0 >= 0x10 and a0 < 0x20 then r.a0 = a0 - 0x10 end
    if PATH[vector][call] then
      local p = bit.band(a0, 0x1FFFFF)
      if m[p] == 98 and m[p + 1] == 117 and m[p + 2] == 49 then m[p + 2] = 48 end  -- "bu1" -> "bu0"
    end
  end)
end
