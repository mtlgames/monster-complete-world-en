-- plays MOVIE ('OP1', 'OP2', 'OP3' or 'ED') in place of the opening movie, from a cold boot; a shot every EVERY frames
local m = PCSX.getMemPtr()
local at = 0x100C0  -- "\MOV\OP1.STR;1", 16 bytes
L.on_frame(function(n)
  if n < 1300 and m[at + 5] == 0x4F and m[at + 7] == 0x31 then
    local path = "\\MOV\\" .. MOVIE .. ".STR;1"
    for i = 0, 15 do m[at + i] = path:byte(i + 1) or 0 end
    L.log("MOVIE " .. n)
  end
  if n < 1300 then
    for rec = 0x10E080, 0x10E0F8, 4 do  -- the movies' records: path, 0, 1, 320, 240, frames
      if m[rec] == 0xC0 and m[rec + 1] == 0 and m[rec + 2] == 1 and m[rec + 3] == 0x80 then
        m[rec + 20], m[rec + 21] = 0xEA, 0x0B
      end
    end
  end
  if n > 1200 and n % (EVERY or 60) == 0 then L.shot(string.format("%05d_%s.png", n, MOVIE)) end
end)
