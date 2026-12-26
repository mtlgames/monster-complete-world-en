-- every text drawn in the 8x8 font (0x800E8E5C: text, x, y), once per text and place: SMALL <x> <y> <caller> <text, hex>
local seen = {}
SMALL_BP = PCSX.addBreakpoint(0x800E8E5C, "Exec", 4, "small", function()
  local m, r = PCSX.getMemPtr(), PCSX.getRegisters().GPR.n
  local p, hex = bit.band(tonumber(r.a0), 0x1FFFFF), {}
  for i = 0, 79 do
    if m[p + i] == 0 then break end
    hex[#hex + 1] = string.format("%02x", m[p + i])
  end
  local line = string.format("SMALL %d %d %08x %s", bit.tobit(tonumber(r.a1)), bit.tobit(tonumber(r.a2)), tonumber(r.ra),
    table.concat(hex))
  if not seen[line] then seen[line] = true; L.log(line) end
end)
